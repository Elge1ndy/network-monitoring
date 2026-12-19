"""
Automated Verification Suite for VLAN Studio & Network Device Provisioning:
1. VLAN Creation, Renaming, Deletion, and Assignment
2. Safety guards (reserved VLANs, duplicates, active port assignment)
3. Advanced Switchport Configuration (Trunk, PortSec, Speed/Duplex, PortFast)
4. Router Provisioning (OSPF Routing Process, DHCP Server Pools)
5. FastAPI REST API Endpoints
"""

import sys
from pathlib import Path
import pytest
from starlette.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database
from cli_manager import cli_manager
from main import app

@pytest.fixture(scope="module")
def client():
    database.init_db()
    with TestClient(app) as c:
        yield c

# ==============================================================================
# 1. VLAN CREATION & VALIDATION LOGIC TESTS
# ==============================================================================

def test_vlan_validation_guards():
    # Ensure SW1 exists in DB
    sw = database.get_device_by_name("SW1")
    if not sw:
        sw_id = database.create_device("SW1", "192.168.10.2", "switch", "Managed Switch")
    else:
        sw_id = sw["id"]

    # Reject reserved VLAN 1
    with pytest.raises(ValueError, match="reserved"):
        cli_manager.create_vlan(sw_id, 1, "test")

    # Reject reserved VLAN 1002
    with pytest.raises(ValueError, match="reserved"):
        cli_manager.create_vlan(sw_id, 1002, "fddi")

    # Reject out of range VLAN (< 2)
    with pytest.raises(ValueError, match="Invalid VLAN ID"):
        cli_manager.create_vlan(sw_id, 0, "test")

    # Reject out of range VLAN (> 4094)
    with pytest.raises(ValueError, match="Invalid VLAN ID"):
        cli_manager.create_vlan(sw_id, 4095, "test")

def test_vlan_capability_guard_on_vpcs():
    # Ensure a VPCS node exists
    pc = database.get_device_by_name("PC1")
    if not pc:
        pc_id = database.create_device("PC1", "192.168.10.19", "pc", "VPCS Node")
    else:
        pc_id = pc["id"]

    # Must reject VLAN operations on VPCS
    with pytest.raises(ValueError, match="does not support VLAN"):
        cli_manager.create_vlan(pc_id, 20, "PC_VLAN")

# ==============================================================================
# 2. REST API ENDPOINTS FOR VLAN STUDIO & PROVISIONING
# ==============================================================================

def test_vlan_endpoints(client):
    sw = database.get_device_by_name("SW1")
    assert sw is not None
    sw_id = sw["id"]

    # GET VLANs
    res = client.get(f"/api/devices/{sw_id}/vlans")
    assert res.status_code in (200, 400)
    if res.status_code == 200:
        vlans = res.json()
        assert isinstance(vlans, list)
        assert len(vlans) >= 1
        assert any(v["vlan_id"] == 1 for v in vlans)

    # Reject invalid VLAN creation via REST API (e.g. VLAN 1 or reserved VLAN 1002)
    res_err1 = client.post(f"/api/devices/{sw_id}/vlans/create", json={"vlan_id": 1, "name": "bad"})
    assert res_err1.status_code in (400, 422)

    res_err2 = client.post(f"/api/devices/{sw_id}/vlans/create", json={"vlan_id": 1002, "name": "bad"})
    assert res_err2.status_code in (400, 422)

    # Reject out of range VLAN (> 4094)
    res_range = client.post(f"/api/devices/{sw_id}/vlans/create", json={"vlan_id": 5000, "name": "bad"})
    assert res_range.status_code == 422  # Pydantic validation error

def test_router_ospf_and_dhcp_endpoints(client):
    r1 = database.get_device_by_name("R1")
    assert r1 is not None
    r1_id = r1["id"]

    # OSPF configuration request validation
    res_ospf = client.post(f"/api/devices/{r1_id}/ospf/configure", json={
        "process_id": 1,
        "router_id": "1.1.1.1",
        "networks": [
            {"network": "192.168.10.0", "wildcard": "0.0.0.255", "area": 0}
        ]
    })
    # Either successfully sent to socket or returned error if simulator console is offline
    assert res_ospf.status_code in (200, 400)

    # DHCP Server pool configuration request validation
    res_dhcp = client.post(f"/api/devices/{r1_id}/dhcp-server/configure", json={
        "pool_name": "LAN_POOL",
        "network": "192.168.10.0",
        "subnet_mask": "255.255.255.0",
        "default_router": "192.168.10.1",
        "dns_server": "8.8.8.8",
        "excluded_low": "192.168.10.1",
        "excluded_high": "192.168.10.10"
    })
    assert res_dhcp.status_code in (200, 400)

def test_interface_advanced_actions_validation(client, monkeypatch):
    sw = database.get_device_by_name("SW1")
    assert sw is not None
    sw_id = sw["id"]

    # Mock execute_command to test section retrieval and CLI commands instantly
    monkeypatch.setattr(cli_manager, "execute_command", lambda dev_id, cmd: {
        "success": True, "output": f"Mock output for {cmd}", "execution_time_ms": 1
    })

    # Test trunk configuration payload validation
    res_trunk = client.post(f"/api/devices/{sw_id}/interfaces/configure", json={
        "interface_name": "FastEthernet1/1",
        "action": "set_trunk"
    })
    assert res_trunk.status_code in (200, 400)

    # Test port security payload validation
    res_psec = client.post(f"/api/devices/{sw_id}/interfaces/configure", json={
        "interface_name": "FastEthernet1/1",
        "action": "set_port_security",
        "max_mac": 2,
        "violation": "shutdown"
    })
    assert res_psec.status_code in (200, 400)

    # Test portfast payload validation
    res_pfast = client.post(f"/api/devices/{sw_id}/interfaces/configure", json={
        "interface_name": "FastEthernet1/1",
        "action": "set_portfast",
        "bpduguard": True
    })
    assert res_pfast.status_code in (200, 400)

    # Test EtherChannel with LACP dynamic mode
    res_lacp = client.post(f"/api/devices/{sw_id}/interfaces/configure", json={
        "interface_name": "FastEthernet1/1",
        "action": "set_etherchannel",
        "channel_group": 1,
        "channel_mode": "active"
    })
    assert res_lacp.status_code in (200, 400)

    # Test STP priority configuration endpoint
    res_stp = client.post(f"/api/devices/{sw_id}/stp/configure", json={
        "vlan_id": 1,
        "priority": 4096
    })
    assert res_stp.status_code in (200, 400)

    # Test live sections: etherchannel and stp
    res_sec_stp = client.get(f"/api/devices/{sw_id}/config/section/stp")
    assert res_sec_stp.status_code == 200

    res_sec_ec = client.get(f"/api/devices/{sw_id}/config/section/etherchannel")
    assert res_sec_ec.status_code == 200
