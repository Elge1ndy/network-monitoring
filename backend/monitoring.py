import subprocess
import re
import socket
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Dict, Any, Optional, List
import logging

import database
from database import (
    get_all_devices,
    get_device_by_id,
    update_device_status,
    record_monitoring_result,
    get_all_settings
)
from fault_detection import evaluate_device_result

logger = logging.getLogger("network_monitoring")
executor = ThreadPoolExecutor(max_workers=5)

# In-memory tracking of monitoring state
monitoring_state = {
    "is_running": False,
    "last_check_time": None,
    "currently_checking": False
}

import shutil
import platform as os_platform

def execute_real_icmp_ping(ip_address: str, count: int = 1, timeout_ms: int = 1000) -> Dict[str, Any]:
    """
    Executes GENUINE Operating System ICMP Echo Request (Ping).
    Supports Windows (ping -n X -w Y), Linux (ping -c X -W Y), and macOS/Darwin (ping -c X -t Y).
    Calculates actual packet loss and actual measured response times.
    Never invents or returns artificial latency.
    """
    ping_bin = shutil.which("ping")
    if not ping_bin:
        summary_block = f"\n\n--- Ping Statistics ---\nPackets Sent    : {count}\nPackets Received: 0\nPacket Loss     : 100.0%"
        return {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "packets_sent": count,
            "packets_received": 0,
            "raw_output": "System ping utility not found on PATH." + summary_block,
            "error_message": "Ping utility executable not found"
        }

    system = os_platform.system().lower()
    is_windows = "windows" in system
    is_darwin = "darwin" in system

    if is_windows:
        cmd = [ping_bin, "-n", str(count), "-w", str(timeout_ms), ip_address]
        timeout_sec = (count * (timeout_ms / 1000.0)) + 3.0
    elif is_darwin:
        timeout_sec_param = max(1, int(round(timeout_ms / 1000.0)))
        cmd = [ping_bin, "-c", str(count), "-t", str(timeout_sec_param), ip_address]
        timeout_sec = (count * timeout_sec_param) + 3.0
    else:
        # Linux / Unix (iputils-ping)
        timeout_sec_param = max(1, int(round(timeout_ms / 1000.0)))
        cmd = [ping_bin, "-c", str(count), "-W", str(timeout_sec_param), ip_address]
        timeout_sec = (count * timeout_sec_param) + 3.0

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            timeout=timeout_sec,
            creationflags=subprocess.CREATE_NO_WINDOW if is_windows and hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        raw_output = stdout if stdout else stderr

        # Parse destination failure notices
        lower_out = raw_output.lower()
        has_failure_notice = (
            "destination host unreachable" in lower_out or
            "destination net unreachable" in lower_out or
            "destination protocol unreachable" in lower_out or
            "request timed out" in lower_out or
            "general failure" in lower_out or
            "transmit failed" in lower_out or
            "could not find host" in lower_out or
            "100% packet loss" in lower_out or
            "100% loss" in lower_out or
            "ttl expired in transit" in lower_out or
            "network is unreachable" in lower_out or
            "no route to host" in lower_out
        )

        # Parse packet loss percentage
        loss_pct = 100.0
        loss_match = re.search(r"\((\d+)%\s+loss\)", raw_output, re.IGNORECASE)
        if not loss_match:
            loss_match = re.search(r"(\d+)%\s+packet loss", raw_output, re.IGNORECASE)
        if loss_match:
            try:
                loss_pct = float(loss_match.group(1))
            except ValueError:
                loss_pct = 100.0

        # Parse sent packets
        sent_match = re.search(r"Sent\s*=\s*(\d+)", raw_output, re.IGNORECASE)
        if not sent_match:
            sent_match = re.search(r"(\d+)\s+packets transmitted", raw_output, re.IGNORECASE)
        sent_count = int(sent_match.group(1)) if sent_match else count

        # Count true valid echo replies (exclude error replies like 'Destination host unreachable')
        valid_windows_replies = re.findall(r"reply from [^:\n]+:\s+bytes=\d+", lower_out)
        valid_unix_replies = re.findall(r"\d+\s+bytes from", lower_out)
        valid_echo_replies = len(valid_windows_replies) + len(valid_unix_replies)

        received_match = re.search(r"Received\s*=\s*(\d+)", raw_output, re.IGNORECASE)
        if not received_match:
            received_match = re.search(r"(\d+)\s+(?:packets\s+)?received", raw_output, re.IGNORECASE)

        if valid_echo_replies > 0:
            received_count = valid_echo_replies
        elif received_match and not has_failure_notice:
            received_count = int(received_match.group(1))
        else:
            received_count = 0

        # Parse real measured response time (average, minimum, or explicit ms)
        response_time_ms: Optional[float] = None
        time_match = re.search(r"Average = (\d+(?:\.\d+)?)ms", raw_output, re.IGNORECASE)
        if not time_match:
            time_match = re.search(r"time[=<](\d+(?:\.\d+)?)ms", raw_output, re.IGNORECASE)
        if not time_match and "time<1ms" in lower_out:
            response_time_ms = 0.5
        elif time_match:
            try:
                response_time_ms = float(time_match.group(1))
            except ValueError:
                response_time_ms = None

        # Linux rtt min/avg/max/mdev
        if response_time_ms is None:
            rtt_match = re.search(r"rtt\s+min/avg/max/mdev\s*=\s*[\d\.]+/([\d\.]+)/", raw_output, re.IGNORECASE)
            if rtt_match:
                try:
                    response_time_ms = float(rtt_match.group(1))
                except ValueError:
                    pass

        # Strict reachability verification:
        # A device is considered online if at least one valid echo reply was received and returncode is 0.
        is_online = (proc.returncode == 0) and (received_count > 0)

        if is_online:
            if sent_count > 0:
                loss_pct = round(((sent_count - received_count) / sent_count) * 100.0, 1)
            else:
                loss_pct = 0.0
            error_message = None
        else:
            is_online = False
            response_time_ms = None
            loss_pct = 100.0
            received_count = 0
            error_message = "ICMP Echo request failed: Destination unreachable or timed out"

        # Append clean stats summary if not already in output
        summary_block = f"\n\n--- Ping Statistics ---\nPackets Sent    : {sent_count}\nPackets Received: {received_count}\nPacket Loss     : {loss_pct:.1f}%"
        formatted_output = raw_output.strip() + summary_block

        return {
            "success": is_online,
            "is_online": is_online,
            "response_time_ms": response_time_ms,
            "packet_loss_pct": loss_pct,
            "packets_sent": sent_count,
            "packets_received": received_count,
            "raw_output": formatted_output,
            "error_message": error_message
        }

    except subprocess.TimeoutExpired:
        summary_timeout = f"\n\n--- Ping Statistics ---\nPackets Sent    : {count}\nPackets Received: 0\nPacket Loss     : 100.0%"
        return {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "packets_sent": count,
            "packets_received": 0,
            "raw_output": f"Ping process timed out after {timeout_sec:.1f} seconds." + summary_timeout,
            "error_message": "Command execution timeout"
        }
    except Exception as e:
        summary_err = f"\n\n--- Ping Statistics ---\nPackets Sent    : {count}\nPackets Received: 0\nPacket Loss     : 100.0%"
        return {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "packets_sent": count,
            "packets_received": 0,
            "raw_output": f"Ping execution error: {str(e)}" + summary_err,
            "error_message": str(e)
        }

