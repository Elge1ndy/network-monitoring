import os
import sys

# Ensure backend directory is in sys.path regardless of how uvicorn is invoked
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

import json
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any
from pydantic import BaseModel

logger = logging.getLogger(__name__)

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, status, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import database
import models
from monitoring import (
    check_single_device,
    check_all_monitored_devices,
    monitoring_background_loop,
    monitoring_state
)
from gns3_client import GNS3Client
from cli_manager import cli_manager
import diagnostics
from device_capabilities import determine_device_profile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

from gns3_sync import sync_manager
from interface_monitor import interface_monitor
from link_monitor import link_monitor
from rca_engine import rca_engine
from routing_monitor import routing_monitor
from l2_monitor import l2_monitor
from config_drift import config_drift
from recovery_manager import recovery_manager
from monitoring_scheduler import monitoring_scheduler
from snmp_engine import snmp_engine

background_task: Optional[asyncio.Task] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown management."""
    # 1. Initialize database schema
    database.init_db()
    
    # 2. Launch background monitoring loop
    global background_task
    background_task = asyncio.create_task(monitoring_background_loop())
    
    # 3. Launch live bidirectional GNS3 sync engine
    sync_manager.start()

    # 4. Launch Unified Autonomous Monitoring Scheduler
    monitoring_scheduler.start()

    yield
    
    # Shutdown: stop background services
    monitoring_scheduler.stop()
    sync_manager.stop()
    if background_task and not background_task.done():
        background_task.cancel()
        try:
            await background_task
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title="Network Monitoring",
    description="A real-time network monitoring and fault detection dashboard with GNS3 integration.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def verify_api_key_middleware(request: Request, call_next):
    configured_key = os.environ.get("NETFAULT_API_KEY")
    if configured_key:
        if request.method.upper() in ["POST", "PUT", "DELETE", "PATCH"]:
            api_key = request.headers.get("X-API-Key")
            if not api_key or api_key != configured_key:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": "Invalid or missing X-API-Key header"}
                )
    try:
        return await call_next(request)
    except Exception as exc:
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "detail": f"Internal server error: {str(exc)}",
                "error": str(exc),
            },
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "detail": f"Internal server error: {str(exc)}",
            "error": str(exc),
        },
    )


# ==========================================
# DASHBOARD API
# ==========================================

@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    """Retrieve summarized statistics for dashboard widgets and tables."""
    devices = database.get_visible_devices()
    total_devices = len(devices)
    online_devices = sum(1 for d in devices if d.get("status") == "online")
    offline_devices = sum(1 for d in devices if d.get("status") == "offline")
    unknown_devices = sum(1 for d in devices if d.get("status") == "unknown")
    
    active_faults = database.get_active_faults()
    recent_faults = database.get_fault_history(limit=5)
    latency_summary = database.get_recent_latencies_summary(limit_per_device=10)

    return {
        "total_devices": total_devices,
        "online_devices": online_devices,
        "offline_devices": offline_devices,
        "unknown_devices": unknown_devices,
        "active_faults_count": len(active_faults),
        "last_check_time": monitoring_state.get("last_check_time"),
        "is_checking": monitoring_state.get("currently_checking", False),
        "devices": devices,
        "active_faults": active_faults,
        "recent_faults": recent_faults,
        "latency_summary": latency_summary
    }


# ==========================================
# DEVICE MANAGEMENT API
# ==========================================

@app.get("/api/devices")
def list_devices():
    """List all registered network devices with verified multi-dimensional operational state."""
    devices = database.get_visible_devices()
    for d in devices:
        ip = d.get("ip_address")
        d["has_ip"] = bool(ip and str(ip).strip().lower() not in ("unknown", "not available", "none", "-"))
        d["ip_display"] = ip if d["has_ip"] else "Not Available"
        d["gns3_node_discovered"] = bool(d.get("gns3_node_id"))
        d["is_running"] = (d.get("power_state") or "").lower() == "started"
        d["is_reachable"] = d.get("status") == "online"
        d["cli_accessible"] = bool(d.get("cli_accessible", 0))
        d["ip_verified"] = bool(d.get("ip_verified", 0) or d.get("status") == "online")
    return devices

@app.post("/api/devices", status_code=status.HTTP_201_CREATED)
def add_device(payload: models.DeviceCreate):
    """Register a new device to be monitored and optionally sync it to GNS3 simulator."""
    if payload.ip_address:
        existing = database.get_device_by_ip(payload.ip_address)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Device with IP address {payload.ip_address} already exists ({existing['name']})."
            )
    
    gns3_node_id = None
    power_state = "stopped"
    project_id = ""
    gns3_node = None
    client = None
    profile = None
    if payload.sync_to_gns3:
        try:
            client = _create_gns3_client_from_settings()
            proj_id = database.get_setting("gns3_selected_project_id", "")
            if not proj_id:
                projs = client.get_projects()
                if projs:
                    proj_id = projs[0]["project_id"]
            if not proj_id:
                raise RuntimeError("No GNS3 project is available. Select or create a project first.")
            project_id = proj_id
            gns3_node = client.create_node(proj_id, payload.name, payload.device_type)
            gns3_node_id = gns3_node.get("node_id")
            if not gns3_node_id:
                raise RuntimeError("GNS3 created no node ID; the device was not registered in Network Monitoring.")
            power_state = gns3_node.get("status", "stopped")
            profile = determine_device_profile(gns3_node)
            sync_manager.log_event("add", f"Created real {profile['device_type']} node '{payload.name}' in GNS3")
        except Exception as e:
            logger.warning("Failed to create a real GNS3 node for %s: %s", payload.name, e)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Could not create the requested device in GNS3: {e}",
            )

    try:
        device_id = database.create_device(
            name=payload.name,
            ip_address=payload.ip_address,
            device_type=profile["device_type"] if profile else payload.device_type,
            description=payload.description or (profile.get("description", "") if profile else ""),
            is_monitored=payload.is_monitored if payload.is_monitored is not None else 1,
            gns3_node_id=gns3_node_id,
            power_state=power_state,
            gns3_project_id=project_id,
            capabilities=json.dumps(profile.get("capabilities", [])) if profile else "",
            identity_status="verified",
        )
    except Exception:
        if client and project_id and gns3_node_id:
            try:
                client.delete_node(project_id, gns3_node_id)
            except Exception:
                logger.exception("Failed to roll back GNS3 node %s after database insert failure", gns3_node_id)
        raise

    if gns3_node and profile:
        console_port = gns3_node.get("console")
        if console_port:
            platform = profile.get("platform", "unmanaged")
            database.upsert_device_connection(
                device_id=device_id,
                connection_type="none" if platform == "unmanaged" else "console",
                platform=platform,
                host="127.0.0.1",
                port=console_port,
                timeout_seconds=8,
            )
    return database.get_device_by_id(device_id)

@app.get("/api/devices/{device_id}")
def get_device(device_id: int):
    """Retrieve details and recent monitoring results for a specific device."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    ip = device.get("ip_address")
    device["has_ip"] = bool(ip and str(ip).strip().lower() not in ("unknown", "not available", "none", "-"))
    device["ip_display"] = ip if device["has_ip"] else "Not Available"
    device["gns3_node_discovered"] = bool(device.get("gns3_node_id"))
    device["is_running"] = (device.get("power_state") or "").lower() == "started"
    device["is_reachable"] = device.get("status") == "online"
    device["cli_accessible"] = bool(device.get("cli_accessible", 0))
    device["ip_verified"] = bool(device.get("ip_verified", 0) or device.get("status") == "online")

    recent_results = database.get_recent_results_for_device(device_id, limit=20)
    device_faults = database.get_fault_history(device_id=device_id)
    return {
        "device": device,
        "recent_results": recent_results,
        "fault_history": device_faults
    }

