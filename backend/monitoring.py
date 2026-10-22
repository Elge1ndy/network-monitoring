import subprocess
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Dict, Any, Optional, List
import logging

from database import (
    get_all_devices,
    get_device_by_id,
    update_device_status,
    record_monitoring_result,
    get_all_settings,
    update_settings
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

def execute_ping(ip_address: str, count: int = 1, timeout_ms: int = 1000) -> Dict[str, Any]:
    """
    Execute actual OS ping command on Windows and parse stdout.
    Uses: ping -n <count> -w <timeout_ms> <ip>
    """
    cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), ip_address]
    timeout_sec = (count * (timeout_ms / 1000.0)) + 3.0

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_sec,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
        )
        stdout = proc.stdout
        stderr = proc.stderr
        raw_output = stdout if stdout else stderr

        # Check for destination host unreachable or general failure
        is_unreachable_str = (
            "destination host unreachable" in stdout.lower() or
            "request timed out" in stdout.lower() or
            "general failure" in stdout.lower() or
            "transmit failed" in stdout.lower() or
            "could not find host" in stdout.lower()
        )

        # Extract packet loss
        loss_pct = 100.0
        loss_match = re.search(r"Lost = \d+ \((\d+)% loss\)", stdout, re.IGNORECASE)
        if loss_match:
            try:
                loss_pct = float(loss_match.group(1))
            except ValueError:
                pass

        # Extract packets received
        received_match = re.search(r"Received = (\d+)", stdout, re.IGNORECASE)
        received_count = int(received_match.group(1)) if received_match else 0

        # Extract response time
        response_time_ms: Optional[float] = None
        # Look for Average = Xms or time=Xms or time<1ms
        time_match = re.search(r"Average = (\d+)ms", stdout, re.IGNORECASE)
        if not time_match:
            time_match = re.search(r"time[=<](\d+)ms", stdout, re.IGNORECASE)
            if not time_match and "time<1ms" in stdout.lower():
                response_time_ms = 0.5

        if time_match and response_time_ms is None:
            try:
                response_time_ms = float(time_match.group(1))
            except ValueError:
                pass

        # A device is considered responding if received > 0 and loss < 100 and no host unreachable notice
        # Note: on Windows, if a gateway replies "Destination host unreachable", Received=1 but it's unreachable
        is_online = (received_count > 0) and (loss_pct < 100.0) and ("destination host unreachable" not in stdout.lower())

        if not is_online:
            response_time_ms = None

        return {
            "success": is_online,
            "is_online": is_online,
            "response_time_ms": response_time_ms,
            "packet_loss_pct": loss_pct,
            "raw_output": raw_output.strip(),
            "error_message": None if is_online else "Ping request failed or timed out"
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "raw_output": f"Ping timed out after {timeout_sec:.1f} seconds.",
            "error_message": "Command execution timeout"
        }
    except Exception as e:
        return {
            "success": False,
            "is_online": False,
            "response_time_ms": None,
            "packet_loss_pct": 100.0,
            "raw_output": f"Subprocess error: {str(e)}",
            "error_message": str(e)
        }

def check_single_device(device_id: int, count: int = 1) -> Dict[str, Any]:
    """Execute connectivity check for one device, update its status, evaluate faults, and record results."""
    device = get_device_by_id(device_id)
    if not device:
        raise ValueError(f"Device with ID {device_id} not found.")

    settings = get_all_settings()
    timeout_ms = int(settings.get("ping_timeout_ms", "1000"))
    failure_thresh = int(settings.get("failure_threshold", "2"))
    high_latency_thresh = float(settings.get("high_latency_threshold_ms", "150"))

    # Execute OS ping in thread pool
    ping_res = execute_ping(device["ip_address"], count=count, timeout_ms=timeout_ms)
    check_time_iso = datetime.now().isoformat()

    # Record probe result in monitoring_results table
    record_monitoring_result(
        device_id=device["id"],
        status="online" if ping_res["is_online"] else "offline",
        response_time_ms=ping_res["response_time_ms"],
        packet_loss_pct=ping_res["packet_loss_pct"],
        raw_output=ping_res["raw_output"]
    )

    # Evaluate fault detection logic (updates consecutive failures, raises/resolves alerts)
    new_status, new_consecutive_failures = evaluate_device_result(
        device=device,
        ping_result=ping_res,
        failure_threshold=failure_thresh,
        high_latency_threshold=high_latency_thresh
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
        "is_online": ping_res["is_online"],
        "response_time_ms": ping_res["response_time_ms"],
        "packet_loss_pct": ping_res["packet_loss_pct"],
        "consecutive_failures": new_consecutive_failures,
        "last_check_time": check_time_iso,
        "raw_output": ping_res["raw_output"]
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

async def monitoring_background_loop():
    """Background async task that periodically pings all registered monitored devices."""
    monitoring_state["is_running"] = True
    logger.info("Background network monitoring loop started.")

    while monitoring_state["is_running"]:
        try:
            settings = get_all_settings()
            enabled = settings.get("monitoring_enabled", "true").lower() == "true"
            interval = int(settings.get("ping_interval_seconds", "30"))

            if enabled:
                # Run the blocking check in thread
                loop = asyncio.get_running_loop()
                await loop.run_in_executor(None, check_all_monitored_devices)

            # Wait for next interval
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.info("Monitoring background loop cancelled.")
            break
        except Exception as e:
            logger.error(f"Unexpected error in monitoring loop: {e}", exc_info=True)
            await asyncio.sleep(10)

    monitoring_state["is_running"] = False
