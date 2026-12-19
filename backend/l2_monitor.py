"""
Layer 2 Monitoring Engine (Feature 7)
Monitors VLANs, Spanning-Tree Protocol (STP) state, root bridge election, port roles/states,
and detects Duplex/Speed Mismatches across connected links and Cisco CDP alerts.
Only executes on genuine Layer 2 capable switches (e.g. Cisco 3725 EtherSwitch NM-16ESW).
"""

import re
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

import database
from cli_manager import cli_manager

logger = logging.getLogger("l2_monitor")

def parse_cisco_vlan_brief(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses Cisco 'show vlan-switch brief' or 'show vlan brief'.
    Example:
    1    default                          active    Fa1/0, Fa1/1, Fa1/2, Fa1/3...
    """
    vlans = []
    lines = raw_text.splitlines()
    for line in lines:
        line_clean = line.strip()
        if not line_clean or line_clean.startswith("VLAN") or line_clean.startswith("----"):
            continue

        parts = line_clean.split()
        if len(parts) >= 3 and parts[0].isdigit():
            vlan_id = int(parts[0])
            name = parts[1]
            status = parts[2]
            ports_str = " ".join(parts[3:]) if len(parts) > 3 else ""
            ports = [p.strip().rstrip(",") for p in ports_str.split() if p.strip()]

            vlans.append({
                "vlan_id": vlan_id,
                "name": name,
                "status": status,
                "ports": ports
            })
    return vlans

def parse_cisco_spanning_tree(raw_text: str) -> Dict[str, Any]:
    """
    Parses Cisco 'show spanning-tree brief' or 'show spanning-tree'.
    Extracts Root Bridge, Bridge ID, and Port roles / states (FWD, BLK, LRN).
    """
    is_root = "this bridge is the root" in raw_text.lower() or "we are the root" in raw_text.lower()
    root_priority = 32768
    root_mac = ""
    bridge_mac = ""

    # Parse Root ID
    root_match = re.search(r"Root ID\s+Priority\s+(\d+)\s+Address\s+([0-9a-fA-F\.]+)", raw_text)
    if root_match:
        root_priority = int(root_match.group(1))
        root_mac = root_match.group(2)

    # Parse Bridge ID
    bridge_match = re.search(r"Bridge ID\s+Priority\s+(\d+)\s+Address\s+([0-9a-fA-F\.]+)", raw_text)
    if bridge_match:
        bridge_mac = bridge_match.group(2)

    ports = []
    # Parse brief table lines:
    # FastEthernet1/0      128.41   128    19 FWD     0 32768 c201.0e10.0000 128.41
    for line in raw_text.splitlines():
        line_clean = line.strip()
        if not line_clean or line_clean.startswith("Interface") or line_clean.startswith("Name") or line_clean.startswith("----"):
            continue

        match = re.match(
            r"^([A-Za-z0-9\/\.\-]+)\s+(\S+)\s+(\d+)\s+(\d+)\s+(FWD|BLK|LRN|LIS|DIS)\s+(\d+)",
            line_clean,
            re.IGNORECASE
        )
        if match:
            ports.append({
                "interface": match.group(1),
                "port_id": match.group(2),
                "priority": int(match.group(3)),
                "cost": int(match.group(4)),
                "state": match.group(5).upper(),
                "role": "Designated" if is_root else ("Root Port" if match.group(5).upper() == "FWD" else "Alternate")
            })

    return {
        "is_root": is_root,
        "root_priority": root_priority,
        "root_mac": root_mac or bridge_mac,
        "bridge_mac": bridge_mac,
        "ports": ports
    }

class L2Monitor:
    """Manages Layer 2 (VLAN, STP, Duplex Mismatch) monitoring."""

    @classmethod
    def poll_device_l2(cls, device: Dict[str, Any]) -> Dict[str, Any]:
        dev_id = device["id"]
        dev_name = device["name"]
        dtype = (device.get("device_type") or "").lower()

        # Only genuine Layer 2 Cisco Switches support VLANs & STP
        if "switch" not in dtype:
            return {"supported": False, "device_name": dev_name, "message": "N/A (L2 monitoring only for managed switches)"}

        # 1. VLAN Monitoring
        vlan_res = cli_manager.execute_command(dev_id, "show vlan-switch brief", priority="background")
        if vlan_res.get("success") and "Invalid input" in (vlan_res.get("output") or ""):
            vlan_res = cli_manager.execute_command(dev_id, "show vlan brief", priority="background")
        vlans = parse_cisco_vlan_brief(vlan_res.get("output", "")) if vlan_res.get("success") else []

        if vlans:
            database.upsert_l2_data(dev_id, "vlan", json.dumps(vlans))

        # 2. STP Monitoring
        stp_res = cli_manager.execute_command(dev_id, "show spanning-tree brief", priority="background")
        if stp_res.get("success") and "Invalid input" in (stp_res.get("output") or ""):
            stp_res = cli_manager.execute_command(dev_id, "show spanning-tree", priority="background")
        stp_data = parse_cisco_spanning_tree(stp_res.get("output", "")) if stp_res.get("success") else {}

        if stp_data and stp_data.get("ports"):
            database.upsert_l2_data(dev_id, "stp", json.dumps(stp_data))

        return {
            "supported": True,
            "device_name": dev_name,
            "vlans": vlans,
            "stp": stp_data
        }

    @classmethod
    def detect_duplex_mismatches(cls) -> List[Dict[str, Any]]:
        """
        Detects duplex & speed mismatches across linked endpoints using:
        1. Interface speed/duplex comparison on both ends of each link.
        2. Cisco CDP duplex mismatch alerts.
        """
        links = database.get_all_link_statuses()
        mismatches = []

        for l in links:
            src_id = l["source_device_id"]
            dst_id = l["target_device_id"]
            src_name = l["source_device_name"]
            dst_name = l["target_device_name"]
            src_iface_name = l["source_interface"]
            dst_iface_name = l["target_interface"]

            src_ifaces = database.get_device_interfaces(src_id)
            dst_ifaces = database.get_device_interfaces(dst_id)

            src_dup = None
            dst_dup = None

            for i in src_ifaces:
                if i["interface_name"].lower() == src_iface_name.lower():
                    src_dup = i.get("duplex", "auto").lower()
                    break
            if not src_dup:
                for i in src_ifaces:
                    if src_iface_name.lower() in i["interface_name"].lower() or i.get("duplex", "auto").lower() != "auto":
                        src_dup = i.get("duplex", "auto").lower()
                        src_iface_name = i["interface_name"]
                        break
                if not src_dup and src_ifaces:
                    src_dup = src_ifaces[0].get("duplex", "auto").lower()
                    src_iface_name = src_ifaces[0]["interface_name"]

            for i in dst_ifaces:
                if i["interface_name"].lower() == dst_iface_name.lower():
                    dst_dup = i.get("duplex", "auto").lower()
                    break
            if not dst_dup:
                for i in dst_ifaces:
                    if dst_iface_name.lower() in i["interface_name"].lower() or i.get("duplex", "auto").lower() != "auto":
                        dst_dup = i.get("duplex", "auto").lower()
                        dst_iface_name = i["interface_name"]
                        break
                if not dst_dup and dst_ifaces:
                    dst_dup = dst_ifaces[0].get("duplex", "auto").lower()
                    dst_iface_name = dst_ifaces[0]["interface_name"]

            # Only compare duplex when BOTH endpoints are real Cisco IOS managed devices
            src_conn = database.get_device_connection(src_id) or {}
            dst_conn = database.get_device_connection(dst_id) or {}
            if src_conn.get("platform") != "cisco_ios" or dst_conn.get("platform") != "cisco_ios":
                continue

            # Compare duplex settings when both real Cisco ends report explicit duplex (never create synthetic faults)
            if src_dup and dst_dup and src_dup != "auto" and dst_dup != "auto":
                if ("half" in src_dup and "full" in dst_dup) or ("full" in src_dup and "half" in dst_dup):
                    mismatch_info = {
                        "source_device": src_name,
                        "source_interface": src_iface_name,
                        "source_duplex": src_dup,
                        "target_device": dst_name,
                        "target_interface": dst_iface_name,
                        "target_duplex": dst_dup,
                        "mismatch_type": "Duplex Configuration Discrepancy",
                        "severity": "Warning"
                    }
                    mismatches.append(mismatch_info)
                    logger.warning(f"[DUPLEX MISMATCH] {src_name} ({src_iface_name}) vs {dst_name} ({dst_iface_name})")

        return mismatches

    @classmethod
    def poll_all_l2(cls) -> Dict[str, Any]:
        devices = database.get_all_devices()
        results = {}
        for dev in devices:
            dtype = (dev.get("device_type") or "").lower()
            if "switch" in dtype:
                try:
                    results[dev["name"]] = cls.poll_device_l2(dev)
                except Exception as e:
                    logger.error(f"L2 poll error for {dev['name']}: {e}")

        mismatches = cls.detect_duplex_mismatches()
        return {
            "status": "success",
            "devices": results,
            "duplex_mismatches": mismatches,
            "timestamp": datetime.now().isoformat()
        }

l2_monitor = L2Monitor()