@app.get("/api/devices/{device_id}/details")
def get_device_details_endpoint(device_id: str, live: bool = Query(default=False)):
    """
    Returns complete, aggregated device management profile for all 7 tabs:
    Overview, Interfaces, Connections/Neighbors, CLI Terminal, Monitoring, Configuration, Event History.
    Accepts database integer ID or GNS3 node UUID.
    Uses fast DB/sync cache by default (<20ms); pass ?live=true to force live GNS3 HTTP roundtrip.
    """
    dev_str = str(device_id).strip()
    if dev_str.isdigit():
        device = database.get_device_by_id(int(dev_str))
    else:
        device = database.get_device_by_gns3_node_id(dev_str)
        if not device:
            device = database.get_device_by_ip(dev_str)

    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found.")

    device_id_int = device["id"]

    # 1. GNS3 node info (fast cached path by default; live HTTP only when ?live=true)
    gns3_info = {}
    gns3_id = device.get("gns3_node_id")
    proj_id = database.get_setting("gns3_selected_project_id", "") or sync_manager.current_project_id or ""
    project_name = sync_manager.current_project_name or ""
    if live and gns3_id and proj_id:
        try:
            client = _create_gns3_client_from_settings()
            node = client.get_node(proj_id, gns3_id)
            if node:
                gns3_info = {
                    "node_id": node.get("node_id"),
                    "status": node.get("status"),
                    "console": node.get("console"),
                    "console_type": node.get("console_type", "telnet"),
                    "console_host": node.get("console_host", "127.0.0.1"),
                    "node_type": node.get("node_type"),
                    "command_line": node.get("command_line", ""),
                    "node_directory": node.get("node_directory", ""),
                    "project_id": proj_id,
                    "project_name": project_name,
                    "x": node.get("x"),
                    "y": node.get("y"),
                    "properties": node.get("properties", {})
                }
        except Exception as e:
            logger.debug(f"Failed to query GNS3 node: {e}")

    conn_cfg = database.get_device_connection(device_id_int)

    # Fallback GNS3 info if node offline or unassociated
    if not gns3_info.get("node_id"):
        fallback_port = conn_cfg.get("port") if conn_cfg and conn_cfg.get("port") else (5000 if device.get("device_type") == "Router" else (5002 if device.get("device_type") == "Switch" else 5004))
        gns3_info = {
            "node_id": device.get("gns3_node_id", "Unassociated"),
            "status": device.get("power_state", "stopped"),
            "console": fallback_port,
            "console_type": "telnet",
            "console_host": (conn_cfg.get("host") if conn_cfg else None) or "127.0.0.1",
            "node_type": device.get("device_type", "").lower(),
            "project_id": proj_id,
            "project_name": project_name
        }

    # 2. Interfaces
    interfaces = database.get_device_interfaces(device_id_int)
    
    # 3. Connections / Neighbors
    all_links = database.get_all_topology_links()
    all_devices_map = {d["id"]: d for d in database.get_all_devices()}
    link_statuses = {ls.get("topology_link_id") or ls.get("id"): ls for ls in database.get_all_link_statuses()}
    connections = []
    for l in all_links:
        if l["source_device_id"] == device_id_int or l["target_device_id"] == device_id_int:
            is_src = (l["source_device_id"] == device_id_int)
            remote_id = l["target_device_id"] if is_src else l["source_device_id"]
            remote_name = l["target_name"] if is_src else l["source_name"]
            remote_ip = l["target_ip"] if is_src else l["source_ip"]
            local_port = l["source_port_label"] if is_src else l["target_port_label"]
            remote_port = l["target_port_label"] if is_src else l["source_port_label"]
            lid = l.get("id")
            ls = link_statuses.get(lid, {})
            remote_dev = all_devices_map.get(remote_id)
            connections.append({
                "link_id": lid,
                "remote_device_id": remote_id,
                "remote_device_name": remote_name,
                "remote_device_type": remote_dev.get("device_type", "Unknown") if remote_dev else "Unknown",
                "remote_ip": remote_ip,
                "local_port": local_port or "Eth/Fa",
                "remote_port": remote_port or "Eth/Fa",
                "link_type": l.get("link_type", "gns3"),
                "health_status": ls.get("status", "healthy"),
                "failure_reason": ls.get("failure_reason", ""),
                "last_checked": ls.get("last_checked")
            })

    # 4. Performance Metrics
    latest_perf = None
    all_perf = database.get_latest_device_performance()
    for p in all_perf:
        if p.get("device_id") == device_id_int:
            latest_perf = p
            break

    # 5. Latest Configuration Backup
    backups = database.get_config_backups(device_id=device_id_int)
    latest_backup = backups[0] if backups else None

    # 6. Audit logs & events
    audit_logs = database.get_interface_audit_logs(device_id=device_id_int, limit=20)
    history = database.get_interface_history(device_id=device_id_int, limit=20)

    # 7. Faults / Incidents
    incidents = [f for f in database.get_active_faults() if f.get("device_id") == device_id_int]

    # 8. Supported commands & Platform capabilities
    platform = (device.get("device_type") or "").lower()
    if conn_cfg and conn_cfg.get("platform"):
        platform = conn_cfg.get("platform").lower()
    allowed_commands = cli_manager.get_supported_commands(platform)

    dtype = (device.get("device_type") or "").lower()
    is_router = "router" in dtype
    is_switch = "switch" in dtype
    is_pc = "pc" in dtype or "vpcs" in dtype
    is_ios_host = is_pc and (
        platform == "cisco_ios" or "config_backup" in str(device.get("capabilities") or "")
    )
    is_vpcs = is_pc and not is_ios_host
    is_cisco = not is_vpcs

    if is_router:
        model_name = "Cisco C3725 Enterprise Router"
    elif is_switch:
        model_name = "Cisco C3725 EtherSwitch Chassis"
    elif is_ios_host:
        model_name = "Cisco C3725 Managed End-Host Workstation"
    else:
        model_name = "Virtual PC Simulator (VPCS)"
    ios_version = (
        "Cisco IOS Software, 3700 Software (C3725-ADVENTERPRISEK9-M), Version 12.4(15)T14"
        if is_cisco
        else "VPCS 0.8.4 Portable Environment"
    )

    return {
        "device": device,
        "gns3_info": gns3_info,
        "interfaces": interfaces,
        "connections": connections,
        "performance": latest_perf,
        "latest_backup": latest_backup,
        "backups_history": backups[:5] if backups else [],
        "audit_logs": audit_logs,
        "interface_history": history,
        "incidents": incidents,
        "allowed_commands": allowed_commands,
        "model_name": model_name,
        "ios_version": ios_version,
        "capabilities": {
            "is_cisco": is_cisco,
            "is_router": is_router,
            "is_switch": is_switch,
            "is_vpcs": is_vpcs,
            "supports_routing": is_router,
            "supports_vlan": is_switch,
            "supports_stp": is_switch,
            "supports_mac_table": is_switch,
            "supports_performance": is_cisco
        }
    }

@app.get("/api/devices/{device_id}/live-config/{section_name}")
@app.get("/api/devices/{device_id}/config/section/{section_name}")
def get_device_live_config_section(device_id: str, section_name: str):
    """
    Retrieve live real device configuration section directly from hardware CLI:
    section_name can be: running, startup, vlan, routing, arp, mac, stp.
    """
    dev_str = str(device_id).strip()
    device = database.get_device_by_id(int(dev_str)) if dev_str.isdigit() else database.get_device_by_gns3_node_id(dev_str)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found.")

    dtype = (device.get("device_type") or "").lower()
    conn_cfg = database.get_device_connection(device["id"])
    platform = (conn_cfg.get("platform") or "").lower() if conn_cfg else ""
    is_vpcs = ("pc" in dtype or "vpcs" in dtype) and platform != "cisco_ios"

    sec = section_name.lower().strip()
    cmd = ""
    if is_vpcs:
        if sec in ("ip", "interface"):
            cmd = "show ip"
        elif sec == "arp":
            cmd = "show arp"
        else:
            cmd = "show"
    else:
        if sec in ("running", "run"):
            cmd = "show running-config"
        elif sec in ("startup", "start"):
            cmd = "show startup-config"
        elif sec == "vlan":
            cmd = "show vlan-switch brief"
        elif sec in ("routing", "route", "ospf"):
            cmd = "show ip route"
        elif sec in ("ospf-neighbors", "neighbors", "ospf-adj"):
            cmd = "show ip ospf neighbor"
        elif sec in ("dhcp-binding", "dhcp-bindings", "dhcp-leases", "dhcp-pool"):
            cmd = "show ip dhcp binding"
        elif sec == "arp":
            cmd = "show ip arp"
        elif sec in ("mac", "mac-table"):
            cmd = "show mac-address-table"
        elif sec in ("stp", "spanning-tree"):
            cmd = "show spanning-tree"
        elif sec in ("etherchannel", "portchannel", "port-channel"):
            cmd = "show etherchannel summary"
        elif sec == "version":
            cmd = "show version"
        elif sec in ("interfaces", "int"):
            cmd = "show ip interface brief"
        else:
            cmd = "show running-config"

    result = cli_manager.execute_command(device["id"], cmd)
    if sec in ("mac", "mac-table") and "Invalid input" in (result.get("output") or ""):
        # Fallback to alternate Cisco command syntax without hyphen
        alt_cmd = "show mac address-table"
        alt_res = cli_manager.execute_command(device["id"], alt_cmd)
        if alt_res.get("success"):
            result = alt_res
            cmd = alt_cmd
    return {
        "success": result.get("success", False),
        "device_id": device["id"],
        "device_name": device["name"],
        "section": sec,
        "command": cmd,
        "output": result.get("output", "") or result.get("error", "No output returned."),
        "error": result.get("error"),
        "execution_time_ms": result.get("execution_time_ms", 0)
    }

@app.put("/api/devices/{device_id}")
def update_device(device_id: int, payload: models.DeviceUpdate, background_tasks: BackgroundTasks):
    """Update device metadata."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    existing = database.get_device_by_ip(payload.ip_address) if payload.ip_address else None
    if existing and existing["id"] != device_id:
        raise HTTPException(
            status_code=400,
            detail=f"Another device ({existing['name']}) is already using IP {payload.ip_address}."
        )

    old_ip = device["ip_address"]
    old_name = device["name"]

    old_ip = device.get("ip_address")
    old_name = device.get("name")
    ip_changed = old_ip != payload.ip_address
    name_changed = old_name != payload.name
    gns3_sync_result = None

    # Apply and verify a linked device's change before changing the NOC record.
    # This prevents the database from claiming an IP that never reached GNS3.
    if device.get("gns3_node_id") and (ip_changed or name_changed):
        gns3_sync_result = sync_manager.push_ip_to_gns3(
            device_id,
            payload.name,
            payload.ip_address,
            old_ip=old_ip,
            old_name=old_name,
        )
        if not gns3_sync_result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "message": "The device record was not changed because GNS3 did not confirm the requested configuration.",
                    "gns3_sync": gns3_sync_result,
                },
            )

    database.update_device(
        device_id=device_id,
        name=payload.name,
        ip_address=payload.ip_address,
        device_type=payload.device_type,
        description=payload.description or "",
        is_monitored=payload.is_monitored if payload.is_monitored is not None else 1
    )

    # Bidirectional Device IP -> Port IP sync: update the corresponding port's IP in device_interfaces
    if ip_changed and payload.ip_address:
        try:
            dev_ifaces = database.get_device_interfaces(device_id)
            target_iface = None
            if old_ip:
                target_iface = next((i for i in dev_ifaces if (i.get("ip_address") or "").strip() == old_ip.strip()), None)
            if not target_iface and dev_ifaces:
                for pref in ("fastethernet0/0", "vlan1", "ethernet0"):
                    target_iface = next((i for i in dev_ifaces if (i.get("interface_name") or "").lower() == pref), None)
                    if target_iface:
                        break
                if not target_iface:
                    target_iface = dev_ifaces[0]
            if target_iface:
                database.upsert_device_interface(
                    device_id=device_id,
                    interface_name=target_iface["interface_name"],
                    ip_address=payload.ip_address,
                    admin_status=target_iface.get("admin_status", "up"),
                    oper_status=target_iface.get("oper_status", "up"),
                )
        except Exception as sync_err:
            logger.debug(f"Interface IP sync note for device #{device_id}: {sync_err}")
        background_tasks.add_task(check_single_device, device_id)

    updated = database.get_device_by_id(device_id)
    updated["gns3_sync"] = gns3_sync_result
    return updated

@app.delete("/api/devices/{device_id}")
def delete_device(device_id: int):
    """Delete a device and cascade delete its results, links, and remove it from GNS3."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    # Also delete node in GNS3 if associated
    gns3_id = device.get("gns3_node_id")
    if gns3_id:
        try:
            client = _create_gns3_client_from_settings()
            proj_id = database.get_setting("gns3_selected_project_id", "")
            if not proj_id:
                projs = client.get_projects()
                if projs:
                    proj_id = projs[0]["project_id"]
            if proj_id:
                client.delete_node(proj_id, gns3_id)
                sync_manager.log_event("delete", f"Deleted '{device['name']}' from GNS3 simulator")
        except Exception as e:
            logger.warning(f"Failed to delete node in GNS3: {e}")

    database.delete_device(device_id)
    return {"message": f"Device '{device['name']}' deleted successfully."}

