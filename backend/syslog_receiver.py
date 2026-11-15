"""
Real Syslog and SNMP Trap Receiver Service (Feature 5)
Listens on genuine UDP sockets for standard Syslog (port 514 / 1514) and SNMP Traps (port 162 / 1162).
Parses Cisco IOS format messages (%FACILITY-SEVERITY-MNEMONIC), logs all events into the database,
and generates real-time incidents from critical network events.
"""

import re
import socket
import threading
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

import database

logger = logging.getLogger("syslog_receiver")

SEVERITY_NAMES = {
    0: "EMERGENCY",
    1: "ALERT",
    2: "CRITICAL",
    3: "ERROR",
    4: "WARNING",
    5: "NOTICE",
    6: "INFO",
    7: "DEBUG"
}

def parse_syslog_message(raw_msg: str) -> Dict[str, Any]:
    """
    Parses Cisco and RFC 3164 Syslog messages.
    Examples:
    <189>42: *Mar  1 00:00:10.719: %LINK-3-UPDOWN: Interface FastEthernet0/0, changed state to up
    *Mar  1 00:00:14.719: %CDP-4-DUPLEX_MISMATCH: duplex mismatch discovered on FastEthernet0/0...
    """
    facility = "LOCAL7"
    severity = "INFO"
    mnemonic = "LOG"
    text = raw_msg.strip()

    # Parse PRI tag <189>
    pri_match = re.match(r"^<(\d+)>(.*)", text)
    if pri_match:
        pri = int(pri_match.group(1))
        sev_num = pri % 8
        severity = SEVERITY_NAMES.get(sev_num, "INFO")
        text = pri_match.group(2).strip()

    # Parse Cisco %FACILITY-SEVERITY-MNEMONIC: message
    cisco_match = re.search(r"%([A-Z0-9_]+)-([0-7])-([A-Z0-9_]+):\s*(.*)$", text)
    if cisco_match:
        facility = cisco_match.group(1)
        sev_num = int(cisco_match.group(2))
        severity = SEVERITY_NAMES.get(sev_num, severity)
        mnemonic = cisco_match.group(3)
        message = cisco_match.group(4).strip()
    else:
        # Fallback split
        message = text

    return {
        "facility": facility,
        "severity": severity,
        "mnemonic": mnemonic,
        "message": message,
        "raw": raw_msg
    }

class SyslogReceiver:
    """UDP Syslog listener that processes real-time event logs from network devices."""

    def __init__(self, ports: Tuple[int, ...] = (514, 1514)):
        self.ports = ports
        self.running = False
        self._sockets: list[socket.socket] = []
        self._threads: list[threading.Thread] = []

    def start(self):
        if self.running:
            return
        self.running = True

        bound_any = False
        for p in self.ports:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("0.0.0.0", p))
                s.settimeout(1.0)
                self._sockets.append(s)
                t = threading.Thread(target=self._listen_loop, args=(s, p), daemon=True, name=f"SyslogListener-{p}")
                t.start()
                self._threads.append(t)
                bound_any = True
                logger.info(f"Syslog receiver listening on UDP port {p}")
            except Exception as e:
                logger.warning(f"Could not bind Syslog UDP port {p}: {e}")

        if not bound_any:
            logger.error("Syslog receiver failed to bind to any port.")

    def stop(self):
        self.running = False
        for s in self._sockets:
            try:
                s.close()
            except Exception:
                pass
        for t in self._threads:
            t.join(timeout=1.0)
        self._sockets.clear()
        self._threads.clear()
        logger.info("Syslog receiver stopped.")

    def _listen_loop(self, sock: socket.socket, port: int):
        devices = {d["ip_address"]: d for d in database.get_all_devices()}

        while self.running:
            try:
                data, addr = sock.recvfrom(4096)
                if not data:
                    continue

                client_ip = addr[0]
                raw_text = data.decode("utf-8", errors="ignore")
                parsed = parse_syslog_message(raw_text)

                # Match sender IP to device in DB
                matched_dev = devices.get(client_ip)
                if not matched_dev:
                    # Refresh device cache
                    devices = {d["ip_address"]: d for d in database.get_all_devices()}
                    matched_dev = devices.get(client_ip)

                dev_name = matched_dev["name"] if matched_dev else client_ip
                dev_id = matched_dev["id"] if matched_dev else None

                # Persist to syslog_messages table
                database.record_syslog_message(
                    source_ip=client_ip,
                    source_device_name=dev_name,
                    facility=parsed["facility"],
                    severity=parsed["severity"],
                    mnemonic=parsed["mnemonic"],
                    message=parsed["message"]
                )

                # Event-driven incident correlation
                msg_lower = parsed["message"].lower()
                mnemonic = parsed["mnemonic"].upper()

                if dev_id:
                    # 1. Interface State Changes (%LINK-3-UPDOWN or %LINEPROTO-5-UPDOWN)
                    if mnemonic in ("UPDOWN", "LINEPROTO_UPDOWN") or "changed state to" in msg_lower:
                        if "changed state to down" in msg_lower:
                            database.create_fault_incident(
                                device_id=dev_id,
                                device_name=dev_name,
                                ip_address=client_ip,
                                fault_type="Interface Down",
                                severity="Critical",
                                description=f"Syslog event ({parsed['facility']}-{parsed['mnemonic']}): {parsed['message']}"
                            )
                        elif "changed state to up" in msg_lower:
                            inc = database.get_active_incident(dev_id, "Interface Down")
                            if inc:
                                database.resolve_fault_incident(inc["id"], recovery_note="Syslog reported interface recovered to UP")

                    # 2. OSPF State Changes (%OSPF-5-ADJCHG)
                    elif mnemonic == "ADJCHG" or "from full to down" in msg_lower:
                        if "down" in msg_lower:
                            database.create_fault_incident(
                                device_id=dev_id,
                                device_name=dev_name,
                                ip_address=client_ip,
                                fault_type="OSPF Neighbor Down",
                                severity="Critical",
                                description=f"Syslog OSPF event: {parsed['message']}"
                            )
                        elif "to full" in msg_lower:
                            inc = database.get_active_incident(dev_id, "OSPF Neighbor Down")
                            if inc:
                                database.resolve_fault_incident(inc["id"], recovery_note="Syslog reported OSPF neighbor restored to FULL")

                    # 3. Duplex Mismatch (%CDP-4-DUPLEX_MISMATCH)
                    elif "duplex_mismatch" in mnemonic.lower() or "duplex mismatch discovered" in msg_lower:
                        active_dup = database.get_active_incident(dev_id, "Duplex Mismatch")
                        if not active_dup:
                            database.create_fault_incident(
                                device_id=dev_id,
                                device_name=dev_name,
                                ip_address=client_ip,
                                fault_type="Duplex Mismatch",
                                severity="Warning",
                                description=f"Syslog CDP alert: {parsed['message']}"
                            )

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    logger.debug(f"Syslog listen error: {e}")

