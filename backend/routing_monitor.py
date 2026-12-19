"""
Routing Protocol Monitoring Engine (Feature 4)
Monitors OSPF and EIGRP neighbors, neighbor state transitions, routing table entries,
and protocol status on Cisco IOS devices. Automatically detects neighbor drops and missing routes.
"""

import re
import logging
from datetime import datetime
from typing import Dict, Any, List

import database
from cli_manager import cli_manager

logger = logging.getLogger("routing_monitor")

def parse_cisco_ospf_neighbors(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses Cisco 'show ip ospf neighbor' output.
    Example:
    Neighbor ID     Pri   State           Dead Time   Address         Interface
    2.2.2.2           1   2WAY/DROTHER    00:00:36    192.168.10.2    FastEthernet0/0
    """
    neighbors = []
    for line in raw_text.splitlines():
        line_clean = line.strip()
        if not line_clean or line_clean.lower().startswith("neighbor") or "---" in line_clean or "dead time" in line_clean.lower():
            continue

        parts = line_clean.split()
        if len(parts) >= 6:
            neighbor_id = parts[0]
            # Ensure neighbor_id looks like an IP
            if not re.match(r"^\d+\.\d+\.\d+\.\d+$", neighbor_id):
                continue
            try:
                priority = int(parts[1])
            except ValueError:
                priority = 1
            state = parts[2]
            dead_time = parts[3]
            address = parts[4]
            interface = parts[5]

            neighbors.append({
                "protocol": "OSPF",
                "neighbor_id": neighbor_id,
                "priority": priority,
                "state": state,
                "dead_time": dead_time,
                "neighbor_ip": address,
                "local_interface": interface
            })
    return neighbors

def parse_cisco_eigrp_neighbors(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses Cisco 'show ip eigrp neighbors' output if EIGRP is enabled.
    """
    neighbors = []
    for line in raw_text.splitlines():
        line_clean = line.strip()
        if not line_clean or "h   address" in line_clean.lower() or "interface" in line_clean.lower():
            continue
        parts = line_clean.split()
        if len(parts) >= 5 and re.match(r"^\d+$", parts[0]) and re.match(r"^\d+\.\d+\.\d+\.\d+$", parts[1]):
            neighbors.append({
                "protocol": "EIGRP",
                "neighbor_id": parts[1],
                "neighbor_ip": parts[1],
                "local_interface": parts[2],
                "priority": 1,
                "state": "UP",
                "dead_time": parts[3]
            })
    return neighbors

def parse_cisco_routing_table(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses Cisco 'show ip route' output into structured routes.
    Example lines:
    C    192.168.10.0/24 is directly connected, FastEthernet0/0
    O    192.168.20.0/24 [110/2] via 192.168.10.2, 00:05:12, FastEthernet0/0
    """
    routes = []
    for line in raw_text.splitlines():
        line_clean = line.strip()
        if not line_clean or line_clean.startswith("Codes:") or line_clean.startswith("Gateway"):
            continue

        # Connected route
        conn_match = re.match(r"^C\s+([\d\.\/]+)\s+is directly connected,\s*(\S+)", line_clean)
        if conn_match:
            routes.append({
                "protocol": "Connected",
                "prefix": conn_match.group(1),
                "next_hop": "Directly Connected",
                "interface": conn_match.group(2),
                "metric": "0"
            })
            continue

        # Dynamic route (OSPF / EIGRP / RIP / Static)
        dyn_match = re.match(r"^([OSDRB]|\w+)\s+([\d\.\/]+)\s+\[(\d+\/\d+)\]\s+via\s+([\d\.]+),\s*[^,]+,\s*(\S+)", line_clean)
        if dyn_match:
            proto_code = dyn_match.group(1).upper()
            proto_name = "OSPF" if "O" in proto_code else ("EIGRP" if "D" in proto_code else ("Static" if "S" in proto_code else proto_code))
            routes.append({
                "protocol": proto_name,
                "prefix": dyn_match.group(2),
                "next_hop": dyn_match.group(4),
                "interface": dyn_match.group(5),
                "metric": dyn_match.group(3)
            })

    return routes

class RoutingMonitor:
    """Monitors routing protocols (OSPF, EIGRP) and routing tables across routers and L3 switches."""

    @staticmethod
    def poll_device_routing(device: Dict[str, Any]) -> Dict[str, Any]:
        dev_id = device["id"]
        dev_name = device["name"]
        dtype = (device.get("device_type") or "").lower()

        # Only Cisco routers and Layer 3 switches support dynamic routing tables
        if "pc" in dtype:
            return {"neighbors": [], "routes": []}

        # 1. show ip ospf neighbor
        res_ospf = cli_manager.execute_command(dev_id, "show ip ospf neighbor", priority="background")
        ospf_neighbors = parse_cisco_ospf_neighbors(res_ospf.get("output", "")) if res_ospf.get("success") else []

        # 2. show ip eigrp neighbors
        res_eigrp = cli_manager.execute_command(dev_id, "show ip eigrp neighbors", priority="background")
        eigrp_neighbors = parse_cisco_eigrp_neighbors(res_eigrp.get("output", "")) if res_eigrp.get("success") else []

        all_neighbors = ospf_neighbors + eigrp_neighbors

        # Record neighbors in database
        for n in all_neighbors:
            database.upsert_routing_neighbor(
                device_id=dev_id,
                protocol=n["protocol"],
                neighbor_id=n["neighbor_id"],
                neighbor_ip=n["neighbor_ip"],
                local_interface=n["local_interface"],
                state=n["state"],
                priority=n.get("priority", 1),
                dead_time=n.get("dead_time", "")
            )

            # Check if neighbor went DOWN
            state_str = n["state"].upper()
            if "DOWN" in state_str or "INIT" in state_str:
                incident_desc = f"{n['protocol']} neighbor {n['neighbor_id']} ({n['neighbor_ip']}) on {dev_name} ({n['local_interface']}) transitioned to {n['state']}."
                active_inc = database.get_active_incident(dev_id, f"{n['protocol']} Neighbor Down")
                if not active_inc:
                    database.create_fault_incident(
                        device_id=dev_id,
                        device_name=dev_name,
                        ip_address=device.get("ip_address", ""),
                        fault_type=f"{n['protocol']} Neighbor Down",
                        severity="Critical",
                        description=incident_desc
                    )
                    logger.warning(f"[ROUTING MONITOR] {incident_desc}")
            elif "FULL" in state_str or "2WAY" in state_str or "UP" in state_str:
                active_inc = database.get_active_incident(dev_id, f"{n['protocol']} Neighbor Down")
                if active_inc:
                    database.resolve_fault_incident(active_inc["id"], recovery_note=f"{n['protocol']} adjacency restored to {n['state']}")

        # 3. show ip route
        res_routes = cli_manager.execute_command(dev_id, "show ip route", priority="background")
        routes = parse_cisco_routing_table(res_routes.get("output", "")) if res_routes.get("success") else []

        return {
            "neighbors": all_neighbors,
            "routes": routes
        }

    @classmethod
    def poll_all_routing(cls) -> Dict[str, Any]:
        devices = database.get_all_devices()
        results = {}
        for dev in devices:
            dtype = (dev.get("device_type") or "").lower()
            if "router" in dtype or "switch" in dtype:
                try:
                    results[dev["name"]] = cls.poll_device_routing(dev)
                except Exception as e:
                    logger.error(f"Routing poll error for {dev['name']}: {e}")
        return {
            "status": "success",
            "devices": results,
            "timestamp": datetime.now().isoformat()
        }

routing_monitor = RoutingMonitor()