@app.post("/api/devices/{device_id}/power")
def control_device_power(device_id: int, payload: models.DevicePowerRequest):
    """Start or stop a device in the GNS3 simulator and update its state."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    gns3_id = device.get("gns3_node_id")
    try:
        client = _create_gns3_client_from_settings()
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if not proj_id:
            projs = client.get_projects()
            if projs:
                proj_id = projs[0]["project_id"]

        if not gns3_id and proj_id:
            nodes = client.get_nodes(proj_id)
            match = next((n for n in nodes if n["name"].lower() == device["name"].lower()), None)
            if match:
                gns3_id = match["node_id"]
                database.update_device_gns3_node_id(device_id, gns3_id)

        if not gns3_id or not proj_id:
            raise HTTPException(status_code=400, detail="Device is not associated with an active GNS3 node.")

        if payload.action == "start":
            client.start_node(proj_id, gns3_id)
            new_state = "started"
            sync_manager.log_event("power", f"Started '{device['name']}' in GNS3 simulator")
        else:
            client.stop_node(proj_id, gns3_id)
            new_state = "stopped"
            sync_manager.log_event("power", f"Stopped '{device['name']}' in GNS3 simulator")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 power operation failed: {e}")

    database.update_device_power_state(device_id, new_state)
    return database.get_device_by_id(device_id)

@app.post("/api/devices/power-all")
def control_all_devices_power(payload: models.PowerAllRequest):
    """Start or stop all devices in the GNS3 simulator."""
    try:
        client = _create_gns3_client_from_settings()
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if not proj_id:
            projs = client.get_projects()
            if projs:
                proj_id = projs[0]["project_id"]

        if not proj_id:
            raise HTTPException(status_code=400, detail="No active GNS3 project found.")

        if payload.action == "start":
            client.start_all_nodes(proj_id)
            new_state = "started"
            sync_manager.log_event("power", "Started all network devices in GNS3 simulator")
        else:
            client.stop_all_nodes(proj_id)
            new_state = "stopped"
            sync_manager.log_event("power", "Stopped all network devices in GNS3 simulator")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 power operation failed: {e}")

    devices = database.get_all_devices()
    for d in devices:
        database.update_device_power_state(d["id"], new_state)

    return {"message": f"Successfully performed '{payload.action}' on all nodes in GNS3."}

@app.post("/api/devices/{device_id}/ping")
def test_device_connectivity(device_id: int, count: int = Query(default=3, ge=1, le=5)):
    """Run an on-demand manual connectivity test for a specific device."""
    try:
        result = check_single_device(device_id=device_id, count=count)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ping check failed: {str(e)}")

@app.post("/api/devices/ping-all")
def test_all_devices():
    """Trigger an immediate connectivity check for all monitored devices."""
    results = check_all_monitored_devices()
    return {
        "message": f"Checked {len(results)} device(s).",
        "results": results
    }


# ==========================================
# FAULT DETECTION & HISTORY API
# ==========================================

@app.get("/api/faults/active")
def get_active_faults():
    """Get all currently unresolved fault incidents."""
    return database.get_active_faults()

@app.get("/api/faults/history")
def get_fault_history(
    device_id: Optional[int] = None,
    fault_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: Optional[int] = None
):
    """Get historical fault incidents with filtering and pagination."""
    return database.get_fault_history(device_id=device_id, fault_type=fault_type, status=status, limit=limit)

@app.post("/api/faults/{incident_id}/resolve")
def resolve_incident(incident_id: int):
    """Manual alert dismissal is disabled; incidents auto-resolve only when real recovery is verified."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Manual fault resolution is disabled. Fix the issue on the device or via Recovery Center so it resolves automatically."
    )


# ==========================================
# TOPOLOGY API
# ==========================================

@app.get("/api/topology")
def get_topology():
    """Return nodes (devices) and links for network topology visualization with real GNS3 coordinates and fault states."""
    devices = database.get_all_devices()
    links = database.get_all_topology_links()

    # Query live GNS3 node coordinates & power states
    gns3_nodes_map = {}
    try:
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if proj_id:
            client = _create_gns3_client_from_settings()
            gns3_nodes = client.get_nodes(proj_id)
            for n in gns3_nodes:
                gns3_nodes_map[n.get("node_id")] = n
    except Exception as e:
        logger.debug(f"GNS3 topology query: {e}")

    # Active faults for real-time visual fault mapping
    active_faults = database.get_active_faults()
    faulty_dev_ids = {f["device_id"]: f for f in active_faults if f.get("device_id")}

    # Link status evaluations
    link_statuses = {ls.get("topology_link_id") or ls.get("id"): ls for ls in database.get_all_link_statuses()}

    for d in devices:
        nid = d.get("gns3_node_id")
        if nid and nid in gns3_nodes_map:
            gn = gns3_nodes_map[nid]
            d["x"] = gn.get("x")
            d["y"] = gn.get("y")
            d["gns3_status"] = gn.get("status")
            d["console_port"] = gn.get("console")
            if gn.get("status") in ["started", "stopped", "suspended"]:
                d["power_state"] = gn.get("status")
        
        dev_id = d.get("id")
        if dev_id in faulty_dev_ids:
            d["fault_detected"] = True
            d["fault_severity"] = faulty_dev_ids[dev_id].get("severity", "CRITICAL")
            d["incident"] = faulty_dev_ids[dev_id]
        else:
            d["fault_detected"] = False

    for l in links:
        lid = l.get("id")
        if lid in link_statuses:
            ls = link_statuses[lid]
            l["health_status"] = ls.get("status", "healthy")
            l["failure_reason"] = ls.get("failure_reason", "")
        else:
            l["health_status"] = "healthy"

    return {
        "devices": devices,
        "links": links
    }

@app.post("/api/topology/links", status_code=status.HTTP_201_CREATED)
def add_topology_link(payload: models.TopologyLinkCreate):
    """Manual/virtual-only link creation is disabled; links are synchronized directly from GNS3."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Topology links are read-only and automatically synchronized from GNS3. Connect cables inside GNS3."
    )

@app.delete("/api/topology/links/{link_id}")
def delete_topology_link(link_id: int):
    """Manual link deletion is disabled; disconnect cables inside GNS3 to sync automatically."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Topology links are read-only and automatically synchronized from GNS3. Disconnect cables inside GNS3."
    )


# ==========================================
# SETTINGS API
# ==========================================

@app.get("/api/settings")
def get_settings():
    """Retrieve all current system settings with sensitive credentials safely masked."""
    settings = database.get_all_settings()
    if "gns3_password" in settings:
        settings["gns3_has_password"] = bool(settings["gns3_password"])
        settings["gns3_password"] = "********" if settings["gns3_password"] else ""
    return settings

@app.put("/api/settings")
def update_system_settings(payload: models.SettingsUpdate):
    """Update system settings."""
    updates: Dict[str, str] = {}
    if payload.ping_interval_seconds is not None:
        updates["ping_interval_seconds"] = str(payload.ping_interval_seconds)
    if payload.failure_threshold is not None:
        updates["failure_threshold"] = str(payload.failure_threshold)
    if payload.ping_timeout_ms is not None:
        updates["ping_timeout_ms"] = str(payload.ping_timeout_ms)
    if payload.high_latency_threshold_ms is not None:
        updates["high_latency_threshold_ms"] = str(payload.high_latency_threshold_ms)
    if payload.gns3_url is not None:
        updates["gns3_url"] = payload.gns3_url.strip()
    if payload.gns3_username is not None:
        updates["gns3_username"] = payload.gns3_username.strip()
    if payload.gns3_password is not None and payload.gns3_password != "********":
        updates["gns3_password"] = payload.gns3_password
    if payload.monitoring_enabled is not None:
        updates["monitoring_enabled"] = "true" if payload.monitoring_enabled else "false"
    if payload.background_cli_polling is not None:
        updates["background_cli_polling"] = "true" if payload.background_cli_polling else "false"

    database.update_settings(updates)
    return get_settings()


# ==========================================
# GNS3 INTEGRATION API
# ==========================================

def _create_gns3_client_from_settings() -> GNS3Client:
    settings = database.get_all_settings()
    url = os.environ.get("GNS3_URL") or settings.get("gns3_url", "http://127.0.0.1:3080")
    username = os.environ.get("GNS3_USERNAME") or settings.get("gns3_username", "admin")
    password = os.environ.get("GNS3_PASSWORD") or settings.get("gns3_password", "admin")
    return GNS3Client(
        base_url=url,
        username=username,
        password=password
    )

@app.post("/api/gns3/test")
def test_gns3_connection(payload: Optional[models.GNS3TestRequest] = None):
    """Test connection to the GNS3 REST API server."""
    if payload and payload.gns3_url:
        client = GNS3Client(base_url=payload.gns3_url, username=payload.username or "", password=payload.password or "")
    else:
        client = _create_gns3_client_from_settings()
    
    result = client.test_connection()
    return result

@app.get("/api/gns3/projects")
def list_gns3_projects():
    """List available projects on the GNS3 server."""
    client = _create_gns3_client_from_settings()
    try:
        projects = client.get_projects()
        return projects
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 Communication Error: {str(e)}")

