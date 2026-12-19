"""
Automated Verification Suite for Advanced NOC Capabilities:
1. Unified Autonomous Monitoring Scheduler
2. Pure-Python SNMP v2c Polling Engine & Trap BER Decoder
3. Multi-Source Root Cause Analysis (RCA) with Dynamic Confidence & Subnets
4. FastAPI REST Endpoints Integration
"""

import sys
from pathlib import Path
import pytest
from starlette.testclient import TestClient

# Ensure backend is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database
from monitoring_scheduler import UnifiedMonitoringScheduler, ScheduledTask
from snmp_engine import (
    encode_int, encode_str, encode_oid, encode_tlv,
    decode_tlv, decode_oid, decode_asn1_value,
    SNMPEngine, SNMPv2cClient,
    OID_SYS_DESCR, OID_SYS_UPTIME, OID_TRAP_LINK_DOWN, OID_TRAP_LINK_UP, OID_IF_INDEX
)

def encode_seq(val_bytes: bytes) -> bytes:
    return encode_tlv(0x30, val_bytes)
from rca_engine import RCAEngine
from main import app

@pytest.fixture(scope="module")
def client():
    database.init_db()
    with TestClient(app) as c:
        yield c

# ==============================================================================
# 1. UNIFIED MONITORING SCHEDULER TESTS
# ==============================================================================

def test_scheduler_initialization_and_tasks():
    scheduler = UnifiedMonitoringScheduler()
    status = scheduler.get_status()
    
    assert status["total_tasks"] == 9
    assert status["enabled_tasks"] == 9
    assert "tasks" in status
    
    task_names = [t["name"] for t in status["tasks"]]
    assert "device_ping" in task_names
    assert "interface_status" in task_names
    assert "link_monitoring" in task_names
    assert "cpu_memory" in task_names
    assert "bandwidth_errors" in task_names
    assert "routing_ospf" in task_names
    assert "vlan_stp" in task_names
    assert "root_cause_analysis" in task_names
    assert "snmp_polling" in task_names

def test_scheduler_task_execution_and_config():
    scheduler = UnifiedMonitoringScheduler()
    
    # Update config
    res = scheduler.update_task_config("device_ping", interval_seconds=45, enabled=False)
    assert res["success"] is True
    assert res["task"]["interval_seconds"] == 45
    assert res["task"]["enabled"] is False
    
    # Re-enable
    res2 = scheduler.update_task_config("device_ping", enabled=True)
    assert res2["task"]["enabled"] is True
    
    # Manual trigger
    trig_res = scheduler.trigger_task_now("device_ping")
    assert trig_res["success"] is True

# ==============================================================================
# 2. SNMP v2c ENGINE & BER ENCODER/DECODER TESTS
# ==============================================================================

def test_ber_encoder_decoder_primitives():
    # Integer
    val_int = 1337
    encoded_int = encode_int(val_int)
    tag, val_bytes, _ = decode_tlv(encoded_int)
    assert decode_asn1_value(tag, val_bytes) == val_int
    
    # Octet String
    val_str = "Cisco IOS Switch FastEthernet0/1"
    encoded_str = encode_str(val_str)
    tag, val_bytes, _ = decode_tlv(encoded_str)
    assert decode_asn1_value(tag, val_bytes) == val_str
    
    # OID
    oid = "1.3.6.1.2.1.1.1.0"
    encoded_oid = encode_oid(oid)
    tag, val_bytes, _ = decode_tlv(encoded_oid)
    assert decode_asn1_value(tag, val_bytes) == oid

