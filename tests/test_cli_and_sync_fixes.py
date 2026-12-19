"""
Regression tests for GNS3 Sync duplicate link event suppression,
CLI priority locking, and Cisco console socket prompt parsing.
"""

import sys
import time
import threading
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database
import cli_manager as cli_mod
from cli_manager import cli_manager
from gns3_sync import GNS3SyncManager


def test_gns3_sync_does_not_repeat_unchanged_link_events(monkeypatch):
    """Ensure repeated reconcile() calls do not log duplicate 'Synced link' events when topology is unchanged."""
    sync_mgr = GNS3SyncManager()

    # Fake GNS3 client returning deterministic static nodes & links
    fake_nodes = [
        {"node_id": "uuid-r1", "name": "R1", "status": "started", "node_type": "dynamips", "console": 5000, "properties": {}},
        {"node_id": "uuid-sw2", "name": "SW2", "status": "started", "node_type": "dynamips", "console": 5003, "properties": {}},
    ]
    fake_links = [
        {"link_id": "link-1", "source_node_id": "uuid-r1", "target_node_id": "uuid-sw2", "source_label": "f0/1", "target_label": "f0/0"}
    ]

    class FakeClient:
        def get_nodes(self, proj_id):
            return fake_nodes

        def get_links(self, proj_id):
            return fake_links

    fake_db_devices = [
        {"id": 1, "name": "R1", "ip_address": "192.168.10.1", "device_type": "Router", "gns3_node_id": "uuid-r1", "power_state": "started", "identity_status": "verified", "gns3_project_id": "proj-1", "capabilities": '{"cli_access": true}', "is_monitored": 1},
        {"id": 3, "name": "SW2", "ip_address": "192.168.20.2", "device_type": "Switch", "gns3_node_id": "uuid-sw2", "power_state": "started", "identity_status": "verified", "gns3_project_id": "proj-1", "capabilities": '{"cli_access": true}', "is_monitored": 1},
    ]
    stored_links = []

    monkeypatch.setattr(sync_mgr, "_get_client", lambda: FakeClient())
    monkeypatch.setattr(database, "get_setting", lambda k, d="": "proj-1" if k == "gns3_selected_project_id" else d)
    monkeypatch.setattr(database, "get_all_devices", lambda: fake_db_devices)
    monkeypatch.setattr(database, "get_device_connection", lambda dev_id: {"port": 5000 if dev_id == 1 else 5003})
    monkeypatch.setattr(database, "update_device_identity", lambda *a, **kw: None)
    monkeypatch.setattr(sync_mgr, "_read_cisco_startup_ip", lambda nid: None)

    def fake_get_links():
        return list(stored_links)

    def fake_create_link(source_id, target_id, link_type="manual", label="", gns3_link_id=None, source_port_label="", target_port_label="", is_manual=1):
        s_id, t_id = (source_id, target_id) if source_id < target_id else (target_id, source_id)
        s_lbl, t_lbl = (source_port_label, target_port_label) if source_id < target_id else (target_port_label, source_port_label)
        stored_links[:] = [{
            "id": 1,
            "source_device_id": s_id,
            "target_device_id": t_id,
            "link_type": link_type,
            "label": label,
            "gns3_link_id": gns3_link_id,
            "source_port_label": s_lbl,
            "target_port_label": t_lbl,
            "is_manual": is_manual,
        }]
        return 1

    monkeypatch.setattr(database, "get_all_topology_links", fake_get_links)
    monkeypatch.setattr(database, "create_topology_link", fake_create_link)

    # First reconcile creates the link and logs 1 event
    sync_mgr.reconcile()
    ver_after_first = sync_mgr.sync_version
    events_after_first = len(sync_mgr.recent_events)
    assert events_after_first == 1
    assert "Synced link" in sync_mgr.recent_events[0]["message"]

    # Second and third reconciles with identical topology must NOT log duplicate link events or bump sync_version
    sync_mgr.reconcile()
    sync_mgr.reconcile()
    assert sync_mgr.sync_version == ver_after_first
    assert len(sync_mgr.recent_events) == events_after_first


def test_background_cli_defers_when_interactive_waiter_active(monkeypatch):
    """Background pollers must yield immediately when a user interactive CLI call is waiting or active."""
    dev_id = 9991
    monkeypatch.setattr(database, "get_device_by_id", lambda did: {
        "id": dev_id, "name": "SW_TEST", "device_type": "Switch", "identity_status": "verified", "power_state": "started", "capabilities": '{"cli_access": true}'
    })
    monkeypatch.setattr(database, "get_device_connection", lambda did: {
        "connection_type": "console", "platform": "cisco_ios", "host": "127.0.0.1", "port": 5999, "timeout_seconds": 4
    })

    cli_mod._inc_interactive_waiter(dev_id)
    try:
        t0 = time.time()
        res = cli_manager.execute_command(dev_id, "show ip interface brief", priority="background")
        elapsed = time.time() - t0
        assert res["success"] is False
        assert "Deferred background poll" in res["error"]
        assert elapsed < 0.5
    finally:
        cli_mod._dec_interactive_waiter(dev_id)