@app.get("/api/gns3/projects/{project_id}/nodes")
def list_gns3_nodes(project_id: str):
    """List all nodes in a given GNS3 project."""
    client = _create_gns3_client_from_settings()
    try:
        nodes = client.get_nodes(project_id)
        return nodes
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 Communication Error: {str(e)}")

@app.post("/api/gns3/import-device", status_code=status.HTTP_201_CREATED)
def import_gns3_node(payload: models.GNS3ImportRequest):
    """Import a GNS3 node into the local monitored devices table."""
    existing = database.get_device_by_ip(payload.ip_address)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Device with IP {payload.ip_address} is already registered ({existing['name']})."
        )
    
    device_id = database.create_device(
        name=payload.node_name,
        ip_address=payload.ip_address,
        device_type=payload.device_type,
        description=payload.description or "Imported from GNS3",
        is_monitored=1
    )
    return database.get_device_by_id(device_id)

@app.post("/api/gns3/projects/{project_id}/import-links")
def import_gns3_links(project_id: str):
    """Import links from a GNS3 project for nodes that match registered devices by name."""
    client = _create_gns3_client_from_settings()
    try:
        nodes = client.get_nodes(project_id)
        links = client.get_links(project_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 Error: {str(e)}")

    # Map node_id -> node_name
    node_id_to_name = {n["node_id"]: n["name"] for n in nodes}
    
    # Map device name -> device_id
    devices = database.get_all_devices()
    name_to_device_id = {d["name"].lower(): d["id"] for d in devices}

    created_count = 0
    for l in links:
        n1_name = node_id_to_name.get(l.get("source_node_id"))
        n2_name = node_id_to_name.get(l.get("target_node_id"))
        if n1_name and n2_name:
            dev1_id = name_to_device_id.get(n1_name.lower())
            dev2_id = name_to_device_id.get(n2_name.lower())
            if dev1_id and dev2_id and dev1_id != dev2_id:
                try:
                    s_lbl = l.get("source_label") or ""
                    t_lbl = l.get("target_label") or ""
                    link_lbl = f"{s_lbl} <-> {t_lbl}".strip(" <->") or "GNS3 Link"
                    database.create_topology_link(
                        source_id=dev1_id,
                        target_id=dev2_id,
                        link_type="gns3",
                        label=link_lbl,
                        gns3_link_id=l.get("link_id"),
                        source_port_label=s_lbl or None,
                        target_port_label=t_lbl or None,
                        is_manual=0
                    )
                    created_count += 1
                except Exception:
                    pass

    return {"message": f"Successfully imported {created_count} link(s) from GNS3 project."}

@app.post("/api/gns3/projects/{project_id}/import-all")
def import_entire_gns3_project(project_id: str, payload: Optional[models.GNS3BatchImportRequest] = None):
    """Import all nodes and topology links from a GNS3 project in one click."""
    client = _create_gns3_client_from_settings()
    try:
        nodes = client.get_nodes(project_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 Communication Error: {str(e)}")

    if not nodes:
        raise HTTPException(status_code=404, detail="No nodes found in this GNS3 project.")

    imported_devices = []
    
    # If custom devices list was passed in payload, use it
    if payload and payload.devices and len(payload.devices) > 0:
        items = payload.devices
    else:
        # Auto-generate items with clean default IPs aligned with topology
        items = []
        for idx, n in enumerate(nodes, start=1):
            sug_type = n.get("suggested_type", "PC")
            name_lower = (n.get("name") or "").lower()
            if name_lower == "r1":
                default_ip = "192.168.10.1"
            elif name_lower == "sw1":
                default_ip = "192.168.10.2"
            elif name_lower == "sw2":
                default_ip = "192.168.20.2"
            elif name_lower == "pc1":
                default_ip = "192.168.10.11"
            elif name_lower == "pc2":
                default_ip = "192.168.10.12"
            elif name_lower == "pc3":
                default_ip = "192.168.10.13"
            elif name_lower == "pc4":
                default_ip = "192.168.20.14"
            elif name_lower == "pc5":
                default_ip = "192.168.20.15"
            elif name_lower == "pc6":
                default_ip = "192.168.20.16"
            elif sug_type == "Router":
                default_ip = f"192.168.10.{idx}"
            elif sug_type == "Switch":
                default_ip = f"192.168.10.{idx + 1}"
            else:
                default_ip = f"192.168.10.{10 + idx}"

            items.append(models.GNS3BatchImportItem(
                node_name=n.get("name", f"Node{idx}"),
                ip_address=default_ip,
                device_type=sug_type,
                description=f"Auto-imported from GNS3 ({n.get('node_type')})"
            ))

    for item in items:
        existing_by_ip = database.get_device_by_ip(item.ip_address)
        devices_all = database.get_all_devices()
        existing_by_name = next((d for d in devices_all if d["name"].lower() == item.node_name.lower()), None)

        if existing_by_name:
            database.update_device(
                device_id=existing_by_name["id"],
                name=item.node_name,
                ip_address=item.ip_address,
                device_type=item.device_type,
                description=item.description or "Imported from GNS3",
                is_monitored=1
            )
            imported_devices.append(database.get_device_by_id(existing_by_name["id"]))
        elif existing_by_ip:
            database.update_device(
                device_id=existing_by_ip["id"],
                name=item.node_name,
                ip_address=item.ip_address,
                device_type=item.device_type,
                description=item.description or "Imported from GNS3",
                is_monitored=1
            )
            imported_devices.append(database.get_device_by_id(existing_by_ip["id"]))
        else:
            dev_id = database.create_device(
                name=item.node_name,
                ip_address=item.ip_address,
                device_type=item.device_type,
                description=item.description or "Imported from GNS3",
                is_monitored=1
            )
            imported_devices.append(database.get_device_by_id(dev_id))

    # Import links if requested
    should_import_links = payload.import_links if payload else True
    links_count = 0
    if should_import_links:
        try:
            links = client.get_links(project_id)
            node_id_to_name = {n["node_id"]: n["name"] for n in nodes}
            all_devs = database.get_all_devices()
            name_to_id = {d["name"].lower(): d["id"] for d in all_devs}

            for l in links:
                n1_name = node_id_to_name.get(l.get("source_node_id"))
                n2_name = node_id_to_name.get(l.get("target_node_id"))
                if n1_name and n2_name:
                    d1 = name_to_id.get(n1_name.lower())
                    d2 = name_to_id.get(n2_name.lower())
                    if d1 and d2 and d1 != d2:
                        try:
                            s_lbl = l.get("source_label") or ""
                            t_lbl = l.get("target_label") or ""
                            link_lbl = f"{s_lbl} <-> {t_lbl}".strip(" <->") or "GNS3 Link"
                            database.create_topology_link(
                                source_id=d1,
                                target_id=d2,
                                link_type="gns3",
                                label=link_lbl,
                                gns3_link_id=l.get("link_id"),
                                source_port_label=s_lbl or None,
                                target_port_label=t_lbl or None,
                                is_manual=0
                            )
                            links_count += 1
                        except Exception:
                            pass
        except Exception:
            pass

    return {
        "message": f"Successfully imported {len(imported_devices)} device(s) and {links_count} link(s) from GNS3.",
        "devices": imported_devices,
        "links_count": links_count
    }


# ==========================================
# GNS3 LIVE BIDIRECTIONAL SYNC API
# ==========================================

@app.get("/api/gns3/sync/status")
def get_gns3_sync_status():
    """Get live bidirectional sync status and recent synchronization events."""
    return sync_manager.get_status()

@app.post("/api/gns3/sync/now")
def trigger_gns3_sync_now():
    """Force an immediate 2-way synchronization cycle with GNS3."""
    result = sync_manager.reconcile()
    if result.get("status") == "busy":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=result.get("message"))
    return sync_manager.get_status()

@app.post("/api/gns3/sync/toggle")
def toggle_gns3_sync():
    """Enable or disable automatic background synchronization with GNS3."""
    current = database.get_setting("gns3_auto_sync", "true").lower() == "true"
    new_val = "false" if current else "true"
    database.update_settings({"gns3_auto_sync": new_val})
    return {"auto_sync": new_val == "true", "message": f"GNS3 auto-sync set to {new_val}"}




# ==========================================
# GNS3 DISCOVERY & ADVANCED CONTROL API
# ==========================================

@app.get("/api/gns3/discovery")
def get_gns3_discovery():
    """
    Automatic GNS3 Device Discovery.
    Retrieves actual projects, nodes, ports, links, and console details from connected GNS3 server.
    """
    client = _create_gns3_client_from_settings()
    try:
        conn_test = client.test_connection()
        if not conn_test.get("connected"):
            return {
                "connected": False,
                "error": conn_test.get("message", "Cannot connect to GNS3 server."),
                "projects": [],
                "total_nodes": 0
            }

        projects = client.get_projects()
        selected_proj_id = database.get_setting("gns3_selected_project_id", "")
        devices = database.get_all_devices()
        registered_gns3_ids = {d.get("gns3_node_id"): d for d in devices if d.get("gns3_node_id")}
        registered_names = {d["name"].lower(): d for d in devices}

        discovery_projects = []
        total_discovered_nodes = 0

        for p in projects:
            p_id = p.get("project_id")
            p_name = p.get("name")
            p_status = p.get("status")
            
            try:
                nodes = client.get_nodes(p_id)
            except Exception:
                nodes = []

            try:
                links = client.get_links(p_id)
            except Exception:
                links = []

            formatted_nodes = []
            for n in nodes:
                n_id = n.get("node_id")
                n_name = n.get("name")
                n_type = n.get("node_type")
                n_status = n.get("status")
                c_port = n.get("console")
                c_host = n.get("console_host", "127.0.0.1")
                c_type = n.get("console_type", "telnet")

                matched_dev = registered_gns3_ids.get(n_id) or registered_names.get(n_name.lower() if n_name else "")

                formatted_nodes.append({
                    "node_id": n_id,
                    "node_name": n_name,
                    "project_id": p_id,
                    "project_name": p_name,
                    "node_type": n_type,
                    "gns3_status": n_status,
                    "console_port": c_port,
                    "console_host": c_host,
                    "console_type": c_type,
                    "ports_count": len(n.get("ports", [])),
                    "ports": n.get("ports", []),
                    "is_registered": bool(matched_dev),
                    "registered_device_id": matched_dev["id"] if matched_dev else None,
                    "registered_ip": matched_dev["ip_address"] if matched_dev else None,
                    "registered_ping_status": matched_dev["status"] if matched_dev else None
                })
                total_discovered_nodes += 1

            discovery_projects.append({
                "project_id": p_id,
                "project_name": p_name,
                "project_status": p_status,
                "is_selected": (p_id == selected_proj_id),
                "nodes_count": len(formatted_nodes),
                "links_count": len(links),
                "nodes": formatted_nodes,
                "links": links
            })

        return {
            "connected": True,
            "version": conn_test.get("version"),
            "controller_host": conn_test.get("controller_host"),
            "selected_project_id": selected_proj_id,
            "total_projects": len(projects),
            "total_nodes": total_discovered_nodes,
            "projects": discovery_projects
        }
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GNS3 Discovery Error: {str(e)}")

@app.get("/api/devices/{device_id}/gns3-info")
def get_device_gns3_info(device_id: int):
    """Retrieve verified real-time GNS3 hardware details for a specific device."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")

    client = _create_gns3_client_from_settings()
    proj_id = database.get_setting("gns3_selected_project_id", "")
    gns3_id = device.get("gns3_node_id")

    if not proj_id or not gns3_id:
        return {
            "associated": False,
            "message": "Device is not yet linked to an active GNS3 node.",
            "device": device
        }

    try:
        node = client.get_node(proj_id, gns3_id)
        if not node:
            return {"associated": False, "message": "Node not found on GNS3 server."}

        live_status = node.get("status", "unknown")
        if device.get("power_state") != live_status and live_status in ["started", "stopped", "suspended"]:
            database.update_device_power_state(device_id, live_status)
            device["power_state"] = live_status

        return {
            "associated": True,
            "device_id": device_id,
            "device_name": device["name"],
            "ip_address": device["ip_address"],
            "gns3_node_id": node.get("node_id"),
            "gns3_project_id": proj_id,
            "node_type": node.get("node_type"),
            "gns3_status": live_status,
            "console_port": node.get("console"),
            "console_host": node.get("console_host", "127.0.0.1"),
            "console_type": node.get("console_type", "telnet"),
            "ports": node.get("ports", []),
            "command_line": node.get("command_line", ""),
            "node_directory": node.get("node_directory", "")
        }
    except Exception as e:
        return {
            "associated": True,
            "error": f"Failed to query GNS3 server: {str(e)}",
            "gns3_node_id": gns3_id
        }

@app.post("/api/devices/{device_id}/control")
def execute_device_lifecycle_control(device_id: str, payload: models.DeviceLifecycleControlRequest):
    """
    Execute device lifecycle operations (start, stop, restart, suspend, resume, refresh)
    Verifies actual GNS3 state after execution and returns confirmed results.
    Accepts database integer ID or GNS3 node UUID.
    """
    dev_str = str(device_id).strip()
    device = database.get_device_by_id(int(dev_str)) if dev_str.isdigit() else database.get_device_by_gns3_node_id(dev_str)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found.")

    device_id_int = device["id"]
    gns3_id = device.get("gns3_node_id")
    client = _create_gns3_client_from_settings()
    proj_id = database.get_setting("gns3_selected_project_id", "")
    if not proj_id:
        projs = client.get_projects()
        if projs:
            proj_id = projs[0]["project_id"]

    if not gns3_id and proj_id:
        nodes = client.get_nodes(proj_id)
        match = next((n for n in nodes if n["name"].lower() == device["name"].lower()), None)
        if match:
            gns3_id = match["node_id"]
            database.update_device_gns3_node_id(device_id_int, gns3_id)

    if not gns3_id or not proj_id:
        raise HTTPException(status_code=400, detail="Device is not associated with an active GNS3 node.")

    action = payload.action.lower()
    try:
        if action in ("start", "resume"):
            client.start_node(proj_id, gns3_id)
            sync_manager.log_event("power", f"Started/Resumed '{device['name']}' in GNS3 simulator")
        elif action == "stop":
            client.stop_node(proj_id, gns3_id)
            sync_manager.log_event("power", f"Stopped '{device['name']}' in GNS3 simulator")
        elif action == "restart":
            client.restart_node(proj_id, gns3_id)
            sync_manager.log_event("power", f"Restarted '{device['name']}' in GNS3 simulator")
        elif action == "suspend":
            client.suspend_node(proj_id, gns3_id)
            sync_manager.log_event("power", f"Suspended '{device['name']}' in GNS3 simulator")
        elif action == "refresh":
            pass
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported lifecycle action '{action}'.")

        # Query live state from GNS3 server to verify operation
        node = client.get_node(proj_id, gns3_id)
        live_status = node.get("status", "unknown") if node else "unknown"

        if live_status in ["started", "stopped", "suspended"]:
            database.update_device_power_state(device_id_int, live_status)

        if node and node.get("console"):
            conn = database.get_device_connection(device_id_int)
            if conn and conn.get("connection_type") == "console":
                database.upsert_device_connection(
                    device_id=device_id_int,
                    connection_type=conn.get("connection_type", "console"),
                    platform=conn.get("platform", "vpcs"),
                    host=conn.get("host", "127.0.0.1"),
                    port=int(node["console"]),
                    username=conn.get("username", ""),
                    password=conn.get("password", ""),
                    enable_password=conn.get("enable_password", ""),
                    timeout_seconds=conn.get("timeout_seconds", 8)
                )

        return {
            "success": True,
            "device_id": device_id,
            "device_name": device["name"],
            "action": action,
            "verified_gns3_status": live_status,
            "console_port": node.get("console") if node else None,
            "message": f"Successfully performed '{action}' on '{device['name']}'. Verified status: {live_status}."
        }
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Operation '{action}' failed: {str(e)}")


# ==========================================
# DEVICE CONNECTION CONFIGURATION API
# ==========================================

@app.get("/api/devices/{device_id}/connection")
def get_device_connection_settings(device_id: int):
    """Retrieve connection configuration for a device with credentials safely masked."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")

    conn = database.get_device_connection(device_id)
    if not conn:
        platform = "vpcs" if "pc" in device["device_type"].lower() else ("cisco_ios" if device["device_type"] == "Router" else "generic")
        conn = {
            "device_id": device_id,
            "connection_type": "console",
            "platform": platform,
            "host": "127.0.0.1",
            "port": 5000,
            "username": "",
            "password": "",
            "enable_password": "",
            "timeout_seconds": 8
        }

    return {
        "device_id": device_id,
        "device_name": device["name"],
        "device_ip": device["ip_address"],
        "connection_type": conn.get("connection_type", "console"),
        "platform": conn.get("platform", "vpcs"),
        "host": conn.get("host", "127.0.0.1"),
        "port": conn.get("port", 5000),
        "username": conn.get("username", ""),
        "has_password": bool(conn.get("password")),
        "has_enable_password": bool(conn.get("enable_password")),
        "timeout_seconds": conn.get("timeout_seconds", 8),
        "supported_commands": cli_manager.get_supported_commands(conn.get("platform", "vpcs"))
    }

