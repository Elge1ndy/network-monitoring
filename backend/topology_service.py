"""
Topology Management & Packet Simulation Service (topology_service.py)
Builds the live network graph from SQLite/GNS3, computes shortest operational paths,
and simulates hop-by-hop PDU packet tracing between any two devices.
"""

from collections import deque, defaultdict
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

import database


class TopologyService:
    """Manages network topology graph, path computation, and PDU packet trace simulation."""

    def build_graph(self) -> Dict[str, Any]:
        """Build full adjacency graph with device health and link statuses."""
        devices = database.get_all_devices()
        links = database.get_all_topology_links()
        link_statuses = database.get_all_link_statuses()

        devices_by_id = {d["id"]: d for d in devices}
        ls_by_link_id = {ls.get("topology_link_id"): ls for ls in link_statuses if ls.get("topology_link_id")}
        ls_by_pair = {}
        for ls in link_statuses:
            pair = tuple(sorted([ls["source_device_id"], ls["target_device_id"]]))
            ls_by_pair[pair] = ls

        adj: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        enriched_links = []

        for l in links:
            u = l["source_device_id"]
            v = l["target_device_id"]
            if u not in devices_by_id or v not in devices_by_id:
                continue
            pair = tuple(sorted([u, v]))
            ls = ls_by_link_id.get(l["id"]) or ls_by_pair.get(pair) or {}
            status = ls.get("status", "active")
            reason = ls.get("failure_reason", "")

            edge = {
                "link_id": l["id"],
                "source_device_id": u,
                "target_device_id": v,
                "source_name": devices_by_id[u]["name"],
                "target_name": devices_by_id[v]["name"],
                "source_port": l.get("source_port_label") or "Port",
                "target_port": l.get("target_port_label") or "Port",
                "status": status,
                "failure_reason": reason
            }
            enriched_links.append(edge)

            adj[u].append({
                "neighbor_id": v,
                "egress_port": edge["source_port"],
                "ingress_port": edge["target_port"],
                "link_id": l["id"],
                "status": status,
                "failure_reason": reason
            })
            adj[v].append({
                "neighbor_id": u,
                "egress_port": edge["target_port"],
                "ingress_port": edge["source_port"],
                "link_id": l["id"],
                "status": status,
                "failure_reason": reason
            })

        return {
            "devices_by_id": devices_by_id,
            "adj": adj,
            "links": enriched_links
        }

    def trace_pdu(
        self,
        source_device_id: int,
        target_device_id: int,
        protocol: str = "ICMP"
    ) -> Dict[str, Any]:
        """
        Simulate hop-by-hop PDU packet forwarding from source_device_id to target_device_id.
        - Finds shortest physical path via BFS.
        - Evaluates every hop's device status and link status.
        - Identifies exact drop point and root reason if delivery fails.
        """
        graph = self.build_graph()
        devices_by_id = graph["devices_by_id"]
        adj = graph["adj"]

        if source_device_id not in devices_by_id or target_device_id not in devices_by_id:
            return {"success": False, "delivered": False, "error": "Source or target device not found."}

        src_dev = devices_by_id[source_device_id]
        dst_dev = devices_by_id[target_device_id]

        if source_device_id == target_device_id:
            return {
                "success": True,
                "delivered": True,
                "protocol": protocol,
                "source": src_dev["name"],
                "target": dst_dev["name"],
                "hop_count": 0,
                "hops": [{
                    "hop": 1,
                    "device_id": src_dev["id"],
                    "device_name": src_dev["name"],
                    "ip_address": src_dev["ip_address"],
                    "action": "Local Loopback Delivery",
                    "status": "ok"
                }],
                "summary": f"{protocol} PDU delivered locally on {src_dev['name']}."
            }

        # BFS to find shortest path (preferring active links, falling back to physical path to show where drop occurs)
        def bfs(only_active: bool) -> Optional[List[Tuple[int, Optional[Dict[str, Any]]]]]:
            queue = deque([(source_device_id, [(source_device_id, None)])])
            visited = {source_device_id}
            while queue:
                curr, path = queue.popleft()
                for edge in adj.get(curr, []):
                    nxt = edge["neighbor_id"]
                    if nxt in visited:
                        continue
                    if only_active and edge["status"] == "failed":
                        continue
                    new_path = path + [(nxt, edge)]
                    if nxt == target_device_id:
                        return new_path
                    visited.add(nxt)
                    queue.append((nxt, new_path))
            return None

        path = bfs(only_active=True) or bfs(only_active=False)
        if not path:
            return {
                "success": True,
                "delivered": False,
                "protocol": protocol,
                "source": src_dev["name"],
                "target": dst_dev["name"],
                "hop_count": 0,
                "hops": [],
                "drop_reason": f"No physical topology path exists between {src_dev['name']} and {dst_dev['name']}.",
                "summary": f"PDU dropped: no route/link path between {src_dev['name']} and {dst_dev['name']}."
            }

        hops = []
        delivered = True
        drop_reason = None

        for idx, (dev_id, incoming_edge) in enumerate(path, start=1):
            dev = devices_by_id[dev_id]
            dev_type = (dev.get("device_type") or "").lower()
            dev_status = (dev.get("status") or "unknown").lower()

            if incoming_edge and incoming_edge["status"] == "failed":
                delivered = False
                drop_reason = f"Link failed on {incoming_edge['egress_port']} -> {dev['name']} ({incoming_edge['ingress_port']}): {incoming_edge.get('failure_reason') or 'Link DOWN'}"
                hops.append({
                    "hop": idx,
                    "device_id": dev_id,
                    "device_name": dev["name"],
                    "ip_address": dev["ip_address"],
                    "ingress_port": incoming_edge["ingress_port"],
                    "egress_port": None,
                    "action": "PDU DROPPED (Link Failure)",
                    "status": "dropped",
                    "details": drop_reason
                })
                break

            if dev_status == "offline" and idx > 1:
                delivered = False
                drop_reason = f"Device {dev['name']} ({dev['ip_address']}) is OFFLINE."
                hops.append({
                    "hop": idx,
                    "device_id": dev_id,
                    "device_name": dev["name"],
                    "ip_address": dev["ip_address"],
                    "ingress_port": incoming_edge["ingress_port"] if incoming_edge else None,
                    "egress_port": None,
                    "action": "PDU DROPPED (Device Offline)",
                    "status": "dropped",
                    "details": drop_reason
                })
                break

            next_edge = path[idx][1] if idx < len(path) else None
            if idx == 1:
                action = f"Originate {protocol} PDU ({src_dev['ip_address']} -> {dst_dev['ip_address']})"
            elif idx == len(path):
                action = f"Deliver {protocol} PDU to destination {dst_dev['name']}"
            elif "switch" in dev_type:
                action = "L2 Ethernet Frame Switching"
            else:
                action = "L3 IP Packet Routing"

            hops.append({
                "hop": idx,
                "device_id": dev_id,
                "device_name": dev["name"],
                "ip_address": dev["ip_address"],
                "ingress_port": incoming_edge["ingress_port"] if incoming_edge else None,
                "egress_port": next_edge["egress_port"] if next_edge else None,
                "action": action,
                "status": "ok",
                "details": f"Forwarded via {next_edge['egress_port']}" if next_edge else "Destination reached"
            })

        return {
            "success": True,
            "delivered": delivered,
            "protocol": protocol,
            "source": src_dev["name"],
            "target": dst_dev["name"],
            "hop_count": len(hops),
            "hops": hops,
            "drop_reason": drop_reason,
            "summary": (
                f"{protocol} PDU successfully delivered from {src_dev['name']} to {dst_dev['name']} in {len(hops)} hop(s)."
                if delivered else
                f"{protocol} PDU dropped at hop {len(hops)}: {drop_reason}"
            ),
            "timestamp": datetime.now().isoformat()
        }


topology_service = TopologyService()
