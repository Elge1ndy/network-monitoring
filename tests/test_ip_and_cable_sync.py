"""Regression tests for verified GNS3 IP changes and physical cable failures."""

import json
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database
import gns3_sync as sync_module
import main
from gns3_sync import GNS3SyncManager


def test_vpcs_startup_change_preserves_gateway_and_other_commands(tmp_path):
    startup = tmp_path / "project-files" / "vpcs" / "node-1" / "startup.vpc"
    startup.parent.mkdir(parents=True)
    startup.write_text("set pcname PC1\n# keep comment\nip 192.168.1.10/24 192.168.1.1\nping 192.168.1.1\n", encoding="utf-8")

    GNS3SyncManager._replace_vpcs_startup_config(str(startup), "Lab PC", "192.168.2.20")

    content = startup.read_text(encoding="utf-8")
    assert "set pcname Lab_PC" in content
    assert "ip 192.168.2.20/24 192.168.1.1" in content
    assert "# keep comment" in content
    assert "ping 192.168.1.1" in content


def test_cisco_startup_ip_replacement_is_scoped_to_configured_interface(tmp_path):
    config = tmp_path / "startup-config.cfg"
    config.write_text(
        "hostname R1\ninterface FastEthernet0/0\n ip address 10.0.12.2 255.255.255.0\n no shutdown\nend\n",
        encoding="utf-8",
    )

    assert GNS3SyncManager._replace_cisco_startup_ip(str(config), "10.0.12.2", "10.0.12.99") is True
    updated = config.read_text(encoding="utf-8")
    assert "interface FastEthernet0/0\n ip address 10.0.12.99 255.255.255.0" in updated
    assert "10.0.12.2" not in updated
    assert GNS3SyncManager._replace_cisco_startup_ip(str(config), "10.0.12.2", "10.0.12.100") is False


def test_stopped_ios_ip_change_updates_project_config_and_reports_verified(tmp_path, monkeypatch):
    node_id = "ios-node"
    config_dir = tmp_path / "project-files" / "dynamips" / node_id / "configs"
    config_dir.mkdir(parents=True)
    config = config_dir / "i1_startup-config.cfg"
    config.write_text("interface FastEthernet0/0\n ip address 10.0.12.2 255.255.255.0\n", encoding="utf-8")
    device = {
        "id": 31, "name": "R1", "ip_address": "10.0.12.2", "device_type": "Router",
        "gns3_node_id": node_id, "gns3_project_id": "project-1", "power_state": "stopped",
        "identity_status": "verified",
    }

    class FakeClient:
        def get_projects(self):
            return [{"project_id": "project-1", "name": "lab", "path": str(tmp_path)}]

    manager = GNS3SyncManager()
    monkeypatch.setattr(database, "get_device_by_id", lambda _device_id: device)
    monkeypatch.setattr(database, "get_device_connection", lambda _device_id: {"platform": "cisco_ios"})
    monkeypatch.setattr(database, "get_setting", lambda _key, default="": "project-1" if _key == "gns3_selected_project_id" else default)
    monkeypatch.setattr(manager, "_get_client", lambda: FakeClient())

    result = manager.push_ip_to_gns3(31, "R1", "10.0.12.99", old_ip="10.0.12.2", old_name="R1")

    assert result["success"] is True
    assert result["verified"] is True
    assert result["startup_file_updated"] is True
    assert result["live_console_updated"] is False
    assert "10.0.12.99" in config.read_text(encoding="utf-8")


def test_update_api_does_not_change_database_when_gns3_rejects_ip(monkeypatch):
    device = {
        "id": 51, "name": "R1", "ip_address": "10.0.0.1", "device_type": "Router",
        "gns3_node_id": "r1", "identity_status": "verified",
    }
    updates = []
    monkeypatch.setattr(main.database, "get_device_by_id", lambda _device_id: dict(device))
    monkeypatch.setattr(main.database, "get_device_by_ip", lambda _ip: None)
    monkeypatch.setattr(main.database, "update_device", lambda **kwargs: updates.append(kwargs))
    monkeypatch.setattr(main.sync_manager, "push_ip_to_gns3", lambda *_args, **_kwargs: {
        "success": False, "message": "IOS interface not found",
    })
    payload = main.models.DeviceUpdate(
        name="R1", ip_address="10.0.0.99", device_type="Router", is_monitored=1,
    )

    with pytest.raises(main.HTTPException) as exc:
        main.update_device(51, payload, main.BackgroundTasks())

    assert exc.value.status_code == 502
    assert updates == []
    assert device["ip_address"] == "10.0.0.1"


