import os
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

from gns3_sync import sync_manager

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

    yield
    
    # Shutdown: stop background services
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

    database.update_device(
        device_id=device_id,
        name=payload.name,
        ip_address=payload.ip_address,
        device_type=payload.device_type,
        description=payload.description or "",
        is_monitored=payload.is_monitored if payload.is_monitored is not None else 1
    )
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
        link_id = database.create_topology_link(
            source_id=payload.source_device_id,
            target_id=payload.target_device_id,
            link_type=payload.link_type or "manual",
            label=payload.label or "",
            gns3_link_id=gns3_link_id
        )
        return {"id": link_id, "message": "Link created successfully.", "gns3_link_id": gns3_link_id}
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
                    database.create_topology_link(
                        source_id=dev1_id,
                        target_id=dev2_id,
                        link_type="gns3",
                        label="GNS3 Link"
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
                            database.create_topology_link(
                                source_id=d1,
                                target_id=d2,
                                link_type="gns3",
                                label="GNS3 Link"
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
# SERVE FRONTEND STATIC FILES
# ==========================================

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
