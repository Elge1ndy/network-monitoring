"""
Performance Monitoring Engine (Feature 6)
Collects real CPU, Memory, Interface Error counters, and calculated Bandwidth Utilization
from network devices. Applies warning and critical thresholds, logs historical readings,
and generates performance alerts. Displays N/A for unsupported devices.
"""

import re
import time
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

import database
from cli_manager import cli_manager

logger = logging.getLogger("performance_monitor")

# In-memory tracking for delta bandwidth calculations
_last_interface_octets: Dict[str, Dict[str, Any]] = {}

def parse_cisco_cpu(raw_text: str) -> Optional[float]:
    """
    Parses 'show processes cpu | include CPU utilization'
    Example:
    CPU utilization for five seconds: 2%/0%; one minute: 3%; five minutes: 1%
    Returns 5-second CPU utilization percentage as float.
    """
    m = re.search(r"five seconds:\s*(\d+)%", raw_text, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            pass
    # Alternative format: "CPU utilization: X%"
    m2 = re.search(r"CPU utilization.*?(\d+)%", raw_text, re.IGNORECASE)
    if m2:
        try:
            return float(m2.group(1))
        except ValueError:
            pass
    return None

def parse_cisco_memory(raw_text: str) -> Tuple[Optional[float], Optional[int], Optional[int]]:
    """
    Parses 'show memory statistics'
    Example:
                    Head    Total(b)     Used(b)     Free(b)
    Processor   6602E400    28108576    20118744     7989832
    Returns: (used_pct, used_bytes, free_bytes)
    """
    for line in raw_text.splitlines():
        line_clean = line.strip()
        if line_clean.lower().startswith("processor"):
            parts = line_clean.split()
            # Processor <Head> <Total> <Used> <Free>
            if len(parts) >= 5:
                try:
                    total_b = int(parts[2])
                    used_b = int(parts[3])
                    free_b = int(parts[4])
                    used_pct = round((used_b / total_b) * 100.0, 1) if total_b > 0 else 0.0
                    return used_pct, used_b, free_b
                except ValueError:
                    pass
    return None, None, None

class PerformanceMonitor:
    """Collects real system and interface performance metrics."""

    @classmethod
    def poll_device_performance(cls, device: Dict[str, Any]) -> Dict[str, Any]:
        dev_id = device["id"]
        dev_name = device["name"]
        dtype = (device.get("device_type") or "").lower()

        cpu_pct: Optional[float] = None
        mem_pct: Optional[float] = None
        mem_used: Optional[int] = None
        mem_free: Optional[int] = None
        is_supported = True

        if "pc" in dtype:
            # VPCS does not have Cisco IOS CPU/memory metrics
            is_supported = False
        else:
            # 1. Cisco CPU Utilization
            res_cpu = cli_manager.execute_command(dev_id, "show processes cpu | include CPU utilization")
            if res_cpu.get("success") and res_cpu.get("output"):
                cpu_pct = parse_cisco_cpu(res_cpu["output"])

            # 2. Cisco Memory Statistics
            res_mem = cli_manager.execute_command(dev_id, "show memory statistics")
            if res_mem.get("success") and res_mem.get("output"):
                mem_pct, mem_used, mem_free = parse_cisco_memory(res_mem["output"])

        # 3. Interface Errors & Bandwidth Calculation from device_interfaces table
        ifaces = database.get_device_interfaces(device_id=dev_id)
        total_in_err = sum(i.get("in_errors", 0) for i in ifaces)
        total_out_err = sum(i.get("out_errors", 0) for i in ifaces)

        # Compute Bandwidth from octet rate difference
        now_time = time.time()
        bw_in_kbps = 0.0
        bw_out_kbps = 0.0

        for iface in ifaces:
            key = f"{dev_id}_{iface['interface_name']}"
            curr_in = iface.get("in_octets", 0)
            curr_out = iface.get("out_octets", 0)

            if key in _last_interface_octets:
                prev_in = _last_interface_octets[key]["in"]
                prev_out = _last_interface_octets[key]["out"]
                prev_time = _last_interface_octets[key]["time"]
                dt = max(now_time - prev_time, 1.0)

                delta_in = max(curr_in - prev_in, 0)
                delta_out = max(curr_out - prev_out, 0)

                # kbps = (bytes * 8) / (seconds * 1000)
                bw_in_kbps += round((delta_in * 8) / (dt * 1000.0), 2)
                bw_out_kbps += round((delta_out * 8) / (dt * 1000.0), 2)

            _last_interface_octets[key] = {
                "in": curr_in,
                "out": curr_out,
                "time": now_time
            }

        # 4. Threshold Evaluation (Warning: CPU > 80%, Critical: CPU > 90%)
        if cpu_pct is not None:
            if cpu_pct >= 90.0:
                active_inc = database.get_active_incident(dev_id, "High CPU Utilization")
                if not active_inc:
                    database.create_fault_incident(
                        device_id=dev_id,
                        device_name=dev_name,
                        ip_address=device.get("ip_address", ""),
                        fault_type="High CPU Utilization",
                        severity="Critical",
                        description=f"CPU utilization reached CRITICAL level: {cpu_pct:.1f}% (Threshold: 90%)."
                    )
            elif cpu_pct >= 80.0:
                active_inc = database.get_active_incident(dev_id, "High CPU Utilization")
                if not active_inc:
                    database.create_fault_incident(
                        device_id=dev_id,
                        device_name=dev_name,
                        ip_address=device.get("ip_address", ""),
                        fault_type="High CPU Utilization",
                        severity="Warning",
                        description=f"CPU utilization reached WARNING level: {cpu_pct:.1f}% (Threshold: 80%)."
                    )
            else:
                active_inc = database.get_active_incident(dev_id, "High CPU Utilization")
                if active_inc:
                    database.resolve_fault_incident(active_inc["id"], recovery_note="CPU returned to normal threshold")

        # 5. Record to database if supported
        if is_supported:
            database.record_device_performance_metric(
                device_id=dev_id,
                cpu_utilization_pct=cpu_pct,
                memory_utilization_pct=mem_pct,
                memory_used_bytes=mem_used,
                memory_free_bytes=mem_free,
                in_errors_total=total_in_err,
                out_errors_total=total_out_err,
                bandwidth_in_kbps=bw_in_kbps,
                bandwidth_out_kbps=bw_out_kbps
            )

        return {
            "device_id": dev_id,
            "device_name": dev_name,
            "supported": is_supported,
            "cpu_utilization_pct": cpu_pct if is_supported else None,
            "memory_utilization_pct": mem_pct if is_supported else None,
            "memory_used_bytes": mem_used if is_supported else None,
            "memory_free_bytes": mem_free if is_supported else None,
            "in_errors_total": total_in_err,
            "out_errors_total": total_out_err,
            "bandwidth_in_kbps": bw_in_kbps,
            "bandwidth_out_kbps": bw_out_kbps,
            "timestamp": datetime.now().isoformat()
        }

    @classmethod
    def poll_all_performance(cls) -> Dict[str, Any]:
        devices = database.get_all_devices()
        results = []
        for dev in devices:
            try:
                m = cls.poll_device_performance(dev)
                results.append(m)
            except Exception as e:
                logger.error(f"Performance poll error for {dev['name']}: {e}")
        return {
            "status": "success",
            "metrics": results,
            "timestamp": datetime.now().isoformat()
        }

performance_monitor = PerformanceMonitor()