def test_update_api_returns_gns3_verification_with_saved_ip(monkeypatch):
    device = {
        "id": 52, "name": "PC1", "ip_address": "192.168.1.10", "device_type": "PC",
        "gns3_node_id": "pc1", "identity_status": "verified",
    }
    saved = {}
    sync_result = {
        "success": True, "verified": True, "ip_changed": True,
        "ip_address": "192.168.1.20", "live_console_updated": True,
    }

    def update_record(**kwargs):
        saved.update(kwargs)
        device.update(kwargs)

    monkeypatch.setattr(main.database, "get_device_by_id", lambda _device_id: device)
    monkeypatch.setattr(main.database, "get_device_by_ip", lambda _ip: None)
    monkeypatch.setattr(main.database, "update_device", update_record)
    monkeypatch.setattr(main.sync_manager, "push_ip_to_gns3", lambda *_args, **_kwargs: sync_result)
    payload = main.models.DeviceUpdate(
        name="PC1", ip_address="192.168.1.20", device_type="PC", is_monitored=1,
    )

    result = main.update_device(52, payload, main.BackgroundTasks())

    assert saved["ip_address"] == "192.168.1.20"
    assert result["ip_address"] == "192.168.1.20"
    assert result["gns3_sync"] == sync_result


def test_gns3_router_creation_refuses_to_fake_ios_with_vpcs(monkeypatch):
    from gns3_client import GNS3Client

    client = GNS3Client()
    monkeypatch.setattr(client, "get_templates", lambda: [
        {"template_id": "vpcs-template", "name": "VPCS", "template_type": "vpcs"},
        {"template_id": "switch-template", "name": "Ethernet switch", "template_type": "ethernet_switch"},
    ])

    with pytest.raises(RuntimeError, match="No Cisco IOS router template is installed"):
        client.create_node("project-1", "R_NEW", "Router")


def test_manual_and_background_sync_cycles_do_not_overlap():
    manager = GNS3SyncManager()
    assert manager._reconcile_lock.acquire(blocking=False) is True
    try:
        result = manager.reconcile()
    finally:
        manager._reconcile_lock.release()

    assert result["status"] == "busy"