@app.put("/api/devices/{device_id}/connection")
def update_device_connection_settings(device_id: int, payload: models.DeviceConnectionUpdate):
    """Update connection credentials and configuration for a device."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")

    current = database.get_device_connection(device_id) or {}
    pwd = payload.password if payload.password is not None else current.get("password", "")
    en_pwd = payload.enable_password if payload.enable_password is not None else current.get("enable_password", "")

    conn_host = payload.host or "127.0.0.1"
    if payload.connection_type == "console" and (conn_host.startswith("127.") or not conn_host):
        conn_host = "127.0.0.1"

    database.upsert_device_connection(
        device_id=device_id,
        connection_type=payload.connection_type,
        platform=payload.platform,
        host=conn_host,
        port=payload.port or 5000,
        username=payload.username or "",
        password=pwd,
        enable_password=en_pwd,
        timeout_seconds=payload.timeout_seconds or 8
    )

    return get_device_connection_settings(device_id)


# ==========================================
# SAFE DEVICE CLI COMMAND API
# ==========================================

def _resolve_device_id(device_id: Any) -> int:
    """Helper to resolve a device_id parameter (integer or GNS3 node UUID or IP) to integer DB ID."""
    dev_str = str(device_id).strip()
    if dev_str.isdigit():
        return int(dev_str)
    dev = database.get_device_by_gns3_node_id(dev_str)
    if dev:
        return dev["id"]
    dev = database.get_device_by_ip(dev_str)
    if dev:
        return dev["id"]
    raise HTTPException(status_code=404, detail=f"Device '{device_id}' not found.")

@app.post("/api/devices/{device_id}/cli/exec")
def execute_device_cli_command(device_id: str, payload: models.CLICommandRequest):
    """
    Execute a validated diagnostic CLI command on a network device.
    Restricted to authorized diagnostic commands; prevents shell injection and concurrency collisions.
    Accepts DB integer ID or GNS3 node UUID.
    """
    dev_id = _resolve_device_id(device_id)
    result = cli_manager.execute_command(dev_id, payload.command)
    return result

@app.post("/api/devices/{device_id}/cli/ping")
def execute_ping_from_device(device_id: str, payload: models.DevicePingRequest):
    """
    Execute an actual ICMP ping probe originating directly from the target network device CLI.
    Tests network reachability from device's perspective (Cisco IOS or VPCS).
    Accepts DB integer ID or GNS3 node UUID.
    """
    dev_id = _resolve_device_id(device_id)
    result = cli_manager.execute_device_ping(dev_id, payload.target_ip, count=payload.count or 5)
    return result


# ==========================================
# INTERFACE MANAGEMENT & AUDITING API
# ==========================================

@app.get("/api/devices/{device_id}/interfaces")
def get_device_interfaces(device_id: str):
    """
    List verified interfaces and operational statuses for a network device.
    Strictly queries real live device CLI without any fabricated fallback interfaces.
    Accepts DB integer ID or GNS3 node UUID.
    """
    dev_id = _resolve_device_id(device_id)
    try:
        data = cli_manager.get_device_interfaces(dev_id)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/devices/{device_id}/interfaces/control")
def control_device_interface(device_id: str, payload: models.InterfaceControlRequest):
    """
    Change interface administrative state (shutdown / no_shutdown) on Cisco IOS devices.
    Records operation in audit log and verifies resulting interface state.
    VPCS devices reject interface shutdown honestly.
    Accepts DB integer ID or GNS3 node UUID.
    """
    dev_id = _resolve_device_id(device_id)
    try:
        res = cli_manager.set_interface_state(dev_id, payload.interface_name, payload.action)
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        err_msg = str(e)
        if "refused" in err_msg.lower() or "10061" in err_msg or "timed out" in err_msg.lower():
            dev = database.get_device_by_id(dev_id) or {}
            dname = dev.get("name", f"Device #{dev_id}")
            raise HTTPException(
                status_code=400,
                detail=f"تعذّر الاتصال بـ Console الجهاز {dname} — تأكد إن الجهاز شغال (Started) في GNS3 وأعد المحاولة. ({err_msg})"
            )
        raise HTTPException(status_code=400, detail=err_msg)

@app.post("/api/devices/{device_id}/interfaces/configure")
def configure_device_interface_endpoint(device_id: int, payload: models.InterfaceConfigureRequest):
    """
    Apply verified Cisco IOS interface configuration.
    Supports description, IP, VLAN, trunk, speed/duplex, port security, portfast, etherchannel, dhcp client, shutdown.
    Requires explicit confirmation, verifies resulting configuration, and writes to audit log.
    """
    try:
        res = cli_manager.configure_interface(
            device_id=device_id,
            interface_name=payload.interface_name,
            action=payload.action,
            description=payload.description,
            ip_address=payload.ip_address,
            subnet_mask=payload.subnet_mask,
            vlan_id=payload.vlan_id,
            switchport_mode=payload.switchport_mode,
            speed=payload.speed,
            duplex=payload.duplex,
            max_mac=payload.max_mac,
            violation=payload.violation,
            bpduguard=payload.bpduguard,
            channel_group=payload.channel_group,
            channel_mode=payload.channel_mode
        )
        # Bidirectional Port IP -> Device IP sync: if port IP changed, update both port & device IP
        if payload.action == "set_ip" and payload.ip_address:
            new_ip = payload.ip_address.strip()
            database.upsert_device_interface(
                device_id=device_id,
                interface_name=payload.interface_name,
                ip_address=new_ip,
                admin_status="up",
                oper_status="up",
            )
            dev = database.get_device_by_id(device_id)
            owner = database.get_device_by_ip(new_ip)
            if dev and (not owner or owner["id"] == device_id):
                database.update_device(
                    device_id=device_id,
                    name=dev["name"],
                    ip_address=new_ip,
                    device_type=dev["device_type"],
                    description=dev.get("description", ""),
                    is_monitored=dev.get("is_monitored", 1),
                )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==========================================
# CISCO IOS VLAN MANAGEMENT STUDIO ENDPOINTS
# ==========================================

@app.get("/api/devices/{device_id}/vlans")
def get_device_vlans_endpoint(device_id: int):
    """Retrieves live VLAN database from Cisco IOS switch with assigned ports."""
    try:
        return cli_manager.get_device_vlans(device_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/devices/{device_id}/vlans/create")
def create_device_vlan_endpoint(device_id: int, payload: models.VLANCreateRequest):
    """Creates a new VLAN on a Cisco switch and verifies via 'show vlan brief'."""
    try:
        return cli_manager.create_vlan(device_id, payload.vlan_id, payload.name)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/devices/{device_id}/vlans/{vlan_id}/name")
def rename_device_vlan_endpoint(device_id: int, vlan_id: int, payload: models.VLANRenameRequest):
    """Renames an existing VLAN and verifies the change."""
    try:
        return cli_manager.rename_vlan(device_id, vlan_id, payload.name)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/devices/{device_id}/vlans/{vlan_id}")
def delete_device_vlan_endpoint(device_id: int, vlan_id: int):
    """Deletes a VLAN after verifying it is not in use by any active ports."""
    try:
        return cli_manager.delete_vlan(device_id, vlan_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/devices/{device_id}/vlans/assign")
def assign_vlan_to_port_endpoint(device_id: int, payload: models.VLANAssignRequest):
    """Assigns an existing VLAN to a specific switchport interface."""
    try:
        return cli_manager.assign_vlan_to_port(device_id, payload.interface_name, payload.vlan_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==========================================
# ROUTER & ADVANCED SWITCH PROVISIONING ENDPOINTS
# ==========================================

@app.post("/api/devices/{device_id}/ospf/configure")
def configure_device_ospf_endpoint(device_id: int, payload: models.RouterOSPFRequest):
    """Configures OSPF routing process, router ID, and networks on Cisco router."""
    try:
        return cli_manager.configure_ospf(device_id, payload.process_id, payload.router_id, payload.networks)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/devices/{device_id}/dhcp-server/configure")
def configure_device_dhcp_server_endpoint(device_id: int, payload: models.RouterDHCPServerRequest):
    """Configures Cisco IOS DHCP Server pool, gateway, DNS, and excluded ranges."""
    try:
        return cli_manager.configure_dhcp_server(
            device_id=device_id,
            pool_name=payload.pool_name,
            network=payload.network,
            subnet_mask=payload.subnet_mask,
            default_router=payload.default_router,
            dns_server=payload.dns_server,
            excluded_low=payload.excluded_low,
            excluded_high=payload.excluded_high
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/devices/{device_id}/stp/configure")
def configure_device_stp_endpoint(device_id: int, payload: models.SwitchSTPConfigRequest):
    """Configures Spanning Tree Bridge Priority on Cisco switch."""
    try:
        return cli_manager.configure_switch_stp(device_id, payload.vlan_id, payload.priority)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/devices/{device_id}/interfaces/vpcs-ip")
def configure_vpcs_ip_address(device_id: int, payload: models.VPCSIPConfigRequest):
    """
    Explicitly configure IP address and gateway on a VPCS device via its console.
    Replaces deceptive interface shutdown tricks with an honest IP configuration tool.
    """
    res = cli_manager.configure_vpcs_ip(device_id, payload.ip_address, payload.gateway)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "VPCS IP configuration failed"))
    return res

@app.post("/api/devices/{device_id}/interfaces/vpcs-clear-ip")
def clear_vpcs_ip_address(device_id: int):
    """
    Explicitly clear IP address on a VPCS device via its console ('clear ip').
    Logged clearly as an IP reset operation, not a physical port shutdown.
    """
    res = cli_manager.clear_vpcs_ip(device_id)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "VPCS clear IP failed"))
    return res

@app.get("/api/interfaces/audit-logs")
def get_interface_audit_logs(device_id: Optional[int] = None, limit: int = Query(default=50, ge=1, le=500)):
    """Retrieve historical audit logs for interface and IP state changes."""
    return database.get_interface_audit_logs(device_id=device_id, limit=limit)


# ==========================================
# CONFIGURATION BACKUP & COMPARISON API
# ==========================================

@app.post("/api/backups/create")
def create_backup_endpoint(payload: models.ConfigBackupRequest):
    """
    Retrieve real running-configuration from actual device CLI and save to historical disk storage.
    Records metadata in SQLite and verifies retrieval success. Never fabricates configuration text.
    """
    result = cli_manager.create_device_backup(payload.device_id)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Backup failed"))
    return result

@app.get("/api/backups")
def list_backups(device_id: Optional[int] = None):
    """Retrieve historical configuration backup records with optional device filtering."""
    return database.get_config_backups(device_id=device_id)

@app.get("/api/backups/{backup_id}")
def get_backup_detail(backup_id: int):
    """Retrieve full configuration backup file contents safely, protecting sensitive credentials."""
    b = database.get_config_backup_by_id(backup_id)
    if not b:
        raise HTTPException(status_code=404, detail="Backup record not found.")
    
    file_path = b.get("file_path")
    content = ""
    if file_path and os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception as e:
            content = f"Error reading backup file: {e}"
    else:
        content = "Backup file not found on disk."

    b_dict = dict(b)
    b_dict["content"] = content
    return b_dict

@app.post("/api/backups/compare")
def compare_backups_endpoint(payload: models.ConfigCompareRequest):
    """
    Perform a unified line-by-line diff comparison between two saved configuration backups.
    Highlights additions, deletions, modifications, and timestamps.
    """
    result = cli_manager.compare_backups(payload.backup_id_1, payload.backup_id_2)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Comparison failed"))
    return result

@app.delete("/api/backups/{backup_id}")
def delete_backup_endpoint(backup_id: int):
    """Delete a configuration backup record and remove its file from disk storage."""
    b = database.get_config_backup_by_id(backup_id)
    if not b:
        raise HTTPException(status_code=404, detail="Backup record not found.")
    
    file_path = b.get("file_path")
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass

    database.delete_config_backup(backup_id)
    return {"message": f"Backup #{backup_id} deleted successfully."}


# ==========================================
# TROUBLESHOOTING CENTER API
# ==========================================

@app.post("/api/troubleshoot/ping")
def troubleshoot_ping(payload: models.TroubleshootPingRequest):
    """
    Run real on-demand ICMP ping diagnostic to any target IP or hostname.
    Measures RTT statistics, packet loss, and execution duration.
    """
    return diagnostics.run_ping_diagnostic(
        target=payload.target,
        count=payload.count or 3,
        timeout_ms=payload.timeout_ms or 1000
    )

@app.post("/api/troubleshoot/traceroute")
def troubleshoot_traceroute(payload: models.TroubleshootTracerouteRequest):
    """
    Run real traceroute diagnostic using system network utilities.
    Returns hop-by-hop latency and IP information.
    """
    return diagnostics.run_traceroute_diagnostic(
        target=payload.target,
        max_hops=payload.max_hops or 15
    )

@app.post("/api/troubleshoot/tcp-port")
def troubleshoot_tcp_port(payload: models.TroubleshootTCPPortRequest):
    """
    Test TCP port connectivity to target host and port.
    Identifies OPEN, CLOSED (refused), or FILTERED (firewalled/timeout) states.
    """
    return diagnostics.run_tcp_port_diagnostic(
        host=payload.host,
        port=payload.port,
        timeout_seconds=payload.timeout_seconds or 3.0
    )

@app.post("/api/troubleshoot/dns")
def troubleshoot_dns(payload: models.TroubleshootDNSRequest):
    """
    Perform forward or reverse DNS resolution diagnostic.
    Resolves domain to IP addresses, or IP to reverse PTR hostname.
    """
    return diagnostics.run_dns_diagnostic(query=payload.query)

@app.post("/api/troubleshoot/device-check")
def troubleshoot_device_check(payload: models.TroubleshootDeviceCheckRequest):
    """
    Execute an exhaustive live diagnostic health check for a device:
    - Ping reachability
    - GNS3 simulator hardware state
    - Console port TCP connectivity
    - Active fault incidents and latency metrics
    """
    dev = database.get_device_by_id(payload.device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device #{payload.device_id} not found.")
    return diagnostics.run_device_health_check(device_id=payload.device_id)


# ==========================================
# FEATURE 1: INTERFACE MONITORING API
# ==========================================

@app.get("/api/interfaces/summary")
def get_interfaces_summary_endpoint():
    """Retrieve high-level interface summary statistics and distributions."""
    return database.get_interface_summary_stats()

@app.get("/api/interfaces/detail")
def get_interface_detail_endpoint(device_id: int = Query(...), interface_name: str = Query(...)):
    """Retrieve full detail profile for an interface including peer link, history, and capabilities."""
    detail = database.get_interface_detail(device_id, interface_name)
    if not detail:
        raise HTTPException(status_code=404, detail="Interface not found")
    return detail

@app.get("/api/interfaces/metrics")
def get_interface_metrics_endpoint(device_id: int = Query(...), interface_name: str = Query(...), range: str = Query("1h")):
    """Retrieve historical time series traffic metrics (bandwidth, packet rates, errors, discards)."""
    return database.get_interface_traffic_history(device_id, interface_name, time_range=range)

@app.get("/api/interfaces/status")
def get_interfaces_status(device_id: Optional[int] = Query(None)):
    """Retrieve all current interface states, counters, IPs, and administrative statuses."""
    return database.get_device_interfaces(device_id=device_id)

@app.post("/api/interfaces/poll")
def poll_interfaces():
    """Trigger an immediate live telemetry poll of interfaces across all network devices."""
    return interface_monitor.poll_all_interfaces()

@app.get("/api/interfaces/history")
def get_all_interface_history_endpoint(device_id: Optional[int] = Query(None), limit: int = Query(100)):
    """Retrieve historical state transitions across all devices or a specific device."""
    return database.get_interface_history(device_id=device_id, limit=limit)

@app.get("/api/devices/{device_id}/interfaces/history")
def get_interface_history_endpoint(device_id: int, limit: int = Query(100)):
    """Retrieve historical state transitions for a device's interfaces."""
    return database.get_interface_history(device_id=device_id, limit=limit)


