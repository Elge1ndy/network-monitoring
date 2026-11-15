"""
Network Dependency and Impact Analysis Engine (Feature 4)
Builds topological dependency graphs, maps network subnets, isolates upstream root failures,
identifies affected downstream network segments, and distinguishes confirmed failures from suspected impact.
Generates comprehensive Network Impact Reports with severity scoring.
"""

import ipaddress
import json
import logging
from collections import deque, defaultdict
from datetime import datetime
from typing import Dict, Any, List, Set, Optional, Tuple

import database

logger = logging.getLogger("impact_analysis")


class NetworkImpactAnalyzer:
    """Analyzes topology dependencies and evaluates the cascade impact of active incidents."""

    def __init__(self):
        pass

    def get_topology_data(self) -> Tuple[Dict[int, List[int]], Dict[Tuple[int, int], Dict[str, Any]], Dict[int, Dict[str, Any]]]:
        """
        Builds adjacency graph, link metadata, and device index from database.
        Returns: (adj, edges, devices_by_id)
        """
        devices = database.get_all_devices()
        devices_by_id = {d["id"]: d for d in devices}

        adj: Dict[int, List[int]] = defaultdict(list)
        edges: Dict[Tuple[int, int], Dict[str, Any]] = {}

        links = database.get_all_topology_links()
        for l in links:
            u = l["source_device_id"]
            v = l["target_device_id"]
            if u in devices_by_id and v in devices_by_id:
                adj[u].append(v)
                adj[v].append(u)
                meta = {
                    "link_id": l["id"],
                    "source_id": u,
                    "target_id": v,
                    "source_name": devices_by_id[u]["name"],
                    "target_name": devices_by_id[v]["name"],
                    "source_port": l.get("source_port_label") or "Port",
                    "target_port_label": l.get("target_port_label") or "Port",
                    "label": l.get("label", "")
                }
                edges[(u, v)] = meta
                edges[(v, u)] = meta

        return adj, edges, devices_by_id

    def map_network_subnets(self, devices: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Maps devices to network subnets (e.g. 192.168.10.0/24).
        """
        subnets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for d in devices:
            ip = d.get("ip_address")
            if ip and "." in ip:
                try:
                    # Treat standard IPv4 as /24 subnet segment
                    prefix = ip.rsplit(".", 1)[0]
                    net_str = f"{prefix}.0/24"
                    subnets[net_str].append(d)
                except Exception:
                    pass
        return subnets

    def find_core_routers(self, devices_by_id: Dict[int, Dict[str, Any]]) -> List[int]:
        """Identifies root / core gateway routers."""
        cores = []
        for dev_id, d in devices_by_id.items():
            dtype = (d.get("device_type") or "").lower()
            name = (d.get("name") or "").lower()
            ip = d.get("ip_address", "")
            if "router" in dtype or name.startswith("r") or ip.endswith(".1"):
                cores.append(dev_id)
        if not cores and devices_by_id:
            cores.append(min(devices_by_id.keys()))
        return cores

    def find_isolated_nodes(
        self,
        severed_edges: Set[Tuple[int, int]],
        failed_nodes: Set[int],
        core_ids: List[int],
        adj: Dict[int, List[int]],
        all_node_ids: Set[int]
    ) -> Set[int]:
        """
        Calculates all nodes that lose any valid path to the core gateways.
        """
        visited = set()
        queue = deque()

        for c in core_ids:
            if c not in failed_nodes and c in all_node_ids:
                visited.add(c)
                queue.append(c)

        while queue:
            curr = queue.popleft()
            for neighbor in adj.get(curr, []):
                if neighbor in failed_nodes:
                    continue
                if (curr, neighbor) in severed_edges or (neighbor, curr) in severed_edges:
                    continue
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        isolated = all_node_ids - visited
        return isolated

    def analyze_network_impact(self) -> Dict[str, Any]:
        """
        Performs full Network Impact Analysis:
        1. Identifies active incidents (Device Down, Interface Down, Link Failure)
        2. Simulates network partitions
        3. Identifies downstream dependencies
        4. Distinguishes confirmed failures from suspected impact
        5. Computes affected subnets and impact severity
        6. Records Network Impact Report in SQLite
        """
        adj, edges, devices_by_id = self.get_topology_data()
        all_nodes = set(devices_by_id.keys())
        core_ids = self.find_core_routers(devices_by_id)
        subnets_map = self.map_network_subnets(list(devices_by_id.values()))

        active_faults = database.get_active_faults()
        link_statuses = database.get_all_link_statuses()
        failed_links = [l for l in link_statuses if l.get("status") == "failed"]

        severed_edges: Set[Tuple[int, int]] = set()
        failed_nodes: Set[int] = set()
        evidence_list: List[str] = []

        root_dev_id: Optional[int] = None
        root_dev_name = "Core Infrastructure"
        root_cause_type = "Normal Network Operations"

        # 1. Gather Severed Links from Link Monitor
        for fl in failed_links:
            u = fl["source_device_id"]
            v = fl["target_device_id"]
            severed_edges.add((u, v))
            severed_edges.add((v, u))
            d1_name = devices_by_id.get(u, {}).get("name", f"Dev-{u}")
            d2_name = devices_by_id.get(v, {}).get("name", f"Dev-{v}")
            evidence_list.append(f"Confirmed failed link between {d1_name} and {d2_name}: {fl.get('failure_reason')}")
            root_dev_id = u
            root_dev_name = d1_name
            root_cause_type = f"Link Failure ({d1_name} <-> {d2_name})"

        # 2. Gather Node / Interface Failures from Active Incidents
        for inc in active_faults:
            dev_id = inc["device_id"]
            d_name = inc.get("device_name", f"Dev-{dev_id}")
            f_type = inc["fault_type"]

            if f_type in ["Device Down", "Node Unreachable"]:
                failed_nodes.add(dev_id)
                evidence_list.append(f"Device {d_name} confirmed DOWN ({inc.get('description')})")
                if not root_dev_id:
                    root_dev_id = dev_id
                    root_dev_name = d_name
                    root_cause_type = f"Device Failure ({d_name})"

            elif f_type == "Interface Down":
                # Find connected links to this interface
                iface_desc = inc.get("description", "")
                evidence_list.append(f"Interface down on {d_name}: {iface_desc}")
                for (u, v), edge in edges.items():
                    if u == dev_id:
                        severed_edges.add((u, v))
                        severed_edges.add((v, u))
                if not root_dev_id:
                    root_dev_id = dev_id
                    root_dev_name = d_name
                    root_cause_type = f"Interface Outage on {d_name}"

        # 3. Compute Isolated / Downstream Nodes
        isolated_nodes = self.find_isolated_nodes(severed_edges, failed_nodes, core_ids, adj, all_nodes)

        # 4. Distinguish Confirmed Failures vs Suspected Impact
        affected_devices_list = []
        confirmed_down_count = 0
        suspected_count = 0
        affected_subnets = set()
        affected_interfaces = set()

        for node_id in isolated_nodes:
            dev = devices_by_id.get(node_id)
            if not dev:
                continue

            # Check if this node is confirmed down (active incident or status == 'offline')
            is_confirmed_down = (node_id in failed_nodes) or (dev.get("status") == "offline") or any(inc["device_id"] == node_id for inc in active_faults)

            if is_confirmed_down:
                confirmed_down_count += 1
                status_label = "Confirmed Offline"
                impact_reason = "Device directly unreachable or administratively disabled"
            else:
                suspected_count += 1
                status_label = "Suspected Impact"
                impact_reason = f"Downstream dependency on upstream outage ({root_dev_name}); path to core gateway severed"

            ip = dev.get("ip_address", "")
            if ip and "." in ip:
                affected_subnets.add(f"{ip.rsplit('.', 1)[0]}.0/24")

            affected_devices_list.append({
                "id": node_id,
                "name": dev["name"],
                "ip_address": ip,
                "device_type": dev.get("device_type", "Unknown"),
                "status": status_label,
                "is_confirmed": is_confirmed_down,
                "impact_reason": impact_reason
            })

        # 5. Gather Affected Links
        affected_links_list = []
        for (u, v), edge in edges.items():
            if u < v:  # Count each edge once
                if u in isolated_nodes or v in isolated_nodes or (u, v) in severed_edges:
                    is_severed = (u, v) in severed_edges
                    affected_links_list.append({
                        "link_id": edge["link_id"],
                        "source": edge["source_name"],
                        "source_port": edge["source_port"],
                        "target": edge["target_name"],
                        "target_port": edge["target_port_label"],
                        "status": "Severed" if is_severed else "Isolated",
                        "is_severed": is_severed
                    })
                    affected_interfaces.add(f"{edge['source_name']} ({edge['source_port']})")
                    affected_interfaces.add(f"{edge['target_name']} ({edge['target_port_label']})")

        # 6. Determine Impact Severity
        total_affected = len(affected_devices_list)
        total_devs = len(devices_by_id)
        if total_affected == 0:
            severity = "LOW"
            if not evidence_list:
                evidence_list.append("All network devices and topology links are currently operational.")
        elif total_affected >= (total_devs * 0.5) or len(affected_subnets) > 1 or (root_dev_id in core_ids):
            severity = "CRITICAL"
        elif total_affected >= 2 or len(affected_subnets) == 1:
            severity = "HIGH"
        else:
            severity = "MEDIUM"

        # 7. Record Report in Database
        report_id = database.record_impact_report(
            incident_id=active_faults[0]["id"] if active_faults else None,
            root_device_id=root_dev_id,
            root_device_name=root_dev_name,
            root_cause=root_cause_type,
            impact_severity=severity,
            affected_devices=json.dumps(affected_devices_list),
            affected_links=json.dumps(affected_links_list),
            affected_interfaces=json.dumps(sorted(list(affected_interfaces))),
            affected_subnets=json.dumps(sorted(list(affected_subnets))),
            total_affected_count=total_affected,
            confirmed_down_count=confirmed_down_count,
            suspected_count=suspected_count,
            evidence=json.dumps(evidence_list)
        )

        return {
            "report_id": report_id,
            "root_device_id": root_dev_id,
            "root_device_name": root_dev_name,
            "root_cause": root_cause_type,
            "impact_severity": severity,
            "total_affected_count": total_affected,
            "confirmed_down_count": confirmed_down_count,
            "suspected_count": suspected_count,
            "affected_subnets": sorted(list(affected_subnets)),
            "affected_devices": affected_devices_list,
            "affected_links": affected_links_list,
            "affected_interfaces": sorted(list(affected_interfaces)),
            "evidence": evidence_list,
            "created_at": datetime.now().isoformat()
        }


# Global singleton
impact_analyzer = NetworkImpactAnalyzer()