def test_reconcile_reports_removed_gns3_cable_and_resolves_when_restored(monkeypatch, tmp_path):
    node_ids = {"R1": "r1", "PC1": "pc1"}
    capabilities = json.dumps(["ping", "cli_access"])
    devices = [
        {"id": 1, "name": "R1", "ip_address": "10.0.0.1", "device_type": "Router", "gns3_node_id": "r1", "gns3_project_id": "project-1", "power_state": "started", "identity_status": "verified", "capabilities": capabilities, "is_monitored": 1},
        {"id": 2, "name": "PC1", "ip_address": "10.0.0.2", "device_type": "PC", "gns3_node_id": "pc1", "gns3_project_id": "project-1", "power_state": "started", "identity_status": "verified", "capabilities": capabilities, "is_monitored": 1},
    ]
    nodes = [
        {"node_id": node_ids[name], "name": name, "status": "started", "node_type": "dynamips", "console": None}
        for name in node_ids
    ]
    links = [{
        "link_id": "link-1", "source_node_id": "r1", "target_node_id": "pc1",
        "source_label": "Fa0/0", "target_label": "e0",
    }]
    stored_links = []
    stored_statuses = []
    active_incidents = []
    resolved_incidents = []
    deleted_links = []

    class FakeClient:
        def get_projects(self):
            return [{"project_id": "project-1", "name": "lab", "path": str(tmp_path)}]

        def get_nodes(self, _project_id):
            return nodes

        def get_links(self, _project_id):
            return links

    manager = GNS3SyncManager()
    monkeypatch.setattr(manager, "_get_client", lambda: FakeClient())
    monkeypatch.setattr(sync_module, "determine_device_profile", lambda n: {
        "device_type": "Router" if n["name"] == "R1" else "PC",
        "platform": "cisco_ios" if n["name"] == "R1" else "vpcs",
        "capabilities": ["ping", "cli_access"],
        "description": "test",
        "is_managed_cisco": n["name"] == "R1",
    })
    monkeypatch.setattr(database, "get_setting", lambda _key, default="": "project-1" if _key == "gns3_selected_project_id" else default)
    monkeypatch.setattr(database, "get_all_devices", lambda: devices)
    monkeypatch.setattr(database, "get_device_by_id", lambda device_id: next(d for d in devices if d["id"] == device_id))
    monkeypatch.setattr(database, "get_device_connection", lambda _device_id: None)
    monkeypatch.setattr(database, "get_all_topology_links", lambda: list(stored_links))
    monkeypatch.setattr(database, "get_all_link_statuses", lambda: list(stored_statuses))
    monkeypatch.setattr(database, "get_active_faults", lambda: list(active_incidents))
    monkeypatch.setattr(manager, "_read_cisco_startup_ip", lambda _node_id: None)
    monkeypatch.setattr(manager, "_read_vpcs_startup_ip", lambda _node_id: None)
    monkeypatch.setattr(database, "update_device_identity", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(database, "update_device_power_state", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(database, "delete_topology_link", lambda link_id: deleted_links.append(link_id))

    def create_link(source_id, target_id, link_type="gns3", label="", gns3_link_id=None, source_port_label="", target_port_label="", is_manual=0):
        if source_id <= target_id:
            src, dst, src_label, dst_label = source_id, target_id, source_port_label, target_port_label
        else:
            src, dst, src_label, dst_label = target_id, source_id, target_port_label, source_port_label
        stored_links[:] = [{
            "id": 41, "source_device_id": src, "target_device_id": dst,
            "source_name": "R1", "target_name": "PC1", "source_ip": "10.0.0.1",
            "link_type": link_type, "label": label, "gns3_link_id": gns3_link_id,
            "source_port_label": src_label, "target_port_label": dst_label, "is_manual": is_manual,
        }]
        return 41

    def upsert_status(**kwargs):
        pair = (kwargs["source_device_id"], kwargs["target_device_id"])
        row = {"topology_link_id": kwargs["topology_link_id"], **kwargs}
        for index, previous in enumerate(stored_statuses):
            if (previous["source_device_id"], previous["target_device_id"]) == pair:
                stored_statuses[index] = row
                return
        stored_statuses.append(row)

    def create_fault_incident(**kwargs):
        incident = {"id": len(active_incidents) + 1, "fault_type": kwargs["fault_type"], "description": kwargs["description"], **kwargs}
        active_incidents.append(incident)
        return incident["id"]

    def resolve_fault_incident(incident_id, recovery_note=""):
        incident = next(item for item in active_incidents if item["id"] == incident_id)
        active_incidents.remove(incident)
        resolved_incidents.append(incident)

    monkeypatch.setattr(database, "create_topology_link", create_link)
    monkeypatch.setattr(database, "upsert_link_status", upsert_status)
    monkeypatch.setattr(database, "create_fault_incident", create_fault_incident)
    monkeypatch.setattr(database, "resolve_fault_incident", resolve_fault_incident)

    manager.reconcile()
    assert len(stored_links) == 1
    assert stored_links[0]["gns3_link_id"] == "link-1"

    links.clear()  # The cable is deliberately removed in GNS3.
    manager.reconcile()
    manager.reconcile()  # Polling must not duplicate incidents or erase the failed edge.
    assert deleted_links == []
    assert stored_statuses[0]["status"] == "failed"
    assert "GNS3 cable was removed" in stored_statuses[0]["failure_reason"]
    assert len(active_incidents) == 1

    links.append({
        "link_id": "link-1", "source_node_id": "r1", "target_node_id": "pc1",
        "source_label": "Fa0/0", "target_label": "e0",
    })
    manager.reconcile()
    assert stored_statuses[0]["status"] == "active"
    assert active_incidents == []
    assert len(resolved_incidents) == 1
