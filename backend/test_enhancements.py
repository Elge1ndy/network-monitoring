import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_topology():
    print("Testing GET /api/topology...")
    res = client.get("/api/topology")
    assert res.status_code == 200, res.text
    top = res.json()
    print(f"Topology: {len(top.get('devices', []))} devices, {len(top.get('links', []))} links.")
    if top.get("links"):
        sample = top["links"][0]
        print("Sample link keys:", list(sample.keys()))
        print("Sample link port labels:", sample.get("source_port_label"), "<->", sample.get("target_port_label"), "is_manual:", sample.get("is_manual"))

def test_troubleshoot_ping():
    print("\nTesting POST /api/troubleshoot/ping...")
    res = client.post("/api/troubleshoot/ping", json={"target": "127.0.0.1", "count": 2})
    assert res.status_code == 200, res.text
    d = res.json()
    print("Ping success:", d.get("success"), "exec_time_ms:", d.get("execution_time_ms"), "packets_recv:", d.get("packets_received"))
    assert d.get("test") == "ping"

def test_troubleshoot_tcp():
    print("\nTesting POST /api/troubleshoot/tcp-port...")
    res = client.post("/api/troubleshoot/tcp-port", json={"host": "127.0.0.1", "port": 80})
    assert res.status_code == 200, res.text
    d = res.json()
    print("TCP port test:", d.get("status"), "details:", d.get("details"))
    assert d.get("test") == "tcp_port"

def test_troubleshoot_dns():
    print("\nTesting POST /api/troubleshoot/dns...")
    res = client.post("/api/troubleshoot/dns", json={"query": "localhost"})
    assert res.status_code == 200, res.text
    d = res.json()
    print("DNS test success:", d.get("success"), "addresses:", d.get("addresses"))
    assert d.get("test") == "dns"

def test_troubleshoot_device_check():
    print("\nTesting POST /api/troubleshoot/device-check...")
    devs = client.get("/api/devices").json()
    assert len(devs) > 0
    dev_id = devs[0]["id"]
    res = client.post("/api/troubleshoot/device-check", json={"device_id": dev_id})
    assert res.status_code == 200, res.text
    d = res.json()
    print("Device check overall health:", d.get("overall_health"), "device_name:", d.get("device_name"))
    assert "overall_health" in d

def test_backups():
    print("\nTesting GET /api/backups...")
    res = client.get("/api/backups")
    assert res.status_code == 200, res.text
    backups = res.json()
    print(f"Existing backups: {len(backups)}")

    devs = client.get("/api/devices").json()
    dev_id = devs[0]["id"]
    print(f"Testing POST /api/backups/create for device {dev_id} ({devs[0]['name']})...")
    res_b = client.post("/api/backups/create", json={"device_id": dev_id})
    print("Backup response status:", res_b.status_code, "body:", res_b.json())

if __name__ == "__main__":
    test_topology()
    test_troubleshoot_ping()
    test_troubleshoot_tcp()
    test_troubleshoot_dns()
    test_troubleshoot_device_check()
    test_backups()
    print("\n==========================================")
    print("ALL TEST SUITE CHECKS COMPLETED SUCCESSFULLY!")
    print("==========================================")
