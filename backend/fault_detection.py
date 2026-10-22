from typing import Dict, Any, Tuple
from datetime import datetime
import database

def evaluate_device_result(
    device: Dict[str, Any],
    ping_result: Dict[str, Any],
    failure_threshold: int = 2,
    high_latency_threshold: float = 150.0
) -> Tuple[str, int]:
    """
    Evaluates the result of a ping check against the device state and configuration.
    Returns: (new_status, new_consecutive_failures)
    """
    device_id = device["id"]
    device_name = device["name"]
    ip_address = device["ip_address"]
    current_status = device.get("status", "unknown")
    current_failures = int(device.get("consecutive_failures", 0))

    is_online = ping_result.get("is_online", False)
    response_time = ping_result.get("response_time_ms")
    packet_loss = ping_result.get("packet_loss_pct", 100.0)

    if is_online:
        # Ping succeeded: reset consecutive failures
        new_consecutive_failures = 0
        new_status = "online"

        # 1. Check if there was an active "Device Unreachable" incident to resolve
        active_unreachable = database.get_active_incident(device_id, "Device Unreachable")
        if active_unreachable:
            database.resolve_fault_incident(active_unreachable["id"])

        # 2. Check for High Latency fault
        if response_time is not None and response_time > high_latency_threshold:
            active_latency = database.get_active_incident(device_id, "High Response Time")
            if not active_latency:
                database.create_fault_incident(
                    device_id=device_id,
                    device_name=device_name,
                    ip_address=ip_address,
                    fault_type="High Response Time",
                    severity="Warning",
                    description=(
                        f"High response time detected: {response_time:.1f}ms exceeds configured threshold "
                        f"of {high_latency_threshold:.1f}ms."
                    )
                )
        else:
            # Latency is normal: resolve any active High Response Time alert
            active_latency = database.get_active_incident(device_id, "High Response Time")
            if active_latency:
                database.resolve_fault_incident(active_latency["id"])

        # 3. Check for Partial Packet Loss (e.g. 1% - 99%)
        if 0 < packet_loss < 100:
            active_loss = database.get_active_incident(device_id, "Packet Loss")
            if not active_loss:
                database.create_fault_incident(
                    device_id=device_id,
                    device_name=device_name,
                    ip_address=ip_address,
                    fault_type="Packet Loss",
                    severity="Warning",
                    description=f"Packet loss of {packet_loss:.0f}% detected during ping probe."
                )
        elif packet_loss == 0:
            active_loss = database.get_active_incident(device_id, "Packet Loss")
            if active_loss:
                database.resolve_fault_incident(active_loss["id"])

    else:
        # Ping failed: increment consecutive failures
        new_consecutive_failures = current_failures + 1

        # Only mark as 'offline' once failure threshold is reached
        if new_consecutive_failures >= failure_threshold:
            new_status = "offline"

            # Check if active unreachable incident already exists to avoid duplicate alerts
            active_unreachable = database.get_active_incident(device_id, "Device Unreachable")
            if not active_unreachable:
                database.create_fault_incident(
                    device_id=device_id,
                    device_name=device_name,
                    ip_address=ip_address,
                    fault_type="Device Unreachable",
                    severity="Critical",
                    description=(
                        f"Device '{device_name}' ({ip_address}) failed {new_consecutive_failures} consecutive "
                        f"ping checks. ICMP echo requests timed out or returned destination unreachable."
                    )
                )
        else:
            # Did not reach threshold yet: preserve previous status or remain in current state
            new_status = current_status if current_status != "unknown" else "unknown"

    return new_status, new_consecutive_failures