def test_snmp_trap_ber_decoding():
    engine = SNMPEngine()
    
    # Construct a synthetic SNMPv2c LinkDown Trap packet:
    # VarBinds contains sysUpTime, snmpTrapOID.0 = linkDown, ifIndex.1 = 1
    varbind_1 = encode_seq(
        encode_oid("1.3.6.1.2.1.1.3.0") +
        encode_tlv(0x43, bytes([0x00, 0x01, 0x86, 0xA0]))  # TimeTicks
    )
    varbind_2 = encode_seq(
        encode_oid("1.3.6.1.6.3.1.1.4.1.0") +
        encode_oid(OID_TRAP_LINK_DOWN)
    )
    varbind_3 = encode_seq(
        encode_oid(f"{OID_IF_INDEX}.1") +
        encode_int(1)
    )
    
    varbind_list = encode_seq(varbind_1 + varbind_2 + varbind_3)
    
    # SNMPv2-Trap PDU (tag 0xA7)
    pdu_body = (
        encode_int(101) +   # Request-ID
        encode_int(0) +     # Error-Status
        encode_int(0) +     # Error-Index
        varbind_list
    )
    pdu = encode_tlv(0xA7, pdu_body)
    
    trap_packet = encode_seq(
        encode_int(1) +     # SNMPv2c
        encode_str("public") +
        pdu
    )
    
    # Decode datagram
    parsed = engine.decode_trap_datagram(trap_packet, "192.168.1.1")
    
    assert parsed["trap_type"] == "linkDown"
    assert parsed["community"] == "public"
    assert parsed["if_index"] == 1
    assert "Interface 1 (ifIndex=1)" in parsed["payload"]

# ==============================================================================
# 3. ENHANCED RCA ENGINE TESTS
# ==============================================================================

def test_rca_engine_multi_source_evidence_and_subnets():
    database.init_db()
    rca = RCAEngine()
    
    # Ensure R1 exists in DB
    dev = database.get_device_by_name("R1")
    if not dev:
        dev_id = database.create_device("R1", "192.168.1.1", "router", "Main Router")
    else:
        dev_id = dev["id"]
        
    # Analyze outages
    incidents = rca.analyze()
    assert isinstance(incidents, list)
    
    # Test subnet derivation helper directly
    subnets = rca._calculate_affected_subnets([dev_id])
    assert isinstance(subnets, list)
    if subnets:
        assert "/" in subnets[0]
        
    # Test actionable remediation generation
    rec = rca._build_recommended_action("Link Failure", "R1 <-> SW1", "192.168.1.1", ["SW1"])
    assert "show ip interface brief" in rec or "show ip route" in rec or "show interfaces" in rec or "console" in rec.lower()

# ==============================================================================
# 4. FASTAPI REST APIS INTEGRATION TESTS
# ==============================================================================

def test_scheduler_rest_endpoints(client):
    # GET status
    res = client.get("/api/scheduler/status")
    assert res.status_code == 200
    data = res.json()
    assert data["total_tasks"] == 9
    assert data["scheduler_running"] is True
    
    # POST trigger
    res_trig = client.post("/api/scheduler/tasks/root_cause_analysis/trigger")
    assert res_trig.status_code == 200
    assert res_trig.json()["success"] is True
    
    # POST config
    res_cfg = client.post("/api/scheduler/tasks/interface_status/config", json={"interval_seconds": 25})
    assert res_cfg.status_code == 200
    assert res_cfg.json()["task"]["interval_seconds"] == 25

def test_snmp_rest_endpoints(client):
    # GET status
    res = client.get("/api/snmp/status")
    assert res.status_code == 200
    data = res.json()
    assert "total_devices" in data
    assert "device_results" in data
    
    # POST poll
    res_poll = client.post("/api/snmp/poll")
    assert res_poll.status_code == 200
    assert "device_results" in res_poll.json()

def test_rca_rest_endpoint(client):
    res = client.get("/api/rca/incidents")
    assert res.status_code == 200
    incidents = res.json()
    assert isinstance(incidents, list)
    for inc in incidents:
        assert "confidence_score" in inc
        assert "confidence_percentage" in inc
        assert "affected_subnets" in inc
        assert "recommended_action" in inc
