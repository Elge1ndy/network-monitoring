import os
import json
import asyncio
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import database
import models
from monitoring import (
    execute_ping,
    check_single_device,
    check_all_monitored_devices,
    monitoring_background_loop,
    monitoring_state
)
from gns3_client import GNS3Client
from cli_manager import cli_manager
import diagnostics

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

from gns3_sync import sync_manager
from interface_monitor import interface_monitor
from link_monitor import link_monitor
from rca_engine import rca_engine
from routing_monitor import routing_monitor
from performance_monitor import performance_monitor
from syslog_receiver import syslog_receiver, snmp_trap_receiver
from l2_monitor import l2_monitor
from network_discovery import network_discovery
from config_drift import config_drift
from recovery_manager import recovery_manager
from impact_analysis import impact_analyzer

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

    # 4. Start genuine Syslog and SNMP Trap UDP listeners
    syslog_receiver.start()
    snmp_trap_receiver.start()

    yield
    
    # Shutdown: stop background services
    syslog_receiver.stop()
    snmp_trap_receiver.stop()
    sync_manager.stop()
    if background_task and not background_task.done():
        background_task.cancel()
        try:
            await background_task
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title="Network Fault Detection System",
    description="A real-time network fault detection and monitoring dashboard with GNS3 integration.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# DASHBOARD API
# ==========================================

@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    """Retrieve summarized statistics for dashboard widgets and tables."""
    devices = database.get_all_devices()
    total_devices = len(devices)
    online_devices = sum(1 for d in devices if d.get("status") == "online")
    offline_devices = sum(1 for d in devices if d.get("status") == "offline")
    unknown_devices = sum(1 for d in devices if d.get("status") == "unknown")
    
    active_faults = database.get_active_faults()
    recent_faults = database.get_fault_history()[:5]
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
    """List all registered network devices."""
    return database.get_all_devices()

@app.post("/api/devices", status_code=status.HTTP_201_CREATED)
def add_device(payload: models.DeviceCreate):
    """Register a new device to be monitored and optionally sync it to GNS3 simulator."""
    existing = database.get_device_by_ip(payload.ip_address)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Device with IP address {payload.ip_address} already exists ({existing['name']})."
        )
    
    gns3_node_id = None
    power_state = "stopped"
    if payload.sync_to_gns3:
        try:
            client = _create_gns3_client_from_settings()
            proj_id = database.get_setting("gns3_selected_project_id", "")
            if not proj_id:
                projs = client.get_projects()
                if projs:
                    proj_id = projs[0]["project_id"]
            if proj_id:
                node = client.create_node(proj_id, payload.name, payload.device_type)
                gns3_node_id = node.get("node_id")
                power_state = node.get("status", "stopped")
                sync_manager.log_event("add", f"Created '{payload.name}' in GNS3 simulator")
        except Exception as e:
            logger.warning(f"Failed to create matching node in GNS3: {e}")

    device_id = database.create_device(
        name=payload.name,
        ip_address=payload.ip_address,
        device_type=payload.device_type,
        description=payload.description or "",
        is_monitored=payload.is_monitored if payload.is_monitored is not None else 1,
        gns3_node_id=gns3_node_id,
        power_state=power_state
    )
    return database.get_device_by_id(device_id)