# ==========================================
# FEATURE 2: LINK FAILURE DETECTION API
# ==========================================

@app.get("/api/topology/link-status")
def get_topology_link_status():
    """Retrieve real-time link health, endpoints, and failure states."""
    statuses = database.get_all_link_statuses()
    if not statuses:
        # Initial run if empty
        statuses = link_monitor.evaluate_all_links()
    return statuses

@app.post("/api/topology/link-status/evaluate")
def evaluate_topology_links():
    """Force re-evaluation of all network link states using multi-source evidence."""
    return link_monitor.evaluate_all_links()


# ==========================================
# FEATURE 3: ROOT CAUSE ANALYSIS (RCA) API
# ==========================================

@app.get("/api/rca/incidents")
def get_rca_incidents():
    """Retrieve active Root Cause Analysis incidents with grouped symptoms and confidence."""
    active = database.get_active_rca_incidents()
    for inc in active:
        # Parse JSON fields for cleaner frontend consumption
        for f in ["affected_devices", "related_symptoms", "evidence", "affected_subnets"]:
            if isinstance(inc.get(f), str):
                try:
                    inc[f] = json.loads(inc[f])
                except Exception:
                    inc[f] = []
        if "affected_subnets" not in inc or not isinstance(inc.get("affected_subnets"), list):
            inc["affected_subnets"] = []
        if "recommended_action" not in inc or inc.get("recommended_action") is None:
            inc["recommended_action"] = ""
        inc["confidence_percentage"] = f"{int(inc.get('confidence_score', 0.9) * 100)}%"
    return active