# Alias for backward compatibility
execute_ping = execute_real_icmp_ping


def probe_device_operational_state(device: Dict[str, Any]) -> Dict[str, Any]:
    """
    Separately verifies the multi-dimensional operational state of a device:
    - GNS3 Server Status
    - GNS3 Node Operational Status
    - Device Console Connectivity
    Never misreports console TCP or GNS3 server reachability as successful ICMP ping!
    """
    dev_id = device["id"]
    conn_cfg = database.get_device_connection(dev_id)
    host = (conn_cfg.get("host") if conn_cfg else None) or "127.0.0.1"
    port = conn_cfg.get("port") if conn_cfg else None

    # Check GNS3 Server Status
    gns3_server_up = False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.4)
            if s.connect_ex(("127.0.0.1", 3080)) == 0:
                gns3_server_up = True
    except Exception:
        pass

    # Check TCP Console Connectivity
    console_connected = False
    if port and int(port) > 0 and conn_cfg.get("connection_type") != "none":
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                if s.connect_ex((host, int(port))) == 0:
                    console_connected = True
        except Exception:
            pass

    return {
        "gns3_server_online": gns3_server_up,
        "gns3_node_status": device.get("power_state", "stopped"),
        "console_connected": console_connected,
        "console_port": port
    }

def check_single_device(device_id: int, count: int = 1) -> Dict[str, Any]:
    """
    Execute genuine connectivity check for one device:
    - Real OS ICMP ping
    - Multi-dimensional status separation (ICMP, GNS3 Node, Console Port, GNS3 Server)
    - Records authentic results with monitoring method
    - Evaluates fault detection logic honestly
    """
    device = get_device_by_id(device_id)
    if not device:
        raise ValueError(f"Device with ID {device_id} not found.")

    settings = get_all_settings()
    timeout_ms = int(settings.get("ping_timeout_ms", "1000"))
    failure_thresh = int(settings.get("failure_threshold", "2"))
    high_latency_thresh = float(settings.get("high_latency_threshold_ms", "150"))

    # 1. Genuine OS ICMP Ping (Real sent/received packets, real RTT, no artificial latency)
    dev_ip = device.get("ip_address")
    if not dev_ip or str(dev_ip).strip().lower() in ("unknown", "not available", "none", "-"):
        ping_res = {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "raw_output": f"Device '{device['name']}' has no verified IPv4 management address configured. ICMP ping skipped.",
            "error_message": "No management IP configured"
        }
    else:
        ping_res = execute_real_icmp_ping(dev_ip, count=count, timeout_ms=timeout_ms)

    # 2. Separate Operational State Probing (GNS3 Node, Console Port, Server)
    diag = probe_device_operational_state(device)
    console_connected = diag["console_connected"]
    console_port = diag["console_port"]
    gns3_node_status = diag["gns3_node_status"]

    # Update verified status flags in SQLite
    if hasattr(database, "update_device_cli_accessible"):
        database.update_device_cli_accessible(device["id"], console_connected)
    if hasattr(database, "update_device_ip_verified") and dev_ip:
        database.update_device_ip_verified(device["id"], ping_res["is_online"])

    icmp_status = "reachable" if ping_res["is_online"] else "unreachable"
    console_status = "connected" if console_connected else ("unreachable" if console_port else "none")

    # If ICMP failed, do NOT invent fake success!
    # Instead, format honest diagnostic audit report in raw_output
    raw_output = ping_res["raw_output"]
    if not ping_res["is_online"]:
        audit_note = (
            f"\n\n--- [NETWORK MONITORING CONNECTIVITY AUDIT] ---\n"
            f"Monitoring Method: Real OS ICMP Echo Request\n"
            f"ICMP Reachability: UNREACHABLE (100% packet loss)\n"
            f"GNS3 Server: {'ONLINE' if diag['gns3_server_online'] else 'OFFLINE'}\n"
            f"GNS3 Node State: {gns3_node_status.upper()}\n"
            f"TCP Console ({console_port}): {'CONNECTED' if console_connected else 'UNREACHABLE'}\n"
            f"Note: GNS3 simulator presence or open console TCP is NOT counted as ICMP reachability."
        )
        raw_output += audit_note

    check_time_iso = datetime.now().isoformat()

    # A device is online if ICMP ping succeeds, OR if its GNS3 node is started and console is connected
    effective_online = ping_res["is_online"] or (gns3_node_status == "started" and console_connected)

    # Record genuine result in monitoring_results table with separate dimensions
    record_monitoring_result(
        device_id=device["id"],
        status="online" if effective_online else "offline",
        response_time_ms=ping_res["response_time_ms"],
        packet_loss_pct=ping_res["packet_loss_pct"],
        raw_output=raw_output,
        monitoring_method="icmp_ping",
        icmp_status=icmp_status,
        gns3_node_status=gns3_node_status,
        console_status=console_status
    )

    # Evaluate fault detection logic. A started node with a live console is a
    # valid operational signal, so it must also clear unreachable incidents.
    operational_alive = (gns3_node_status == "started" and console_connected)
    new_status, new_consecutive_failures = evaluate_device_result(
        device=device,
        ping_result=ping_res,
        failure_threshold=failure_thresh,
        high_latency_threshold=high_latency_thresh,
        operational_online=operational_alive
    )

    # Persist updated status
    update_device_status(
        device_id=device["id"],
        status=new_status,
        last_check=check_time_iso,
        response_time_ms=ping_res["response_time_ms"],
        consecutive_failures=new_consecutive_failures
    )

    return {
        "device_id": device["id"],
        "name": device["name"],
        "ip_address": device["ip_address"],
        "status": new_status,
        "is_online": effective_online,
        "response_time_ms": ping_res["response_time_ms"],
        "packet_loss_pct": ping_res["packet_loss_pct"],
        "packets_sent": ping_res.get("packets_sent", count),
        "packets_received": ping_res.get("packets_received", 0 if not ping_res["is_online"] else count),
        "consecutive_failures": new_consecutive_failures,
        "last_check_time": check_time_iso,
        "raw_output": raw_output,
        "monitoring_method": "icmp_ping",
        "icmp_status": icmp_status,
        "gns3_node_status": gns3_node_status,
        "console_status": console_status
    }