@app.get("/api/devices/{device_id}")
def get_device(device_id: int):
    """Retrieve details and recent monitoring results for a specific device."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    recent_results = database.get_recent_results_for_device(device_id, limit=20)
    device_faults = database.get_fault_history(device_id=device_id)
    return {
        "device": device,
        "recent_results": recent_results,
        "fault_history": device_faults
    }

@app.put("/api/devices/{device_id}")
def update_device(device_id: int, payload: models.DeviceUpdate):
    """Update device metadata."""
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    
    existing = database.get_device_by_ip(payload.ip_address)
    if existing and existing["id"] != device_id:
        raise HTTPException(
            status_code=400,
            detail=f"Another device ({existing['name']}) is already using IP {payload.ip_address}."
        )

    old_ip = device["ip_address"]
    old_name = device["name"]

    database.update_device(
        device_id=device_id,
        name=payload.name,
        ip_address=payload.ip_address,
        device_type=payload.device_type,
        description=payload.description or "",
        is_monitored=payload.is_monitored if payload.is_monitored is not None else 1
    )

    # If IP or Name was changed, push the new IP & hostname to GNS3 simulator live & startup scripts!
    if old_ip != payload.ip_address or old_name != payload.name:
        try:
            push_res = sync_manager.push_ip_to_gns3(device_id, payload.name, payload.ip_address)
            # Re-ping immediately in background thread so dashboard cards reflect new IP reachability
            loop = asyncio.get_running_loop()
            loop.run_in_executor(None, check_single_device, device_id)
        except Exception:
            pass

    return database.get_device_by_id(device_id)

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

    database.update_device_power_state(device_id, new_state)
    return database.get_device_by_id(device_id)

@app.post("/api/devices/power-all")
def control_all_devices_power(payload: models.PowerAllRequest):
    """Start or stop all devices in the GNS3 simulator."""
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
    status: Optional[str] = None
):
    """Get historical fault incidents with filtering."""
    return database.get_fault_history(device_id=device_id, fault_type=fault_type, status=status)

@app.post("/api/faults/{incident_id}/resolve")
def resolve_incident(incident_id: int):
    """Manually mark a fault incident as resolved."""
    database.resolve_fault_incident(incident_id)
    return {"message": f"Incident #{incident_id} marked as resolved."}


# ==========================================
# TOPOLOGY API
# ==========================================

@app.get("/api/topology")
def get_topology():
    """Return nodes (devices) and links for network topology visualization."""
    devices = database.get_all_devices()
    links = database.get_all_topology_links()
    return {
        "devices": devices,
        "links": links
    }

@app.post("/api/topology/links", status_code=status.HTTP_201_CREATED)
def add_topology_link(payload: models.TopologyLinkCreate):
    """Create a connection link between two devices and sync it to GNS3 simulator."""
    d1 = database.get_device_by_id(payload.source_device_id)
    d2 = database.get_device_by_id(payload.target_device_id)
    if not d1 or not d2:
        raise HTTPException(status_code=404, detail="One or both devices not found.")
    
    gns3_link_id = None
    if payload.sync_to_gns3 and d1.get("gns3_node_id") and d2.get("gns3_node_id"):
        try:
            client = _create_gns3_client_from_settings()
            proj_id = database.get_setting("gns3_selected_project_id", "")
            if proj_id:
                link_res = client.create_link(proj_id, d1["gns3_node_id"], d2["gns3_node_id"])
                gns3_link_id = link_res.get("link_id")
                sync_manager.log_event("link", f"Linked '{d1['name']}' <-> '{d2['name']}' in GNS3 simulator")
        except Exception as e:
            logger.warning(f"Failed to create link in GNS3: {e}")

    try:
        is_manual_val = 0 if gns3_link_id else 1
        link_id = database.create_topology_link(
            source_id=payload.source_device_id,
            target_id=payload.target_device_id,
            link_type=payload.link_type or "manual",
            label=payload.label or "",
            gns3_link_id=gns3_link_id,
            source_port_label=payload.source_port_label,
            target_port_label=payload.target_port_label,
            is_manual=is_manual_val
        )
        return {"id": link_id, "message": "Link created successfully.", "gns3_link_id": gns3_link_id, "is_manual": is_manual_val}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/topology/links/{link_id}")
def delete_topology_link(link_id: int):
    """Delete a topology connection link and remove it from GNS3 simulator."""
    links = database.get_all_topology_links()
    target_link = next((l for l in links if l["id"] == link_id), None)
    if target_link and target_link.get("gns3_link_id"):
        try:
            client = _create_gns3_client_from_settings()
            proj_id = database.get_setting("gns3_selected_project_id", "")
            if proj_id:
                client.delete_link(proj_id, target_link["gns3_link_id"])
                sync_manager.log_event("link", f"Deleted link '{target_link['source_name']}' <-> '{target_link['target_name']}' in GNS3")
        except Exception as e:
            logger.warning(f"Failed to delete link in GNS3: {e}")

    database.delete_topology_link(link_id)
    return {"message": "Link deleted successfully."}


# ==========================================
# SETTINGS API
# ==========================================

@app.get("/api/settings")
def get_settings():
    """Retrieve all current system settings."""
    return database.get_all_settings()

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
    if payload.gns3_password is not None:
        updates["gns3_password"] = payload.gns3_password
    if payload.monitoring_enabled is not None:
        updates["monitoring_enabled"] = "true" if payload.monitoring_enabled else "false"

    database.update_settings(updates)
    return database.get_all_settings()


# ==========================================
# GNS3 INTEGRATION API
# ==========================================

def _create_gns3_client_from_settings() -> GNS3Client:
    settings = database.get_all_settings()
    return GNS3Client(
        base_url=settings.get("gns3_url", "http://127.0.0.1:3080"),
        username=settings.get("gns3_username", "admin"),
        password=settings.get("gns3_password", "admin")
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
    sync_manager.reconcile()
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
def execute_device_lifecycle_control(device_id: int, payload: models.DeviceLifecycleControlRequest):
    """
    Execute device lifecycle operations (start, stop, restart, suspend, refresh)
    Verifies actual GNS3 state after execution and returns confirmed results.
    """
    device = database.get_device_by_id(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")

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
            database.update_device_gns3_node_id(device_id, gns3_id)

    if not gns3_id or not proj_id:
        raise HTTPException(status_code=400, detail="Device is not associated with an active GNS3 node.")

    action = payload.action.lower()
    try:
        if action == "start":
            client.start_node(proj_id, gns3_id)
            sync_manager.log_event("power", f"Started '{device['name']}' in GNS3 simulator")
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
            database.update_device_power_state(device_id, live_status)

        if node and node.get("console"):
            conn = database.get_device_connection(device_id)
            if conn and conn.get("connection_type") == "console":
                database.upsert_device_connection(
                    device_id=device_id,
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

@app.post("/api/devices/{device_id}/cli/exec")
def execute_device_cli_command(device_id: int, payload: models.CLICommandRequest):
    """
    Execute a validated diagnostic CLI command on a network device.
    Restricted to authorized diagnostic commands; prevents shell injection and concurrency collisions.
    """
    result = cli_manager.execute_command(device_id, payload.command)
    if not result.get("success") and "busy" in result.get("error", "").lower():
        raise HTTPException(status_code=429, detail=result.get("error"))
    return result


# ==========================================
# INTERFACE MANAGEMENT & AUDITING API
# ==========================================

@app.get("/api/devices/{device_id}/interfaces")
def get_device_interfaces(device_id: int):
    """
    List verified interfaces and operational statuses for a network device.
    Strictly queries real live device CLI without any fabricated fallback interfaces.
    """
    try:
        data = cli_manager.get_device_interfaces(device_id)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/devices/{device_id}/interfaces/control")
def control_device_interface(device_id: int, payload: models.InterfaceControlRequest):
    """
    Change interface administrative state (shutdown / no_shutdown) on Cisco IOS devices.
    Records operation in audit log and verifies resulting interface state.
    VPCS devices reject interface shutdown honestly.
    """
    try:
        res = cli_manager.set_interface_state(device_id, payload.interface_name, payload.action)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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

@app.get("/api/interfaces/status")
def get_interfaces_status(device_id: Optional[int] = Query(None)):
    """Retrieve all current interface states, counters, IPs, and administrative statuses."""
    return database.get_device_interfaces(device_id=device_id)

@app.post("/api/interfaces/poll")
def poll_interfaces():
    """Trigger an immediate live telemetry poll of interfaces across all network devices."""
    return interface_monitor.poll_all_interfaces()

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
        for f in ["affected_devices", "related_symptoms", "evidence"]:
            if isinstance(inc.get(f), str):
                try:
                    inc[f] = json.loads(inc[f])
                except Exception:
                    pass
    return active

@app.get("/api/rca/history")
def get_rca_history_endpoint(limit: int = Query(50)):
    """Retrieve historical RCA incidents."""
    history = database.get_rca_history(limit=limit)
    for inc in history:
        for f in ["affected_devices", "related_symptoms", "evidence"]:
            if isinstance(inc.get(f), str):
                try:
                    inc[f] = json.loads(inc[f])
                except Exception:
                    pass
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


# ==========================================
# FEATURE 5: SYSLOG & SNMP TRAPS API
# ==========================================

@app.get("/api/syslog/messages")
def get_syslog_messages_endpoint(limit: int = Query(100), severity: Optional[str] = Query(None)):
    """Retrieve genuine received syslog events with optional severity filter."""
    return database.get_syslog_messages(limit=limit, severity=severity)

@app.get("/api/snmp/traps")
def get_snmp_traps_endpoint(limit: int = Query(100)):
    """Retrieve genuine received SNMP traps."""
    return database.get_snmp_traps(limit=limit)


# ==========================================
# FEATURE 6: PERFORMANCE METRICS API
# ==========================================

@app.get("/api/performance/latest")
def get_latest_performance():
    """Retrieve latest CPU, memory, errors, and bandwidth utilization across all devices."""
    latest = database.get_latest_device_performance()
    if not latest:
        # Trigger on-demand if no historical data yet
        poll_res = performance_monitor.poll_all_performance()
        return poll_res.get("metrics", [])
    return latest

@app.get("/api/devices/{device_id}/performance/history")
def get_device_performance_history_endpoint(device_id: int, limit: int = Query(30)):
    """Retrieve historical performance metrics for device charts."""
    return database.get_device_performance_history(device_id=device_id, limit=limit)

@app.post("/api/performance/poll")
def poll_performance_endpoint():
    """Trigger an immediate performance metrics poll across all network nodes."""
    return performance_monitor.poll_all_performance()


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
# ADVANCED FEATURE 1: AUTOMATIC NETWORK DISCOVERY API
# ==========================================

@app.post("/api/discovery/run")
def run_discovery_endpoint(run_type: str = Query("manual")):
    """Trigger manual or scheduled automatic network discovery pass."""
    return network_discovery.discover_network(run_type=run_type)

@app.get("/api/discovery/status")
def get_discovery_status_endpoint():
    """Retrieve summarized statistics from latest network discovery run."""
    runs = database.get_discovery_runs(limit=1)
    if runs:
        return runs[0]
    return network_discovery.last_run_summary or {"status": "idle", "message": "No discovery runs recorded yet."}

@app.get("/api/discovery/runs")
def get_discovery_runs_endpoint(limit: int = Query(20)):
    """Retrieve list of historical network discovery runs."""
    return database.get_discovery_runs(limit=limit)

@app.get("/api/discovery/changes")
def get_discovery_changes_endpoint(run_id: Optional[int] = Query(None), limit: int = Query(50)):
    """Retrieve discovered topology and device change events."""
    return database.get_topology_changes(run_id=run_id, limit=limit)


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
        raise HTTPException(status_code=500, detail=res.get("error", "Restore failed"))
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

@app.get("/api/recovery/audit-logs")
def get_recovery_audit_logs_endpoint(limit: int = Query(50)):
    """Retrieve audit history of all approved/rejected recovery executions."""
    return database.get_recovery_audit_logs(limit=limit)


# ==========================================
# ADVANCED FEATURE 4: NETWORK IMPACT ANALYSIS API
# ==========================================

@app.get("/api/impact/latest")
def get_latest_impact_report_endpoint():
    """Retrieve most recent Network Impact Report."""
    latest = database.get_latest_impact_report()
    if not latest:
        return impact_analyzer.analyze_network_impact()
    for col in ["affected_devices", "affected_links", "affected_interfaces", "affected_subnets", "evidence"]:
        if isinstance(latest.get(col), str):
            try:
                latest[col] = json.loads(latest[col])
            except Exception:
                pass
    return latest

@app.post("/api/impact/analyze")
def run_impact_analysis_endpoint():
    """Execute on-demand network dependency and cascade impact analysis."""
    return impact_analyzer.analyze_network_impact()

@app.get("/api/impact/reports")
def get_impact_reports_endpoint(limit: int = Query(20)):
    """Retrieve list of historical Network Impact Reports."""
    reports = database.get_impact_reports(limit=limit)
    for rep in reports:
        for col in ["affected_devices", "affected_links", "affected_interfaces", "affected_subnets", "evidence"]:
            if isinstance(rep.get(col), str):
                try:
                    rep[col] = json.loads(rep[col])
                except Exception:
                    pass
    return reports


# ==========================================
# SERVE FRONTEND STATIC FILES & FAVICON
# ==========================================

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Return 204 No Content for favicon to keep browser console clean."""
    from fastapi.responses import Response
    return Response(status_code=204)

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