@app.get("/api/rca/history")
def get_rca_history_endpoint(limit: int = Query(50)):
    """Retrieve historical RCA incidents."""
    history = database.get_rca_history(limit=limit)
    for inc in history:
        for f in ["affected_devices", "related_symptoms", "evidence", "affected_subnets"]:
            if isinstance(inc.get(f), str):
                try:
                    inc[f] = json.loads(inc[f])
                except Exception:
                    inc[f] = []
        if "affected_subnets" not in inc or not isinstance(inc.get("affected_subnets"), list):
            inc["affected_subnets"] = []
        if "recommended_action" not in inc or inc.get("recommended_action") is None:
            inc["recommended_action"] = ""
    return history

@app.post("/api/rca/analyze")
def trigger_rca_analysis():
    """Trigger immediate Root Cause Analysis correlation pass."""
    return rca_engine.analyze()


# ==========================================
# FEATURE 4: ROUTING MONITORING API (OSPF / EIGRP)
# ==========================================

@app.get("/api/routing/ospf-neighbors")
def get_ospf_neighbors(device_id: Optional[int] = Query(None)):
    """Retrieve OSPF neighbors across routers and switches."""
    return database.get_routing_neighbors(device_id=device_id, protocol="OSPF")

@app.get("/api/routing/routes")
def get_routing_routes():
    """Retrieve real routing tables from routers and Layer 3 switches."""
    return routing_monitor.poll_all_routing()

@app.post("/api/routing/poll")
def poll_routing_endpoint():
    """Force an immediate routing table and OSPF neighbor poll."""
    return routing_monitor.poll_all_routing()


@app.get("/api/snmp/status")
def get_snmp_status():
    """Retrieve SNMP poller health and reachable devices summary."""
    return snmp_engine.poll_all_devices()

@app.post("/api/snmp/poll")
def trigger_snmp_poll():
    """Trigger on-demand SNMP v2c telemetry sweep across all network devices."""
    return snmp_engine.poll_all_devices()

@app.get("/api/snmp/devices/{device_id}")
def get_device_snmp_telemetry(device_id: int):
    """Poll and return detailed SNMP MIB metrics for a single device."""
    dev = database.get_device_by_id(device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")
    return snmp_engine.poll_device(dev)

@app.post("/api/snmp/devices/{device_id}/enable")
def enable_cisco_snmp(device_id: int, community: str = "public"):
    """Configures Cisco IOS SNMP agent ('snmp-server community <community> RO') via CLI."""
    dev = database.get_device_by_id(device_id)
    if not dev:
        raise HTTPException(status_code=404, detail=f"Device {device_id} not found.")
    cmd = f"configure terminal\nsnmp-server community {community} RO\nsnmp-server enable traps\nend"
    res = cli_manager.execute_command(device_id, cmd)
    return {"status": "success", "device": dev["name"], "command_result": res}


# ==========================================
# UNIFIED MONITORING SCHEDULER API
# ==========================================

@app.get("/api/scheduler/status")
def get_scheduler_status():
    """Returns real-time execution status and health across all autonomous monitoring tasks."""
    return monitoring_scheduler.get_status()

@app.post("/api/scheduler/tasks/{task_name}/trigger")
def trigger_scheduler_task(task_name: str):
    """Manually triggers an immediate cycle for a specific scheduled task."""
    res = monitoring_scheduler.trigger_task_now(task_name)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("error"))
    return res

class SchedulerTaskConfigUpdate(BaseModel):
    interval_seconds: Optional[int] = None
    enabled: Optional[bool] = None

@app.post("/api/scheduler/tasks/{task_name}/config")
def update_scheduler_task_config(task_name: str, payload: SchedulerTaskConfigUpdate):
    """Dynamically adjust execution interval or enable/disable a monitoring task."""
    res = monitoring_scheduler.update_task_config(task_name, payload.interval_seconds, payload.enabled)
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("error"))
    return res


# ==========================================
# FEATURE 7: LAYER 2 VLAN, STP & DUPLEX API
# ==========================================

@app.get("/api/l2/vlan-stp")
def get_l2_vlan_stp(device_id: Optional[int] = Query(None), data_type: Optional[str] = Query(None)):
    """Retrieve Layer 2 VLAN and STP topology states."""
    data = database.get_l2_data(device_id=device_id, data_type=data_type)
    for row in data:
        if isinstance(row.get("data_json"), str):
            try:
                row["data"] = json.loads(row["data_json"])
            except Exception:
                row["data"] = row["data_json"]
    return data

@app.get("/api/l2/duplex-mismatches")
def get_duplex_mismatches():
    """Retrieve detected duplex and speed mismatches across network links."""
    return l2_monitor.detect_duplex_mismatches()

@app.post("/api/l2/poll")
def poll_l2_endpoint():
    """Force an immediate Layer 2 VLAN, STP, and Duplex poll."""
    return l2_monitor.poll_all_l2()


# ==========================================
# ADVANCED FEATURE 2: CONFIGURATION BACKUPS & DRIFT API
# ==========================================

@app.post("/api/config/backup/{device_id}")
def backup_device_config_endpoint(device_id: int):
    """Take genuine Cisco running-configuration backup and check for drift."""
    res = config_drift.backup_device_config(device_id)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Backup failed"))
    return res

