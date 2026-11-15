"""
Diagnostics Engine for Network Fault Detection System
Provides secure, real general network diagnostics:
- Ping target IP/hostname
- Traceroute
- TCP Port connectivity test
- DNS forward/reverse resolution
- Comprehensive device health check
"""

import os
import re
import time
import socket
import subprocess
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from gns3_client import GNS3Client

def is_safe_target(target: str) -> bool:
    """Validate that target string contains only valid hostname/IP characters to avoid any injection."""
    cleaned = target.strip()
    return bool(re.match(r"^[a-zA-Z0-9.\-_]+$", cleaned)) and len(cleaned) <= 150

def run_ping_diagnostic(target: str, count: int = 3, timeout_ms: int = 1000) -> Dict[str, Any]:
    """Execute a real ICMP ping diagnostic to a target IP or hostname."""
    start_time = time.time()
    target_clean = target.strip()
    
    if not is_safe_target(target_clean):
        return {
            "target": target,
            "test": "ping",
            "success": False,
            "error": "Invalid target hostname or IP address format.",
            "execution_time_ms": 0,
            "timestamp": datetime.now().isoformat()
        }

    count = max(1, min(count, 10))
    timeout_ms = max(100, min(timeout_ms, 10000))

    cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), target_clean]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=(count * timeout_ms / 1000) + 5)
        raw_output = proc.stdout or proc.stderr or ""
        exec_time_ms = round((time.time() - start_time) * 1000, 2)

        # Parse packets
        sent_m = re.search(r"Sent\s*=\s*(\d+)", raw_output, re.IGNORECASE)
        recv_m = re.search(r"Received\s*=\s*(\d+)", raw_output, re.IGNORECASE)
        lost_m = re.search(r"Lost\s*=\s*(\d+)", raw_output, re.IGNORECASE)
        loss_pct_m = re.search(r"\((\d+)%\s*loss\)", raw_output, re.IGNORECASE)

        sent = int(sent_m.group(1)) if sent_m else count
        received = int(recv_m.group(1)) if recv_m else 0
        lost = int(lost_m.group(1)) if lost_m else (sent - received)
        loss_pct = float(loss_pct_m.group(1)) if loss_pct_m else (100.0 if received == 0 else 0.0)

        # Parse RTT
        min_rtt_m = re.search(r"Minimum\s*=\s*(\d+)ms", raw_output, re.IGNORECASE)
        max_rtt_m = re.search(r"Maximum\s*=\s*(\d+)ms", raw_output, re.IGNORECASE)
        avg_rtt_m = re.search(r"Average\s*=\s*(\d+)ms", raw_output, re.IGNORECASE)

        min_rtt = float(min_rtt_m.group(1)) if min_rtt_m else None
        max_rtt = float(max_rtt_m.group(1)) if max_rtt_m else None
        avg_rtt = float(avg_rtt_m.group(1)) if avg_rtt_m else None

        success = received > 0 and proc.returncode == 0

        return {
            "target": target_clean,
            "test": "ping",
            "success": success,
            "packets_sent": sent,
            "packets_received": received,
            "packets_lost": lost,
            "packet_loss_percent": loss_pct,
            "min_rtt_ms": min_rtt,
            "avg_rtt_ms": avg_rtt,
            "max_rtt_ms": max_rtt,
            "raw_output": raw_output.strip(),
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }
    except subprocess.TimeoutExpired:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "target": target_clean,
            "test": "ping",
            "success": False,
            "packets_sent": count,
            "packets_received": 0,
            "packets_lost": count,
            "packet_loss_percent": 100.0,
            "error": f"Ping operation timed out after {exec_time_ms}ms.",
            "raw_output": "Request timed out.",
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "target": target_clean,
            "test": "ping",
            "success": False,
            "error": str(e),
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }

def run_traceroute_diagnostic(target: str, max_hops: int = 15) -> Dict[str, Any]:
    """Execute a real traceroute on Windows using tracert."""
    start_time = time.time()
    target_clean = target.strip()

    if not is_safe_target(target_clean):
        return {
            "target": target,
            "test": "traceroute",
            "success": False,
            "error": "Invalid target hostname or IP address format.",
            "execution_time_ms": 0,
            "timestamp": datetime.now().isoformat()
        }

    max_hops = max(1, min(max_hops, 30))
    # Windows tracert flags: -d (do not resolve addresses to hostnames), -h max_hops, -w 1000 (timeout ms per reply)
    cmd = ["tracert", "-d", "-h", str(max_hops), "-w", "1000", target_clean]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
        raw_output = proc.stdout or proc.stderr or ""
        exec_time_ms = round((time.time() - start_time) * 1000, 2)

        hops = []
        for line in raw_output.splitlines():
            line_str = line.strip()
            # Match hop lines like: 1    <1 ms    <1 ms    <1 ms  192.168.1.1
            m = re.match(r"^\s*(\d+)\s+((?:(?:<\d+|\d+)\s*ms|\*)\s+){1,3}(.*)$", line_str)
            if m:
                hop_num = int(m.group(1))
                rest = m.group(3).strip()
                # Find IP address if present
                ip_match = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", rest)
                hop_ip = ip_match.group(1) if ip_match else ("*" if "*" in rest else rest)
                hops.append({
                    "hop": hop_num,
                    "target": hop_ip,
                    "details": line_str
                })

        success = len(hops) > 0 and "trace complete" in raw_output.lower() or any(h.get("target") == target_clean for h in hops)

        return {
            "target": target_clean,
            "test": "traceroute",
            "success": bool(hops),
            "trace_completed": "trace complete" in raw_output.lower(),
            "hops_count": len(hops),
            "hops": hops,
            "raw_output": raw_output.strip(),
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }
    except subprocess.TimeoutExpired:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "target": target_clean,
            "test": "traceroute",
            "success": False,
            "error": "Traceroute timed out before completing all hops.",
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "target": target_clean,
            "test": "traceroute",
            "success": False,
            "error": str(e),
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }

def run_tcp_port_diagnostic(host: str, port: int, timeout_seconds: float = 3.0) -> Dict[str, Any]:
    """Test TCP connectivity to a specific host and port."""
    start_time = time.time()
    host_clean = host.strip()

    if not is_safe_target(host_clean):
        return {
            "host": host,
            "port": port,
            "test": "tcp_port",
            "success": False,
            "error": "Invalid target host format.",
            "execution_time_ms": 0,
            "timestamp": datetime.now().isoformat()
        }

    try:
        resolved_ip = socket.gethostbyname(host_clean)
    except socket.gaierror as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "host": host_clean,
            "port": port,
            "test": "tcp_port",
            "status": "DNS_FAILURE",
            "success": False,
            "error": f"Failed to resolve host '{host_clean}': {e}",
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout_seconds)

    conn_start = time.time()
    err_code = sock.connect_ex((resolved_ip, port))
    connect_time_ms = round((time.time() - conn_start) * 1000, 2)
    sock.close()

    exec_time_ms = round((time.time() - start_time) * 1000, 2)

    if err_code == 0:
        status_label = "OPEN"
        success = True
        details = f"Connection successfully established to {resolved_ip}:{port} in {connect_time_ms}ms."
    elif err_code in (10061, 111):
        status_label = "CLOSED"
        success = False
        details = f"Port {port} is closed (Connection refused by {resolved_ip})."
    elif err_code in (10060, 110):
        status_label = "FILTERED/TIMEOUT"
        success = False
        details = f"Connection timed out to {resolved_ip}:{port} after {timeout_seconds}s (likely firewalled or dropped)."
    else:
        status_label = f"ERROR_{err_code}"
        success = False
        details = f"Socket connection failed with error code {err_code}."

    return {
        "host": host_clean,
        "resolved_ip": resolved_ip,
        "port": port,
        "test": "tcp_port",
        "status": status_label,
        "success": success,
        "connect_time_ms": connect_time_ms if success else None,
        "details": details,
        "execution_time_ms": exec_time_ms,
        "timestamp": datetime.now().isoformat()
    }