class SNMPTrapReceiver:
    """UDP SNMP Trap receiver for incoming agent notifications."""

    def __init__(self, ports: Tuple[int, ...] = (162, 1162)):
        self.ports = ports
        self.running = False
        self._sockets: list[socket.socket] = []
        self._threads: list[threading.Thread] = []

    def start(self):
        if self.running:
            return
        self.running = True

        for p in self.ports:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("0.0.0.0", p))
                s.settimeout(1.0)
                self._sockets.append(s)
                t = threading.Thread(target=self._listen_loop, args=(s, p), daemon=True, name=f"SNMPTrapListener-{p}")
                t.start()
                self._threads.append(t)
                logger.info(f"SNMP Trap receiver listening on UDP port {p}")
            except Exception as e:
                logger.warning(f"Could not bind SNMP Trap UDP port {p}: {e}")

    def stop(self):
        self.running = False
        for s in self._sockets:
            try:
                s.close()
            except Exception:
                pass
        for t in self._threads:
            t.join(timeout=1.0)
        self._sockets.clear()
        self._threads.clear()
        logger.info("SNMP Trap receiver stopped.")

    def _listen_loop(self, sock: socket.socket, port: int):
        devices = {d["ip_address"]: d for d in database.get_all_devices()}

        while self.running:
            try:
                data, addr = sock.recvfrom(4096)
                if not data:
                    continue

                client_ip = addr[0]
                matched_dev = devices.get(client_ip)
                dev_name = matched_dev["name"] if matched_dev else client_ip

                # Basic SNMP trap parsing (community string & trap payload)
                hex_dump = data.hex()
                trap_type = "generic_trap"
                oid = "1.3.6.1.6.3.1.1.5"

                # Check for standard trap indicators in binary payload
                if b"\x02\x01\x02" in data:  # linkDown generic trap (2)
                    trap_type = "linkDown"
                    oid = "1.3.6.1.6.3.1.1.5.3"
                elif b"\x02\x01\x03" in data:  # linkUp generic trap (3)
                    trap_type = "linkUp"
                    oid = "1.3.6.1.6.3.1.1.5.4"
                elif b"\x02\x01\x00" in data:  # coldStart (0)
                    trap_type = "coldStart"
                    oid = "1.3.6.1.6.3.1.1.5.1"

                payload_str = f"SNMP Trap datagram received ({len(data)} bytes, type={trap_type})"

                database.record_snmp_trap(
                    source_ip=client_ip,
                    source_device_name=dev_name,
                    oid=oid,
                    trap_type=trap_type,
                    payload=payload_str
                )

                if trap_type == "linkDown" and matched_dev:
                    database.create_fault_incident(
                        device_id=matched_dev["id"],
                        device_name=dev_name,
                        ip_address=client_ip,
                        fault_type="SNMP LinkDown Trap",
                        severity="Critical",
                        description=f"Received SNMP linkDown trap notification from {dev_name} ({client_ip})."
                    )

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    logger.debug(f"SNMP trap listen error: {e}")

syslog_receiver = SyslogReceiver()
snmp_trap_receiver = SNMPTrapReceiver()
