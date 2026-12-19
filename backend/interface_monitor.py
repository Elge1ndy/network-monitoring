"""
Interface Monitoring Engine (Feature 1)
Retrieves genuine interface status, IP addresses, error counters, and states
from Cisco IOS and VPCS devices. Detects UP/DOWN transitions, automatically generates
and resolves incidents, and stores historical states.
"""

import re
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from cli_manager import cli_manager

logger = logging.getLogger("interface_monitor")

def parse_cisco_ip_int_brief(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses Cisco 'show ip interface brief' output.
    Example line:
    FastEthernet0/0            192.168.10.1    YES NVRAM  up                    up
    FastEthernet0/1            unassigned      YES NVRAM  administratively down down
    """
    interfaces = []
    lines = raw_text.splitlines()
    for line in lines:
        line_clean = line.strip()
        if not line_clean or line_clean.lower().startswith("interface") or "---" in line_clean:
            continue

        # Regex matching: Interface IP-Address OK? Method Status Protocol
        # Handles "administratively down" as two words
        match = re.match(
            r"^([A-Za-z0-9\/\.\-]+)\s+([\d\.]+|unassigned)\s+(\w+)\s+(\S+)\s+(administratively down|down|up)\s+(down|up)",
            line_clean,
            re.IGNORECASE
        )
        if match:
            iface_name = match.group(1)
            ip_addr = match.group(2) if match.group(2).lower() != "unassigned" else ""
            admin_status = match.group(5).lower()
            oper_status = match.group(6).lower()

            interfaces.append({
                "interface_name": iface_name,
                "ip_address": ip_addr,
                "admin_status": admin_status,
                "oper_status": oper_status,
                "speed": "100Mbps" if "fast" in iface_name.lower() or "fa" in iface_name.lower() else ("1000Mbps" if "gi" in iface_name.lower() else "auto"),
                "duplex": "auto",
                "in_errors": 0,
                "out_errors": 0,
                "in_octets": 0,
                "out_octets": 0,
                "description": ""
            })
    return interfaces

def parse_cisco_interfaces_counters(raw_text: str) -> Dict[str, Dict[str, Any]]:
    """
    Parses error counters, duplex, speed, and byte counters from Cisco 'show interfaces'.
    """
    results: Dict[str, Dict[str, Any]] = {}
    current_iface: Optional[str] = None

    for line in raw_text.splitlines():
        line_clean = line.strip()
        # Look for interface header e.g. "FastEthernet0/0 is up..."
        header_match = re.match(r"^([A-Za-z0-9\/\.\-]+)\s+is\s+(administratively down|down|up)", line_clean, re.IGNORECASE)
        if header_match:
            current_iface = header_match.group(1)
            results[current_iface] = {
                "in_errors": 0,
                "out_errors": 0,
                "in_octets": 0,
                "out_octets": 0,
                "in_packets": 0,
                "out_packets": 0,
                "in_discards": 0,
                "out_discards": 0,
                "mtu": 1500,
                "vlan": re.search(r"vlan(\d+)", current_iface, re.IGNORECASE).group(1) if re.search(r"vlan(\d+)", current_iface, re.IGNORECASE) else "",
                "duplex": "auto",
                "speed": "auto",
                "description": "",
                "mac_address": ""
            }
            continue

        if not current_iface or current_iface not in results:
            continue

        data = results[current_iface]

        # MTU: "MTU 1500 bytes"
        mtu_match = re.search(r"MTU\s+(\d+)\s+bytes", line_clean, re.IGNORECASE)
        if mtu_match:
            data["mtu"] = int(mtu_match.group(1))

        # MAC Address: "Hardware is Gt96k FE, address is c201.0e01.0000"
        mac_match = re.search(r"address is ([0-9a-fA-F\.]+)", line_clean)
        if mac_match and not data["mac_address"]:
            data["mac_address"] = mac_match.group(1)

        # Description: "Description: Link to Core"
        desc_match = re.search(r"Description:\s*(.*)$", line_clean, re.IGNORECASE)
        if desc_match:
            data["description"] = desc_match.group(1).strip()

        # Duplex and Speed: "Half-duplex, 10Mb/s, 100BaseTX/FX" or "Full-duplex, 100Mb/s"
        duplex_match = re.search(r"([A-Za-z\-]+-duplex),\s*([0-9A-Za-z\/]+)", line_clean, re.IGNORECASE)
        if duplex_match:
            data["duplex"] = duplex_match.group(1).lower()
            data["speed"] = duplex_match.group(2)

        # In octets & packets: "5 packets input, 1813 bytes"
        in_match = re.search(r"(\d+)\s+packets input,\s+(\d+)\s+bytes", line_clean, re.IGNORECASE)
        if in_match:
            data["in_packets"] = int(in_match.group(1))
            data["in_octets"] = int(in_match.group(2))

        # Out octets & packets: "22 packets output, 2815 bytes"
        out_match = re.search(r"(\d+)\s+packets output,\s+(\d+)\s+bytes", line_clean, re.IGNORECASE)
        if out_match:
            data["out_packets"] = int(out_match.group(1))
            data["out_octets"] = int(out_match.group(2))

        # Input errors: "0 input errors, 0 CRC, 0 frame"
        in_err_match = re.search(r"(\d+)\s+input errors", line_clean, re.IGNORECASE)
        if in_err_match:
            data["in_errors"] = int(in_err_match.group(1))

        # Output errors: "0 output errors, 0 collisions"
        out_err_match = re.search(r"(\d+)\s+output errors", line_clean, re.IGNORECASE)
        if out_err_match:
            data["out_errors"] = int(out_err_match.group(1))

        # Output drops: "Total output drops: 0"
        out_drop_match = re.search(r"Total output drops:\s*(\d+)", line_clean, re.IGNORECASE)
        if out_drop_match:
            data["out_discards"] = int(out_drop_match.group(1))

        # Input drops: "0 drops" or "size/max/drops/flushes"
        in_drop_match = re.search(r"\d+/\d+/(\d+)/\d+\s+\(size/max/drops/flushes\)", line_clean, re.IGNORECASE)
        if in_drop_match:
            data["in_discards"] = int(in_drop_match.group(1))

    return results

class InterfaceMonitor:
    """Core monitor for network interfaces across all active network nodes."""

    @staticmethod
    def poll_device_interfaces(device: Dict[str, Any], include_counters: bool = True) -> List[Dict[str, Any]]:
        dev_id = device["id"]
        dev_name = device["name"]
        dev_type = (device.get("device_type") or "").lower()
        dev_status = device.get("status", "unknown")
        power_state = device.get("power_state", "started")

        conn = database.get_device_connection(dev_id)
        platform = (conn.get("platform") if conn else "generic").lower()
        interfaces: List[Dict[str, Any]] = []

        if "cisco" in platform or "ios" in platform or "router" in dev_type or "switch" in dev_type:
            # Genuine Cisco IOS Device
            # 1. show ip interface brief
            res_brief = cli_manager.execute_command(dev_id, "show ip interface brief", priority="background")
            if res_brief.get("success") and res_brief.get("output"):
                interfaces = parse_cisco_ip_int_brief(res_brief["output"])

            # 2. Filtered interface counters (avoids 23KB+ full dump stalls on 19-port switches)
            if interfaces and include_counters:
                try:
                    res_counters = cli_manager.execute_command(
                        dev_id,
                        "show interfaces | include line|MTU|duplex|packets|errors|queue|Desc|Hardware",
                        priority="background"
                    )
                    if res_counters.get("success") and res_counters.get("output"):
                        detailed = parse_cisco_interfaces_counters(res_counters["output"])
                        for iface in interfaces:
                            name = iface["interface_name"]
                            if name in detailed:
                                iface.update(detailed[name])
                            else:
                                # Try case-insensitive matching
                                for d_name, d_val in detailed.items():
                                    if d_name.lower() == name.lower():
                                        iface.update(d_val)
                                        break
                except Exception as e:
                    logger.debug(f"Counter parse note for {dev_name}: {e}")

        elif "pc" in dev_type or "vpcs" in platform:
            # VPCS Node (VPCS does not report physical duplex/speed/byte counters)
            is_up = (dev_status == "online" and power_state != "stopped")
            interfaces.append({
                "interface_name": "Ethernet0",
                "ip_address": device.get("ip_address", ""),
                "mac_address": "",
                "admin_status": "up" if is_up else "down",
                "oper_status": "up" if is_up else "down",
                "description": f"VPCS Virtual Host {dev_name}",
                "speed": "auto",
                "duplex": "auto",
                "in_errors": 0,
                "out_errors": 0,
                "in_octets": 0,
                "out_octets": 0
            })

        # Process each interface, update database, and handle transitions/incidents
        updated_records = []
        for iface in interfaces:
            in_oct = iface.get("in_octets", 0)
            out_oct = iface.get("out_octets", 0)
            in_pkts = iface.get("in_packets", 0)
            out_pkts = iface.get("out_packets", 0)
            in_err = iface.get("in_errors", 0)
            out_err = iface.get("out_errors", 0)
            in_disc = iface.get("in_discards", 0)
            out_disc = iface.get("out_discards", 0)
            mtu_val = iface.get("mtu", 1500)
            vlan_val = iface.get("vlan", "")

            res = database.upsert_device_interface(
                device_id=dev_id,
                interface_name=iface["interface_name"],
                ip_address=iface.get("ip_address", ""),
                mac_address=iface.get("mac_address", ""),
                admin_status=iface["admin_status"],
                oper_status=iface["oper_status"],
                description=iface.get("description", ""),
                speed=iface.get("speed", "auto"),
                duplex=iface.get("duplex", "auto"),
                in_octets=in_oct,
                out_octets=out_oct,
                in_errors=in_err,
                out_errors=out_err,
                vlan=vlan_val,
                mtu=mtu_val,
                in_packets=in_pkts,
                out_packets=out_pkts,
                in_discards=in_disc,
                out_discards=out_disc
            )

            # Record periodic traffic metric sample for charting
            try:
                # Calculate simple rate based on octets
                in_rate = round(in_oct * 8.0 / 1024.0 / 300.0, 2) if in_oct > 0 else 0.0
                out_rate = round(out_oct * 8.0 / 1024.0 / 300.0, 2) if out_oct > 0 else 0.0
                database.record_interface_traffic_metric(
                    device_id=dev_id,
                    interface_name=iface["interface_name"],
                    in_octets=in_oct,
                    out_octets=out_oct,
                    in_packets=in_pkts,
                    out_packets=out_pkts,
                    in_errors=in_err,
                    out_errors=out_err,
                    in_discards=in_disc,
                    out_discards=out_disc,
                    in_rate_kbps=in_rate,
                    out_rate_kbps=out_rate
                )
            except Exception as e:
                logger.debug(f"Metric record note: {e}")

            # Check for transition
            if res["status_changed"]:
                prev_oper = res["prev_oper"]
                curr_oper = res["curr_oper"]
                prev_admin = res["prev_admin"]
                curr_admin = res["curr_admin"]
                
                details_str = f"Transition: {prev_oper}/{prev_admin} -> {curr_oper}/{curr_admin}"
                database.record_interface_history(
                    device_id=dev_id,
                    interface_name=iface["interface_name"],
                    oper_status=curr_oper,
                    admin_status=curr_admin,
                    details=details_str
                )

                # Check for flapping (multiple transitions)
                try:
                    recent_hist = database.get_interface_history(dev_id, limit=8)
                    recent_iface_trans = [h for h in recent_hist if h.get("interface_name") == iface["interface_name"]]
                    if len(recent_iface_trans) >= 4:
                        flap_desc = f"Interface {iface['interface_name']} on {dev_name} is flapping ({len(recent_iface_trans)} transitions recently)."
                        active_flap = database.get_active_incident(dev_id, "Interface Flapping")
                        if not active_flap:
                            database.create_fault_incident(
                                device_id=dev_id,
                                device_name=dev_name,
                                ip_address=device.get("ip_address", ""),
                                fault_type="Interface Flapping",
                                severity="Warning",
                                description=flap_desc
                            )
                except Exception as e:
                    logger.debug(f"Flap check note: {e}")

                # Incident management:
                # If transitioned to DOWN or ADMINISTRATIVELY DOWN
                if curr_oper == "down" or "down" in curr_admin:
                    severity = "Critical" if curr_oper == "down" and curr_admin == "up" else "Warning"
                    desc = f"Interface {iface['interface_name']} on {dev_name} ({device.get('ip_address')}) went {curr_oper.upper()} (Admin: {curr_admin.upper()})."
                    
                    active_int_inc = database.get_active_incident(dev_id, "Interface Down")
                    if not active_int_inc:
                        database.create_fault_incident(
                            device_id=dev_id,
                            device_name=dev_name,
                            ip_address=device.get("ip_address", ""),
                            fault_type="Interface Down",
                            severity=severity,
                            description=desc
                        )
                        logger.warning(f"[INTERFACE MONITOR] {desc}")

                # If recovered to UP / UP
                elif curr_oper == "up" and curr_admin == "up":
                    # Auto-resolve existing Interface Down incident
                    active_int_inc = database.get_active_incident(dev_id, "Interface Down")
                    if active_int_inc:
                        database.resolve_fault_incident(active_int_inc["id"], recovery_note="Interface recovered to UP state")
                        logger.info(f"[INTERFACE MONITOR] Interface {iface['interface_name']} on {dev_name} recovered to UP.")

            updated_records.append(iface)

        return updated_records

    @classmethod
    def poll_all_interfaces(cls, include_counters: bool = True) -> Dict[str, Any]:
        """Poll all active devices across the network and refresh interface states."""
        devices = database.get_all_devices()
        total_interfaces = 0
        device_results = {}

        for dev in devices:
            if not dev.get("is_monitored", 1):
                continue
            try:
                ifaces = cls.poll_device_interfaces(dev, include_counters=include_counters)
                total_interfaces += len(ifaces)
                device_results[dev["name"]] = ifaces
            except Exception as e:
                logger.error(f"Error polling interfaces for {dev['name']}: {e}")

        return {
            "status": "success",
            "total_devices_polled": len(device_results),
            "total_interfaces": total_interfaces,
            "timestamp": datetime.now().isoformat()
        }

interface_monitor = InterfaceMonitor()