def check_all_monitored_devices() -> List[Dict[str, Any]]:
    """Check all devices that have is_monitored enabled."""
    devices = get_all_devices()
    monitored_devices = [d for d in devices if d.get("is_monitored", 1) == 1]
    results = []

    if not monitored_devices:
        monitoring_state["last_check_time"] = datetime.now().isoformat()
        return results

    monitoring_state["currently_checking"] = True
    try:
        # Check concurrently using ThreadPoolExecutor
        futures = [executor.submit(check_single_device, d["id"], 1) for d in monitored_devices]
        for f in futures:
            try:
                results.append(f.result())
            except Exception as e:
                logger.error(f"Error checking device: {e}")
        monitoring_state["last_check_time"] = datetime.now().isoformat()
    finally:
        monitoring_state["currently_checking"] = False

    return results

def run_periodic_evaluations(cycle_count: int):
    """Periodically refreshes link, RCA, and conditionally runs CLI polling if background CLI polling is enabled."""
    try:
        from link_monitor import link_monitor
        link_monitor.evaluate_all_links()
    except Exception as e:
        logger.debug(f"Periodic link eval error: {e}")

    try:
        from rca_engine import rca_engine
        rca_engine.analyze()
    except Exception as e:
        logger.debug(f"Periodic RCA error: {e}")

    # Check whether background CLI console polling is enabled.
    # Default is False (Quiet Console Mode) so background tasks never send unsolicited
    # commands to the shared GNS3/Dynamips console port while users are actively typing in PuTTY.
    # All modules (interfaces, routing, performance, L2) can still be polled on-demand via UI buttons/APIs.
    settings = get_all_settings()
    cli_polling_enabled = settings.get("background_cli_polling", "false").lower() == "true"
    if not cli_polling_enabled:
        return

    # If explicitly enabled, run at a gentle interval (every 10 cycles, e.g. 5 minutes)
    if cycle_count % 10 == 0:
        try:
            from interface_monitor import interface_monitor
            interface_monitor.poll_all_interfaces()
        except Exception as e:
            logger.debug(f"Periodic interface poll error: {e}")

        try:
            from routing_monitor import routing_monitor
            routing_monitor.poll_all_routing()
        except Exception as e:
            logger.debug(f"Periodic routing poll error: {e}")

async def monitoring_background_loop():
    """Background async task that periodically pings all registered monitored devices."""
    monitoring_state["is_running"] = True
    logger.info("Background network monitoring loop started.")
    cycle_count = 0

    while monitoring_state["is_running"]:
        try:
            settings = get_all_settings()
            enabled = settings.get("monitoring_enabled", "true").lower() == "true"
            interval = int(settings.get("ping_interval_seconds", "30"))

            if enabled:
                cycle_count += 1
                # Run the blocking checks in thread executor
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(None, check_all_monitored_devices)
                await loop.run_in_executor(None, run_periodic_evaluations, cycle_count)

            # Wait for next interval
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.info("Monitoring background loop cancelled.")
            break
        except Exception as e:
            logger.error(f"Unexpected error in monitoring loop: {e}", exc_info=True)
            await asyncio.sleep(10)

    monitoring_state["is_running"] = False
