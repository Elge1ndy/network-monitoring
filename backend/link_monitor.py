"""
Link Failure Detection Engine (Feature 2)
Detects physical and logical link failures using multi-source evidence:
actual GNS3 topology, local interface states, remote interface states,
and device power states. Generates and resolves link failure incidents automatically.
"""

import logging
from typing import Dict, Any, List, Optional

import database
from gns3_client import GNS3Client

logger = logging.getLogger("link_monitor")

class LinkMonitor:
    """Monitors inter-device links and detects connectivity breakdowns."""

    def __init__(self):
        self.gns3_client = GNS3Client()

    def get_interface_state(self, device_id: int, port_hint: str) -> Optional[Dict[str, Any]]:
        """Look up interface state for a device matching port name or hint."""
        ifaces = database.get_device_interfaces(device_id=device_id)
        if not ifaces:
            return None

        # Clean hint (e.g., '0/0', 'Fa0/0', 'f1/0', 'e0')
        hint_clean = port_hint.strip().lower()
        if not hint_clean:
            # Return first operational interface if only one exists (e.g. VPCS Ethernet0)
            if len(ifaces) == 1:
                return ifaces[0]
            return None

        for iface in ifaces:
            name = iface["interface_name"].lower()
            if hint_clean in name or name.endswith(hint_clean):
                return iface

        # Exact port matching for common abbreviations
        for iface in ifaces:
            name = iface["interface_name"].lower()
            # FastEthernet0/0 vs 0/0
            digits_name = "".join(c for c in name if c.isdigit() or c == "/")
            digits_hint = "".join(c for c in hint_clean if c.isdigit() or c == "/")
            if digits_name and digits_hint and digits_name == digits_hint:
                return iface

        return ifaces[0] if len(ifaces) == 1 else None

    def evaluate_link(self, link: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate single topology link health using multi-source evidence:
        - Source interface state
        - Target interface state
        - Device power states
        - GNS3 link availability
        """
        link_id = link["id"]
        src_id = link["source_device_id"]
        dst_id = link["target_device_id"]
        src_name = link.get("src_name", f"Device-{src_id}")
        dst_name = link.get("dst_name", f"Device-{dst_id}")

        src_dev = database.get_device_by_id(src_id)
        dst_dev = database.get_device_by_id(dst_id)

        # GNS3 topology sync is authoritative about a deliberately removed cable.
        # Keep that failed state until a later sync confirms the cable is back;
        # otherwise an interface poll with missing/stale data would clear the alert.
        if link.get("link_type") == "gns3" or link.get("gns3_link_id"):
            with database.get_db_connection() as conn:
                row = conn.execute(
                    "SELECT status, failure_reason FROM link_status WHERE topology_link_id = ? ORDER BY id DESC LIMIT 1;",
                    (link_id,),
                ).fetchone()
            if row and row["status"] == "failed" and str(row["failure_reason"] or "").startswith("GNS3 cable was removed"):
                return {
                    "link_id": link_id,
                    "source_device": src_name,
                    "source_interface": link.get("source_port_label") or "Port",
                    "target_device": dst_name,
                    "target_interface": link.get("target_port_label") or "Port",
                    "status": "failed",
                    "failure_reason": row["failure_reason"],
                    "evidence": ["GNS3 topology confirms that the cable is absent."],
                }

        if any((d or {}).get("power_state") == "stopped" for d in (src_dev, dst_dev)):
            reason = "Endpoint node stopped; cable health cannot be verified."
            database.upsert_link_status(
                topology_link_id=link_id,
                source_device_id=src_id,
                source_interface=link.get("source_port_label") or "Port",
                target_device_id=dst_id,
                target_interface=link.get("target_port_label") or "Port",
                status="unknown",
                failure_reason=reason,
            )
            return {
                "link_id": link_id,
                "source_device": src_name,
                "source_interface": link.get("source_port_label") or "Port",
                "target_device": dst_name,
                "target_interface": link.get("target_port_label") or "Port",
                "status": "unknown",
                "failure_reason": reason,
                "evidence": [reason],
            }

        src_port_hint = link.get("source_port_label") or link.get("label", "").split("<->")[0].strip()
        dst_port_hint = link.get("target_port_label") or (link.get("label", "").split("<->")[1].strip() if "<->" in link.get("label", "") else "")

        src_iface = self.get_interface_state(src_id, src_port_hint)
        dst_iface = self.get_interface_state(dst_id, dst_port_hint)

        src_iface_name = src_iface["interface_name"] if src_iface else (src_port_hint or "Port")
        dst_iface_name = dst_iface["interface_name"] if dst_iface else (dst_port_hint or "Port")

        # Multi-factor failure analysis
        evidence = []
        is_failed = False
        failure_reasons = []

        # 1. Source Interface Oper & Admin Status
        src_up = False
        if src_iface:
            src_oper = (src_iface.get("oper_status") or "down").lower()
            src_admin = (src_iface.get("admin_status") or "down").lower()
            if src_oper == "down" or "down" in src_admin:
                is_failed = True
                msg = f"{src_name} ({src_iface_name}) is {src_oper.upper()} (Admin: {src_admin.upper()})"
                failure_reasons.append(msg)
                evidence.append(msg)
            else:
                src_up = True
                evidence.append(f"{src_name} ({src_iface_name}) is UP/UP")
        else:
            evidence.append(f"{src_name} interface telemetry pending")

        # 2. Target Interface Oper & Admin Status
        dst_up = False
        if dst_iface:
            dst_oper = (dst_iface.get("oper_status") or "down").lower()
            dst_admin = (dst_iface.get("admin_status") or "down").lower()
            if dst_oper == "down" or "down" in dst_admin:
                is_failed = True
                msg = f"{dst_name} ({dst_iface_name}) is {dst_oper.upper()} (Admin: {dst_admin.upper()})"
                failure_reasons.append(msg)
                evidence.append(msg)
            else:
                dst_up = True
                evidence.append(f"{dst_name} ({dst_iface_name}) is UP/UP")
        else:
            evidence.append(f"{dst_name} interface telemetry pending")

        # 3. Overall link decision:
        # If both interfaces are verified UP/UP, link is active!
        if src_up and dst_up:
            is_failed = False
            failure_reasons.clear()
        elif not src_iface and not dst_iface:
            # If neither interface responded, check device reachability
            src_dev = database.get_device_by_id(src_id)
            dst_dev = database.get_device_by_id(dst_id)
            if (src_dev and src_dev.get("status") == "offline") or (dst_dev and dst_dev.get("status") == "offline"):
                is_failed = True
                failure_reasons.append("Endpoint device offline")

        status_str = "failed" if is_failed else "active"
        reason_str = "; ".join(failure_reasons) if failure_reasons else "Link operating normally"

        # Update link_status table
        database.upsert_link_status(
            topology_link_id=link_id,
            source_device_id=src_id,
            source_interface=src_iface_name,
            target_device_id=dst_id,
            target_interface=dst_iface_name,
            status=status_str,
            failure_reason=reason_str
        )

        incident_desc = f"Link failure detected between {src_name} ({src_iface_name}) and {dst_name} ({dst_iface_name}). Reason: {reason_str}."

        if is_failed:
            # Generate incident for link failure
            active_link_inc = database.get_active_incident(src_id, "Link Failure")
            if not active_link_inc:
                database.create_fault_incident(
                    device_id=src_id,
                    device_name=f"{src_name} <-> {dst_name}",
                    ip_address=src_dev.get("ip_address", "0.0.0.0") if src_dev else "0.0.0.0",
                    fault_type="Link Failure",
                    severity="Critical",
                    description=incident_desc
                )
                logger.warning(f"[LINK MONITOR] {incident_desc}")
        else:
            # Auto-resolve link incident if active
            active_link_inc = database.get_active_incident(src_id, "Link Failure")
            if active_link_inc:
                database.resolve_fault_incident(active_link_inc["id"], recovery_note="Link recovered to active state")

        return {
            "link_id": link_id,
            "source_device": src_name,
            "source_interface": src_iface_name,
            "target_device": dst_name,
            "target_interface": dst_iface_name,
            "status": status_str,
            "failure_reason": reason_str,
            "evidence": evidence
        }

    def evaluate_all_links(self) -> List[Dict[str, Any]]:
        """Evaluate all links in the topology."""
        with database.get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT tl.*, d1.name as src_name, d2.name as dst_name
                FROM topology_links tl
                JOIN devices d1 ON tl.source_device_id = d1.id
                JOIN devices d2 ON tl.target_device_id = d2.id;
            """)
            links = [dict(r) for r in cursor.fetchall()]

        results = []
        for l in links:
            try:
                res = self.evaluate_link(l)
                results.append(res)
            except Exception as e:
                logger.error(f"Error evaluating link {l.get('id')}: {e}")

        return results

link_monitor = LinkMonitor()
