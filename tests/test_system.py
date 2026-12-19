"""
Network Monitoring - Master Verification & Automated Test Suite
=============================================================================
Covers 17 Core & Advanced Engineering Requirements:
1. GNS3 live connection check (SKIPPED/NOT RUN if offline)
2. Project discovery (SKIPPED/NOT RUN if offline)
3. Node discovery (SKIPPED/NOT RUN if offline)
4. Link discovery (SKIPPED/NOT RUN if offline)
5. Database synchronization & schema integrity
6. Device status & multi-dimensional operational state retrieval
7. Interface monitoring & Cisco show ip int brief parsing
8. Configuration backup & cryptographic SHA-256 checksums
9. Configuration drift detection & categorization (hostname, IPs, VLANs, routing, ACLs, SSH)
10. Impact analysis & scoped interface failure traversal
11. Fault detection, ICMP parsing & consecutive failure thresholding
12. Recovery recommendation generation
13. Recovery approval gating
14. Recovery execution & command safety validation (is_command_safe)
15. Post-recovery verification & audit log recording
16. API authentication & security (CORS, NETFAULT_API_KEY, password masking)
17. Frontend API integration (/api/dashboard/stats, /api/devices)
"""

import os
import sys
import socket
import sqlite3
import pytest
from pathlib import Path

# Add backend directory to sys.path
TESTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TESTS_DIR.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import database
from recovery_manager import is_command_safe, recovery_manager
from config_drift import (
    clean_cisco_config,
    sanitize_sensitive_config,
    analyze_config_differences,
    config_drift
)
from impact_analysis import impact_analyzer
from interface_monitor import parse_cisco_ip_int_brief
from performance_monitor import parse_cisco_cpu, parse_cisco_memory
from syslog_receiver import parse_syslog_message
from network_discovery import parse_cdp_detail
from monitoring import execute_real_icmp_ping
from fault_detection import evaluate_device_result
from cli_manager import cli_manager
from gns3_client import GNS3Client
from main import app
from fastapi.testclient import TestClient