@app.get("/api/config/backups")
def get_config_backups_endpoint(device_id: Optional[int] = Query(None), limit: int = Query(30)):
    """Retrieve list of saved configuration snapshots."""
    return database.get_config_backups(device_id=device_id, limit=limit)

@app.get("/api/config/backups/{backup_id}")
def get_single_backup_endpoint(backup_id: int):
    """Retrieve specific configuration backup snapshot including full text."""
    backup = database.get_config_backup_by_id(backup_id)
    if not backup:
        raise HTTPException(status_code=404, detail="Configuration backup not found.")
    fpath = backup.get("file_path")
    if fpath:
        try:
            from config_drift import validate_safe_backup_path
            validate_safe_backup_path(fpath)
        except Exception:
            backup["file_path"] = "[PATH_TRAVERSAL_PREVENTED]"
    return backup

@app.post("/api/config/compare")
def compare_snapshots_endpoint(payload: Dict[str, Any]):
    """Compare any two saved configuration snapshots."""
    b1_id = payload.get("backup_id_1")
    b2_id = payload.get("backup_id_2")
    if not b1_id or not b2_id:
        raise HTTPException(status_code=400, detail="Must provide both backup_id_1 and backup_id_2.")
    return config_drift.compare_snapshots(int(b1_id), int(b2_id))

@app.post("/api/config/drift/check/{device_id}")
def check_drift_endpoint(device_id: int):
    """Check live device configuration against baseline snapshot for drift."""
    return config_drift.check_device_drift(device_id)

@app.get("/api/config/drift/history")
def get_drift_history_endpoint(device_id: Optional[int] = Query(None), limit: int = Query(30)):
    """Retrieve historical configuration drift audit logs."""
    return database.get_config_drift_records(device_id=device_id, limit=limit)

@app.post("/api/config/restore/{device_id}")
def restore_config_endpoint(device_id: int, payload: Dict[str, Any]):
    """Restore a previously saved configuration snapshot after explicit user confirmation."""
    backup_id = payload.get("backup_id")
    confirmed = bool(payload.get("confirmed", False))
    if not backup_id:
        raise HTTPException(status_code=400, detail="backup_id is required.")
    res = config_drift.restore_configuration(device_id, int(backup_id), confirmed=confirmed)
    if not res.get("success") and res.get("confirmation_required"):
        return JSONResponse(status_code=409, content=res)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Restore failed"))
    return res


# ==========================================
# ADVANCED FEATURE 3: AUTOMATED FAULT RECOVERY API
# ==========================================

@app.get("/api/recovery/recommendations")
def get_recovery_recommendations_endpoint(status: Optional[str] = Query(None), limit: int = Query(30)):
    """Retrieve active automated recovery recommendations."""
    # Run a generation pass to ensure latest active incidents have recommendations
    recovery_manager.generate_recommendations()
    return database.get_recovery_recommendations(status=status, limit=limit)

@app.post("/api/recovery/recommendations/generate")
def generate_recommendations_endpoint():
    """Scan active incidents and generate new recovery recommendations."""
    return recovery_manager.generate_recommendations()

@app.post("/api/recovery/recommendations/{rec_id}/approve")
def approve_recovery_endpoint(rec_id: int, payload: Dict[str, Any] = {}):
    """Approve and execute a proposed fault recovery action."""
    operator = payload.get("operator", "admin")
    res = recovery_manager.execute_approved_recovery(rec_id, operator=operator)
    if not res.get("success"):
        return JSONResponse(status_code=400, content=res)
    return res

@app.post("/api/recovery/recommendations/{rec_id}/reject")
def reject_recovery_endpoint(rec_id: int, payload: Dict[str, Any] = {}):
    """Reject a proposed fault recovery action."""
    operator = payload.get("operator", "admin")
    return recovery_manager.reject_recovery(rec_id, operator=operator)

@app.post("/api/recovery/recommendations/{rec_id}/rollback")
def rollback_recovery_endpoint(rec_id: int, payload: Dict[str, Any] = {}):
    """Roll back a previously executed recovery action."""
    operator = payload.get("operator", "admin")
    res = recovery_manager.execute_rollback(rec_id, operator=operator)
    if not res.get("success"):
        return JSONResponse(status_code=400, content=res)
    return res

@app.get("/api/recovery/audit-logs")
def get_recovery_audit_logs_endpoint(limit: int = Query(50)):
    """Retrieve audit history of all approved/rejected recovery executions."""
    return database.get_recovery_audit_logs(limit=limit)


# ==========================================
# ML ANALYTICS (SCIKIT-LEARN) & MODULAR SERVICES API
# ==========================================

from ml_engine import ml_engine
from drift_service import drift_service
from compliance_service import compliance_service
from gns3_service import gns3_service
from gemini_service import gemini_service
from topology_service import topology_service


@app.get("/api/ml/anomalies")
def get_ml_anomalies():
    """Run IsolationForest anomaly detection across all network devices."""
    return ml_engine.detect_anomalies()


@app.get("/api/ml/risk-scores")
def get_ml_risk_scores():
    """Predict per-device Health & Risk Scores using RandomForest."""
    return ml_engine.predict_device_risks()


@app.get("/api/ml/noise-filter")
def get_ml_noise_filter():
    """Classify recent device readings into normal, transient_noise, or real_fault."""
    return ml_engine.run_noise_filter_all()


@app.post("/api/ml/retrain")
def retrain_ml_models():
    """Force retrain of IsolationForest and RandomForest models."""
    ml_engine.ensure_trained(force=True)
    return {"success": True, "trained_at": ml_engine._last_trained_at}


@app.post("/api/drift/golden/{device_id}")
def set_golden_config_endpoint(device_id: int, payload: Dict[str, Any] = {}):
    """Save Golden Config baseline for a device."""
    res = drift_service.set_golden_config(device_id, config_text=payload.get("config_text"))
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Failed to save Golden Config"))
    return res


@app.get("/api/drift/check/{device_id}")
def check_golden_drift_endpoint(device_id: int):
    """Compare current device configuration against Golden Config."""
    return drift_service.check_drift(device_id)


@app.get("/api/drift/check-all")
def check_all_golden_drift_endpoint():
    """Compare all Cisco devices against their Golden Config baselines."""
    return drift_service.check_all_devices_drift()


@app.get("/api/compliance/audit")
def audit_all_compliance_endpoint():
    """Audit all devices against SSH, NTP, SNMP, VLAN, Security, and Syslog compliance rules."""
    return compliance_service.audit_all_devices()


@app.get("/api/compliance/audit/{device_id}")
def audit_device_compliance_endpoint(device_id: int):
    """Audit a single device against compliance rules."""
    return compliance_service.audit_device(device_id)


@app.get("/api/gns3/service/topology")
async def gns3_service_pull_topology(
    project_id: Optional[str] = Query(None),
    force_refresh: bool = Query(False)
):
    """Pull live topology from GNS3 using parallel httpx.AsyncClient + RAM TTL cache."""
    return await gns3_service.pull_topology_fast(project_id=project_id, force_refresh=force_refresh)


@app.get("/api/gns3/service/adaptive-polling")
def gns3_service_adaptive_polling():
    """Return AI-driven adaptive GNS3 polling intervals computed by scikit-learn."""
    return gns3_service.compute_adaptive_polling_plan()


@app.post("/api/gns3/service/batch-power")
async def gns3_service_batch_power(payload: Dict[str, Any]):
    """Start or stop multiple GNS3 devices concurrently via asyncio.gather."""
    device_ids = [int(x) for x in (payload.get("device_ids") or [])]
    action = str(payload.get("action", "start"))
    if not device_ids:
        raise HTTPException(status_code=400, detail="device_ids list is required.")
    return await gns3_service.batch_device_power(device_ids, action)


@app.post("/api/ai/gemini/analyze")
async def gemini_analyze_network(payload: Dict[str, Any] = {}):
    """Non-blocking NOC health analysis using gemini-3-flash-preview (with local ML fallback)."""
    question = payload.get("question")
    return await gemini_service.analyze_network_health(question=question)


@app.post("/api/gns3/service/power/{device_id}")
def gns3_service_power(device_id: int, payload: Dict[str, Any]):
    """Start or stop a GNS3 device via gns3_service."""
    action = str(payload.get("action", "start"))
    res = gns3_service.set_device_power(device_id, action)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Power operation failed"))
    return res


@app.post("/api/gns3/service/push-config/{device_id}")
def gns3_service_push_config(device_id: int, payload: Dict[str, Any]):
    """Push CLI configuration commands directly over GNS3 Console."""
    commands = payload.get("commands") or []
    if isinstance(commands, str):
        commands = [l for l in commands.splitlines() if l.strip()]
    res = gns3_service.push_config_via_console(device_id, commands)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Console config push failed"))
    return res


@app.get("/api/topology/service/graph")
def topology_service_graph():
    """Return enriched topology graph with live link statuses."""
    g = topology_service.build_graph()
    return {
        "devices_count": len(g["devices_by_id"]),
        "links_count": len(g["links"]),
        "links": g["links"]
    }


@app.post("/api/topology/service/trace-pdu")
def topology_service_trace_pdu(payload: Dict[str, Any]):
    """Simulate hop-by-hop PDU packet trace between source and target devices."""
    src_id = payload.get("source_device_id")
    dst_id = payload.get("target_device_id")
    protocol = str(payload.get("protocol", "ICMP"))
    if not src_id or not dst_id:
        raise HTTPException(status_code=400, detail="source_device_id and target_device_id are required.")
    return topology_service.trace_pdu(int(src_id), int(dst_id), protocol=protocol)


# ==========================================
# SERVE FRONTEND STATIC FILES & FAVICON
# ==========================================

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Return 204 No Content for favicon to keep browser console clean."""
    from fastapi.responses import Response
    return Response(status_code=204)

@app.middleware("http")
async def no_cache_static_middleware(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static/") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response


if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
def serve_index():
    index_file = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Frontend not found. Please ensure frontend/index.html exists."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