def run_dns_diagnostic(query: str) -> Dict[str, Any]:
    """Perform forward or reverse DNS lookup."""
    start_time = time.time()
    query_clean = query.strip()

    if not is_safe_target(query_clean):
        return {
            "query": query,
            "test": "dns",
            "success": False,
            "error": "Invalid query format.",
            "execution_time_ms": 0,
            "timestamp": datetime.now().isoformat()
        }

    is_ip = bool(re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", query_clean))

    try:
        if is_ip:
            # Reverse lookup
            canonical, aliases, addresses = socket.gethostbyaddr(query_clean)
            exec_time_ms = round((time.time() - start_time) * 1000, 2)
            return {
                "query": query_clean,
                "test": "dns",
                "lookup_type": "reverse",
                "success": True,
                "canonical_name": canonical,
                "aliases": aliases,
                "addresses": addresses,
                "execution_time_ms": exec_time_ms,
                "timestamp": datetime.now().isoformat()
            }
        else:
            # Forward lookup
            addr_info = socket.getaddrinfo(query_clean, None)
            addresses = sorted(list({entry[4][0] for entry in addr_info}))
            canonical_name = query_clean
            try:
                host_info = socket.gethostbyname_ex(query_clean)
                canonical_name = host_info[0]
            except Exception:
                pass

            exec_time_ms = round((time.time() - start_time) * 1000, 2)
            return {
                "query": query_clean,
                "test": "dns",
                "lookup_type": "forward",
                "success": True,
                "canonical_name": canonical_name,
                "addresses": addresses,
                "execution_time_ms": exec_time_ms,
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        exec_time_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "query": query_clean,
            "test": "dns",
            "lookup_type": "reverse" if is_ip else "forward",
            "success": False,
            "error": str(e),
            "execution_time_ms": exec_time_ms,
            "timestamp": datetime.now().isoformat()
        }

def run_device_health_check(device_id: int) -> Dict[str, Any]:
    """
    Perform a complete real diagnostic health check for a device:
    - Database profile and connection configuration
    - GNS3 simulator hardware state (if linked)
    - Real ICMP ping reachability
    - Console port TCP connectivity test
    - Active fault incidents and recent latency statistics
    """
    start_time = time.time()
    device = database.get_device_by_id(device_id)
    if not device:
        return {
            "device_id": device_id,
            "success": False,
            "error": "Device not found in database.",
            "timestamp": datetime.now().isoformat()
        }

    # 1. Ping check
    ping_res = run_ping_diagnostic(device["ip_address"], count=3, timeout_ms=1000)

    # 2. GNS3 state check
    gns3_info = {"associated": False, "status": "unknown"}
    gns3_id = device.get("gns3_node_id")
    proj_id = database.get_setting("gns3_selected_project_id", "")
    settings = database.get_all_settings()
    client = GNS3Client(
        base_url=settings.get("gns3_url", "http://127.0.0.1:3080"),
        username=settings.get("gns3_username", "admin"),
        password=settings.get("gns3_password", "admin")
    )
    if proj_id and gns3_id:
        try:
            node = client.get_node(proj_id, gns3_id)
            if node:
                gns3_info = {
                    "associated": True,
                    "node_id": node.get("node_id"),
                    "name": node.get("name"),
                    "node_type": node.get("node_type"),
                    "status": node.get("status"),
                    "console_port": node.get("console"),
                    "ports_count": len(node.get("ports", []))
                }
        except Exception as e:
            gns3_info = {"associated": True, "error": str(e)}

    # 3. Connection & Console check
    conn = database.get_device_connection(device_id)
    console_check = None
    if conn and conn.get("port"):
        console_port = int(conn["port"])
        console_host = conn.get("host") or "127.0.0.1"
        console_check = run_tcp_port_diagnostic(console_host, console_port, timeout_seconds=1.5)
    elif gns3_info.get("console_port"):
        console_port = int(gns3_info["console_port"])
        console_check = run_tcp_port_diagnostic("127.0.0.1", console_port, timeout_seconds=1.5)

    # 4. Fault incidents
    faults = database.get_fault_history(device_id=device_id)
    active_faults = [f for f in faults if f.get("status") == "active"]

    # 5. Recent latency statistics
    recent_latencies = database.get_recent_results_for_device(device_id, limit=5)

    # Determine overall status honestly
    is_ping_ok = ping_res.get("success", False)
    is_console_ok = console_check.get("success", False) if console_check else False
    gns3_power = gns3_info.get("status")

    if not is_ping_ok:
        if gns3_power == "stopped":
            overall_health = "OFFLINE (GNS3 Node Stopped)"
        elif active_faults:
            overall_health = "CRITICAL FAULT DETECTED"
        else:
            overall_health = "UNREACHABLE (Ping Failed)"
    elif active_faults:
        overall_health = "DEGRADED (Active Faults Logged)"
    else:
        overall_health = "HEALTHY (Online)"

    exec_time_ms = round((time.time() - start_time) * 1000, 2)

    return {
        "device_id": device_id,
        "device_name": device["name"],
        "ip_address": device["ip_address"],
        "device_type": device["device_type"],
        "overall_health": overall_health,
        "ping_diagnostic": ping_res,
        "gns3_diagnostic": gns3_info,
        "console_diagnostic": console_check,
        "active_faults_count": len(active_faults),
        "active_faults": active_faults[:3],
        "recent_latencies": recent_latencies,
        "execution_time_ms": exec_time_ms,
        "timestamp": datetime.now().isoformat()
    }