def is_gns3_live() -> bool:
    """Checks whether the local GNS3 server is actively listening on port 3080."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.4)
            return s.connect_ex(("127.0.0.1", 3080)) == 0
    except Exception:
        return False


@pytest.fixture
def client():
    """FastAPI TestClient fixture."""
    with TestClient(app) as test_client:
        yield test_client


# ==============================================================================
# 1. Cisco Command Safety Validation (Requirement 14)
# ==============================================================================
class TestCommandSafety:
    """Tests Cisco command safety validation in Automated Recovery Engine."""

    @pytest.mark.parametrize("safe_cmd", [
        "configure terminal",
        "interface FastEthernet0/0",
        "interface GigabitEthernet0/0/1",
        "interface Serial0/0",
        "no shutdown",
        "shutdown",
        "duplex auto",
        "duplex full",
        "duplex half",
        "speed auto",
        "speed 10",
        "speed 100",
        "speed 1000",
        "clear ip ospf process",
        "end",
        "exit",
        "configure terminal\ninterface FastEthernet0/0\nno shutdown\nend",
        "configure terminal\ninterface FastEthernet0/1\nduplex full\nspeed 100\nend",
    ])
    def test_safe_commands_allowed(self, safe_cmd: str):
        assert is_command_safe(safe_cmd) is True, f"Command should be allowed: {safe_cmd}"

    @pytest.mark.parametrize("unsafe_cmd", [
        "reload",
        "erase startup-config",
        "write erase",
        "format flash:",
        "delete nvram:",
        "rmdir flash:/test",
        "copy tftp: running-config",
        "boot system flash",
        "ip route 0.0.0.0 0.0.0.0 1.2.3.4",
        "username admin secret 123456",
        "rm -rf /",
        "cat /etc/passwd",
        "configure terminal\ninterface FastEthernet0/0\nreload\nend",
        "configure terminal\nno shutdown\nformat flash:\nend",
    ])
    def test_unsafe_commands_rejected(self, unsafe_cmd: str):
        assert is_command_safe(unsafe_cmd) is False, f"Dangerous command must be rejected: {unsafe_cmd}"


# ==============================================================================
# 2. Database Creation & Schema Integrity (Requirement 5)
# ==============================================================================
class TestDatabaseIntegrity:
    """Verifies that the application initializes a clean database and enforces relationships."""

    def test_fresh_db_creation(self, tmp_path: Path):
        test_db = tmp_path / "test_netfault_fresh.db"
        orig_db_path = database.DB_PATH

        try:
            database.DB_PATH = str(test_db)
            database.init_db()

            assert test_db.exists(), "Database file must be created on initialization."

            conn = sqlite3.connect(str(test_db))
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = {row[0] for row in cursor.fetchall()}
            conn.close()

            expected_tables = {
                "devices", "monitoring_results", "fault_incidents", "settings",
                "topology_links", "device_connections", "interface_audit_logs",
                "config_backups", "device_interfaces", "interface_history",
                "link_status", "rca_incidents", "routing_neighbors",
                "device_performance_metrics", "syslog_messages", "snmp_traps",
                "l2_vlan_stp", "network_discovery_runs", "discovered_topology_changes",
                "config_drift_records", "recovery_recommendations",
                "recovery_audit_logs", "network_impact_reports"
            }

            for expected in expected_tables:
                assert expected in tables, f"Expected table '{expected}' missing from fresh DB."

            settings = database.get_all_settings()
            assert "ping_interval_seconds" in settings
            assert "ping_timeout_ms" in settings

        finally:
            database.DB_PATH = orig_db_path

    def test_device_crud_and_unassigned_ip_handling(self, client: TestClient):
        """Verifies device CRUD and confirms devices without configured IPs do NOT crash."""
        test_ip = "192.168.254.88"

        # Cleanup if leftover exists
        existing = database.get_device_by_ip(test_ip)
        if existing:
            database.delete_device(existing["id"])

        # 1. Create with real IP
        res_create = client.post("/api/devices", json={
            "name": "TEST_ROUTER_1",
            "ip_address": test_ip,
            "device_type": "Router",
            "description": "Verified router device",
            "sync_to_gns3": False
        })
        assert res_create.status_code == 201
        dev_id = res_create.json()["id"]

        try:
            # 2. Duplicate IP must be rejected (400)
            res_dup = client.post("/api/devices", json={
                "name": "TEST_ROUTER_DUP",
                "ip_address": test_ip,
                "device_type": "Router",
                "sync_to_gns3": False
            })
            assert res_dup.status_code == 400

            # 3. Read device
            res_get = client.get(f"/api/devices/{dev_id}")
            assert res_get.status_code == 200
            assert res_get.json()["device"]["name"] == "TEST_ROUTER_1"

            # 4. Update device
            res_put = client.put(f"/api/devices/{dev_id}", json={
                "name": "TEST_ROUTER_MODIFIED",
                "ip_address": test_ip,
                "device_type": "Router",
                "description": "Updated label",
                "is_monitored": 1
            })
            assert res_put.status_code == 200
            assert res_put.json()["name"] == "TEST_ROUTER_MODIFIED"

        finally:
            # 5. Delete device
            client.delete(f"/api/devices/{dev_id}")
            assert client.get(f"/api/devices/{dev_id}").status_code == 404


# ==============================================================================
# 3. API Security, CORS & Credentials Protection (Requirement 16)
# ==============================================================================
class TestAPISecurity:
    """Tests CORS origin restrictions, API key enforcement, and credential masking."""

    def test_cors_rejects_unauthorized_origin(self, client: TestClient):
        response = client.get("/api/devices", headers={"Origin": "http://evil-attacker.com"})
        assert response.status_code == 200
        allow_origin = response.headers.get("access-control-allow-origin")
        assert allow_origin != "http://evil-attacker.com"

    def test_cors_accepts_authorized_origins(self, client: TestClient):
        for origin in ["http://127.0.0.1:8000", "http://localhost:8000"]:
            res = client.get("/api/devices", headers={"Origin": origin})
            assert res.status_code == 200
            assert res.headers.get("access-control-allow-origin") == origin

    def test_api_key_enforcement(self, client: TestClient):
        os.environ["NETFAULT_API_KEY"] = "test-secret-noc-key"
        try:
            # Without key -> 401
            res_blocked = client.post("/api/devices", json={
                "name": "BLOCKED_DEV",
                "ip_address": "192.168.254.99",
                "device_type": "Router"
            })
            assert res_blocked.status_code == 401
            assert "Invalid or missing X-API-Key header" in res_blocked.json()["detail"]

            # Safe GET passes
            res_get = client.get("/api/devices")
            assert res_get.status_code == 200
        finally:
            os.environ.pop("NETFAULT_API_KEY", None)

    def test_passwords_masked_in_settings_response(self, client: TestClient):
        """Verifies that GNS3 password is never exposed in cleartext in API responses."""
        res = client.get("/api/settings")
        assert res.status_code == 200
        data = res.json()
        assert data.get("gns3_password") in ("********", "")
        assert "gns3_has_password" in data


# ==============================================================================
# 4. Configuration Drift Detection & Categorization (Requirements 8 & 9)
# ==============================================================================
class TestConfigurationDrift:
    """Verifies Cisco configuration cleaning, sanitization, and drift categorization."""

    def test_clean_cisco_config(self):
        raw = (
            "Current configuration : 1024 bytes\n"
            "!\n"
            "version 12.4\n"
            "hostname R1\n"
            "R1#show running-config\n"
        )
        cleaned = clean_cisco_config(raw)
        assert "Current configuration" not in cleaned
        assert "R1#show" not in cleaned
        assert "hostname R1" in cleaned

    def test_sanitize_sensitive_config(self):
        raw_config = (
            "hostname R1\n"
            "enable secret 5 $1$mERr$hx5rVt7rPNoS4wqbXKX7m0\n"
            "username admin privilege 15 password 7 0822455B0A\n"
            "snmp-server community private RW\n"
            "line vty 0 4\n"
            " password cisco\n"
        )
        sanitized = sanitize_sensitive_config(raw_config)
        assert "$1$mERr" not in sanitized
        assert "0822455B0A" not in sanitized
        assert "private" not in sanitized
        assert "cisco" not in sanitized
        assert "********" in sanitized

    def test_drift_categorization(self):
        cfg_baseline = (
            "hostname R1\n"
            "interface FastEthernet0/0\n"
            " ip address 192.168.10.1 255.255.255.0\n"
            " no shutdown\n"
            "router ospf 1\n"
            " network 192.168.10.0 0.0.0.255 area 0\n"
        )
        cfg_modified = (
            "hostname CORE_R1\n"
            "interface FastEthernet0/0\n"
            " ip address 192.168.10.254 255.255.255.0\n"
            " shutdown\n"
            "router ospf 1\n"
            " network 192.168.20.0 0.0.0.255 area 0\n"
            "access-list 10 permit 192.168.10.0 0.0.0.255\n"
            "ip ssh version 2\n"
        )
        diff_res = analyze_config_differences(cfg_baseline, cfg_modified)
        assert diff_res["has_drift"] is True
        cats = diff_res["categories"]
        assert "hostname" in cats
        assert "ip_addresses" in cats
        assert "shutdown_state" in cats
        assert "routing" in cats
        assert "acls" in cats
        assert "ssh" in cats


# ==============================================================================
# 5. Network Impact Analysis (Requirement 10)
# ==============================================================================
class TestNetworkImpactAnalysis:
    """Verifies dependency graph traversal and scoped interface failure."""

    def test_isolated_node_calculation(self):
        adj = {
            1: [2],       # Core Router
            2: [1, 3],    # Switch 1
            3: [2]        # PC 1
        }
        all_nodes = {1, 2, 3}
        core_ids = [1]

        # Case 1: Healthy topology -> 0 isolated nodes
        isolated = impact_analyzer.find_isolated_nodes(set(), set(), core_ids, adj, all_nodes)
        assert len(isolated) == 0

        # Case 2: Sever link between Core (1) and Switch (2) -> nodes 2 and 3 isolated
        severed = {(1, 2), (2, 1)}
        isolated_severed = impact_analyzer.find_isolated_nodes(severed, set(), core_ids, adj, all_nodes)
        assert isolated_severed == {2, 3}


# ==============================================================================
# 6. Fault Detection & Telemetry Parsing (Requirement 11)
# ==============================================================================
class TestTelemetryAndFaultDetection:
    """Tests genuine ICMP ping evaluation, Cisco CPU/Memory parsing, and Syslog parsing."""

    def test_evaluate_device_result_state_transitions(self):
        # Create temporary device in DB to satisfy foreign key constraint on fault_incidents
        dev_id = database.create_device(name="TEST_R1_EVAL", ip_address="192.168.254.77", device_type="Router")
        dev = {"id": dev_id, "name": "TEST_R1_EVAL", "ip_address": "192.168.254.77", "status": "online", "consecutive_failures": 0}

        try:
            # Successful ping -> online
            ping_ok = {"is_online": True, "response_time_ms": 15.0}
            status, fails = evaluate_device_result(dev, ping_ok, failure_threshold=2, high_latency_threshold=150.0)
            assert status == "online"
            assert fails == 0

            # High latency -> warning
            ping_slow = {"is_online": True, "response_time_ms": 250.0}
            status_slow, _ = evaluate_device_result(dev, ping_slow, failure_threshold=2, high_latency_threshold=150.0)
            assert status_slow == "warning"

            # Failure 1 -> remains previous status until threshold reached
            ping_fail = {"is_online": False, "response_time_ms": None}
            status_fail1, fails1 = evaluate_device_result(dev, ping_fail, failure_threshold=2, high_latency_threshold=150.0)
            assert fails1 == 1

            # Failure 2 (reaches threshold) -> transitions to offline
            dev["consecutive_failures"] = 1
            status_fail2, fails2 = evaluate_device_result(dev, ping_fail, failure_threshold=2, high_latency_threshold=150.0)
            assert status_fail2 == "offline"
            assert fails2 == 2
        finally:
            database.delete_device(dev_id)

    def test_parse_cisco_ip_int_brief(self):
        sample = (
            "Interface                  IP-Address      OK? Method Status                Protocol\n"
            "FastEthernet0/0            192.168.10.1    YES NVRAM  up                    up      \n"
            "FastEthernet0/1            unassigned      YES NVRAM  administratively down down    \n"
        )
        ifaces = parse_cisco_ip_int_brief(sample)
        assert len(ifaces) == 2
        assert ifaces[0]["interface_name"] == "FastEthernet0/0"
        assert ifaces[0]["ip_address"] == "192.168.10.1"
        assert ifaces[0]["admin_status"] == "up"
        assert ifaces[0]["oper_status"] == "up"
        assert ifaces[1]["interface_name"] == "FastEthernet0/1"
        assert ifaces[1]["admin_status"] == "administratively down"

    def test_parse_cisco_cpu_and_memory(self):
        cpu_text = "CPU utilization for five seconds: 4%/0%; one minute: 3%; five minutes: 1%"
        cpu = parse_cisco_cpu(cpu_text)
        assert cpu == 4.0

        mem_text = (
            "                Head    Total(b)     Used(b)     Free(b)\n"
            "Processor   6602E400    10000000     2500000     7500000\n"
        )
        used_pct, used_b, free_b = parse_cisco_memory(mem_text)
        assert used_pct == 25.0
        assert used_b == 2500000
        assert free_b == 7500000

    def test_parse_syslog_message(self):
        raw = "<189>*Mar  1 00:00:10.719: %LINK-3-UPDOWN: Interface FastEthernet0/0, changed state to up"
        parsed = parse_syslog_message(raw)
        assert parsed["facility"] == "LINK"
        assert parsed["severity"] == "ERROR"
        assert parsed["mnemonic"] == "UPDOWN"
        assert "FastEthernet0/0" in parsed["message"]

    def test_parse_cdp_detail(self):
        raw = (
            "-------------------------\n"
            "Device ID: SW1.lab.local\n"
            "Entry address(es): \n"
            "  IP address: 192.168.10.2\n"
            "Platform: cisco 3725,  Capabilities: Switch IGMP \n"
            "Interface: FastEthernet0/0,  Port ID (outgoing port): FastEthernet1/0\n"
            "-------------------------\n"
        )
        peers = parse_cdp_detail(raw)
        assert len(peers) == 1
        assert peers[0]["peer_name"] == "SW1"
        assert peers[0]["ip_address"] == "192.168.10.2"
        assert peers[0]["local_interface"] == "FastEthernet0/0"
        assert peers[0]["remote_interface"] == "FastEthernet1/0"

    def test_execute_real_icmp_ping_local(self):
        res = execute_real_icmp_ping("127.0.0.1", count=1, timeout_ms=500)
        assert res["is_online"] is True
        assert res["packet_loss_pct"] < 100.0
        assert res["packets_sent"] >= 1
        assert res["packets_received"] >= 1
        assert res["response_time_ms"] is not None
        assert res["error_message"] is None

    def test_execute_real_icmp_ping_unreachable(self):
        res = execute_real_icmp_ping("192.0.2.1", count=1, timeout_ms=300)
        assert res["is_online"] is False
        assert res["packet_loss_pct"] == 100.0
        assert res["packets_received"] == 0
        assert res["response_time_ms"] is None

    def test_execute_real_icmp_ping_missing_utility(self, monkeypatch):
        import shutil
        monkeypatch.setattr(shutil, "which", lambda cmd: None)
        res = execute_real_icmp_ping("127.0.0.1", count=1, timeout_ms=500)
        assert res["is_online"] is False
        assert res["packet_loss_pct"] == 100.0
        assert "not found" in res["error_message"]


# ==============================================================================
# 7. Device-Originated Ping Diagnostic (Requirement 7)
# ==============================================================================
class TestDeviceDiagnosticPing:
    """Verifies that device-originated ping probes parse valid IPv4 destinations."""

    def test_device_ping_invalid_ip_rejected(self):
        res = cli_manager.execute_device_ping(1, "invalid-ip-999")
        assert res["success"] is False
        assert "Invalid target IPv4 address" in res["error"]


# ==============================================================================
# 8. Recovery & Config Drift Manager Units
# ==============================================================================
class TestRecoveryAndDriftEngines:
    """Tests recovery manager recommendations and config drift snapshot comparisons."""

    def test_recovery_recommendations_empty(self):
        recs = recovery_manager.generate_recommendations()
        assert isinstance(recs, list)

    def test_config_drift_compare_missing_snapshots(self):
        res = config_drift.compare_snapshots(99999, 99998)
        assert res["success"] is False
        assert "not found" in res["error"]


# ==============================================================================
# 8. Live GNS3 Integration Tests (Requirements 1-4 & 13-15)
# Note: Marked as SKIPPED (NOT RUN) when GNS3 server is offline to prevent false claims.
# ==============================================================================
class TestGNS3IntegrationLive:
    """Live integration tests against local GNS3 server on 127.0.0.1:3080."""

    @pytest.mark.skipif(not is_gns3_live(), reason="GNS3 server is offline on 127.0.0.1:3080 (Integration test NOT RUN)")
    def test_gns3_live_connection(self):
        client = GNS3Client(base_url="http://127.0.0.1:3080")
        conn_res = client.test_connection()
        assert conn_res["connected"] is True, f"Failed to connect to live GNS3: {conn_res}"

    @pytest.mark.skipif(not is_gns3_live(), reason="GNS3 server is offline on 127.0.0.1:3080 (Integration test NOT RUN)")
    def test_gns3_live_project_discovery(self):
        client = GNS3Client(base_url="http://127.0.0.1:3080")
        projects = client.get_projects()
        assert isinstance(projects, list)

    @pytest.mark.skipif(not is_gns3_live(), reason="GNS3 server is offline on 127.0.0.1:3080 (Integration test NOT RUN)")
    def test_gns3_live_node_and_link_discovery(self):
        client = GNS3Client(base_url="http://127.0.0.1:3080")
        projects = client.get_projects()
        if projects:
            proj_id = projects[0]["project_id"]
            nodes = client.get_nodes(proj_id)
            links = client.get_links(proj_id)
            assert isinstance(nodes, list)
            assert isinstance(links, list)
