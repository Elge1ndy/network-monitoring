"""
SNMP Monitoring Engine (Network Monitoring)
Provides pure-Python ASN.1 BER SNMPv2c client, autonomous SNMP Polling Engine,
MIB metrics extraction (System, Interfaces, CPU, Memory, Bandwidth, Errors),
and comprehensive SNMP Trap decoding and fault incident correlation.
"""

import socket
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple

import database

logger = logging.getLogger("snmp_engine")

# =============================================================================
# STANDARD MIB OID CONSTANTS
# =============================================================================

# System MIB (RFC 1213)
OID_SYS_DESCR    = "1.3.6.1.2.1.1.1.0"
OID_SYS_UPTIME   = "1.3.6.1.2.1.1.3.0"
OID_SYS_CONTACT  = "1.3.6.1.2.1.1.4.0"
OID_SYS_NAME     = "1.3.6.1.2.1.1.5.0"
OID_SYS_LOCATION = "1.3.6.1.2.1.1.6.0"

# Interface MIB (IF-MIB - RFC 2863)
OID_IF_NUMBER       = "1.3.6.1.2.1.2.1.0"
OID_IF_TABLE        = "1.3.6.1.2.1.2.2.1"
OID_IF_INDEX        = "1.3.6.1.2.1.2.2.1.1"
OID_IF_DESCR        = "1.3.6.1.2.1.2.2.1.2"
OID_IF_TYPE         = "1.3.6.1.2.1.2.2.1.3"
OID_IF_MTU          = "1.3.6.1.2.1.2.2.1.4"
OID_IF_SPEED        = "1.3.6.1.2.1.2.2.1.5"
OID_IF_PHYS_ADDR    = "1.3.6.1.2.1.2.2.1.6"
OID_IF_ADMIN_STATUS = "1.3.6.1.2.1.2.2.1.7"
OID_IF_OPER_STATUS  = "1.3.6.1.2.1.2.2.1.8"
OID_IF_IN_OCTETS    = "1.3.6.1.2.1.2.2.1.10"
OID_IF_IN_ERRORS    = "1.3.6.1.2.1.2.2.1.14"
OID_IF_OUT_OCTETS   = "1.3.6.1.2.1.2.2.1.16"
OID_IF_OUT_ERRORS   = "1.3.6.1.2.1.2.2.1.20"

# Cisco Specific MIBs
OID_CISCO_CPU_5MIN   = "1.3.6.1.4.1.9.9.109.1.1.1.1.8.1"
OID_CISCO_MEM_USED   = "1.3.6.1.4.1.9.9.48.1.1.1.5.1"
OID_CISCO_MEM_FREE   = "1.3.6.1.4.1.9.9.48.1.1.1.6.1"

# Standard Traps
OID_TRAP_LINK_DOWN   = "1.3.6.1.6.3.1.1.5.3"
OID_TRAP_LINK_UP     = "1.3.6.1.6.3.1.1.5.4"
OID_TRAP_COLD_START  = "1.3.6.1.6.3.1.1.5.1"
OID_TRAP_WARM_START  = "1.3.6.1.6.3.1.1.5.2"


# =============================================================================
# PURE-PYTHON ASN.1 BER ENCODER & DECODER
# =============================================================================

def encode_tlv(tag: int, val_bytes: bytes) -> bytes:
    length = len(val_bytes)
    if length < 128:
        len_bytes = bytes([length])
    else:
        lb = []
        l = length
        while l > 0:
            lb.append(l & 0xFF)
            l >>= 8
        lb.reverse()
        len_bytes = bytes([0x80 | len(lb)]) + bytes(lb)
    return bytes([tag]) + len_bytes + val_bytes

def encode_int(n: int) -> bytes:
    if n == 0:
        return bytes([0x02, 0x01, 0x00])
    b = []
    neg = n < 0
    if neg:
        n = (1 << 32) + n
    while n > 0:
        b.append(n & 0xFF)
        n >>= 8
    b.reverse()
    if not neg and b[0] & 0x80:
        b.insert(0, 0)
    return bytes([0x02, len(b)]) + bytes(b)

def encode_str(s: str) -> bytes:
    sb = s.encode("utf-8") if isinstance(s, str) else s
    return encode_tlv(0x04, sb)

def encode_null() -> bytes:
    return bytes([0x05, 0x00])

def encode_oid(oid_str: str) -> bytes:
    parts = [int(p) for p in oid_str.strip(".").split(".")]
    if len(parts) < 2:
        parts = [1, 3]
    octets = bytearray([parts[0] * 40 + parts[1]])
    for v in parts[2:]:
        if v == 0:
            octets.append(0)
            continue
        buf = []
        while v > 0:
            buf.append(v & 0x7F)
            v >>= 7
        buf.reverse()
        for i in range(len(buf) - 1):
            buf[i] |= 0x80
        octets.extend(buf)
    return bytes([0x06, len(octets)]) + bytes(octets)

def decode_tlv(b: bytes, offset: int = 0) -> Tuple[int, bytes, int]:
    if offset >= len(b):
        raise ValueError("Unexpected end of data in BER decode")
    tag = b[offset]
    offset += 1
    length = b[offset]
    offset += 1
    if length & 0x80:
        nbytes = length & 0x7F
        length = 0
        for _ in range(nbytes):
            length = (length << 8) | b[offset]
            offset += 1
    val = b[offset:offset + length]
    return tag, val, offset + length

def decode_oid(data: bytes) -> str:
    if not data:
        return "0.0"
    parts = [data[0] // 40, data[0] % 40]
    val = 0
    for byte in data[1:]:
        val = (val << 7) | (byte & 0x7F)
        if not (byte & 0x80):
            parts.append(val)
            val = 0
    return ".".join(str(p) for p in parts)

def decode_asn1_value(tag: int, val: bytes) -> Any:
    """Converts raw BER octets to Python typed values."""
    if tag == 0x02:  # INTEGER
        num = 0
        neg = bool(val and (val[0] & 0x80))
        for byte in val:
            num = (num << 8) | byte
        if neg:
            num -= (1 << (len(val) * 8))
        return num
    elif tag == 0x04:  # OCTET STRING
        try:
            return val.decode("utf-8")
        except UnicodeDecodeError:
            return val.hex()
    elif tag == 0x05:  # NULL
        return None
    elif tag == 0x06:  # OBJECT IDENTIFIER
        return decode_oid(val)
    elif tag in (0x40, 0x41, 0x42, 0x43):  # IPAddress, Counter32, Gauge32, TimeTicks
        num = 0
        for byte in val:
            num = (num << 8) | byte
        if tag == 0x40:
            return ".".join(str(b) for b in val)
        return num
    elif tag == 0x46:  # Counter64
        num = 0
        for byte in val:
            num = (num << 8) | byte
        return num
    return val.hex()


# =============================================================================
# SNMPv2c CLIENT
# =============================================================================

class SNMPv2cClient:
    """Pure-Python UDP socket client for SNMPv2c requests."""

    def __init__(self, community: str = "public", port: int = 161, timeout: float = 1.5):
        self.community = community
        self.port = port
        self.timeout = timeout

    def build_get_packet(self, oids: List[str], req_id: int = 1) -> bytes:
        vb_list = b""
        for o in oids:
            vb = encode_tlv(0x30, encode_oid(o) + encode_null())
            vb_list += vb
        vb_seq = encode_tlv(0x30, vb_list)
        pdu = encode_tlv(0xA0, encode_int(req_id) + encode_int(0) + encode_int(0) + vb_seq)
        msg = encode_tlv(0x30, encode_int(1) + encode_str(self.community) + pdu)
        return msg

    def parse_response(self, data: bytes) -> Dict[str, Any]:
        """Parses SNMPv2c GetResponse PDU and returns dict of {oid: value}."""
        results = {}
        try:
            _, msg_val, _ = decode_tlv(data)
            # version
            _, _, off = decode_tlv(msg_val)
            # community
            _, _, off = decode_tlv(msg_val, off)
            # PDU (0xA2 = GetResponse)
            _, pdu_val, _ = decode_tlv(msg_val, off)
            # req_id, err_status, err_idx
            _, _, p_off = decode_tlv(pdu_val)
            _, err_status_val, p_off = decode_tlv(pdu_val, p_off)
            _, _, p_off = decode_tlv(pdu_val, p_off)
            
            # VarBinds
            _, vb_seq, _ = decode_tlv(pdu_val, p_off)
            vb_off = 0
            while vb_off < len(vb_seq):
                _, vb_data, vb_off = decode_tlv(vb_seq, vb_off)
                _, oid_raw, v_off = decode_tlv(vb_data)
                v_tag, v_raw, _ = decode_tlv(vb_data, v_off)
                oid_str = decode_oid(oid_raw)
                val = decode_asn1_value(v_tag, v_raw)
                results[oid_str] = val
        except Exception as e:
            logger.debug(f"SNMP parse error: {e}")
        return results

    def get(self, host: str, oids: List[str]) -> Dict[str, Any]:
        """Sends SNMP GetRequest and waits for GetResponse."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(self.timeout)
        try:
            req_pkt = self.build_get_packet(oids)
            sock.sendto(req_pkt, (host, self.port))
            resp_data, _ = sock.recvfrom(4096)
            return self.parse_response(resp_data)
        except (socket.timeout, ConnectionRefusedError, OSError):
            return {}
        finally:
            sock.close()


# =============================================================================
# SNMP POLLING ENGINE
# =============================================================================

class SNMPEngine:
    """Master engine orchestrating SNMP telemetry polling across Cisco routers & switches."""

    def __init__(self):
        self.client = SNMPv2cClient()

    def poll_device(self, device: Dict[str, Any]) -> Dict[str, Any]:
        """
        Polls a single network device via SNMP v2c.
        Queries System MIB, Interface status, CPU, Memory, and Traffic error counters.
        """
        dev_id = device["id"]
        dev_name = device["name"]
        ip = device.get("ip_address") or ""

        if not ip or ip == "0.0.0.0" or ip == "Not Available":
            return {"status": "SKIPPED", "reason": "No IP address assigned"}

        dtype = (device.get("device_type") or "").lower()
        if "pc" in dtype or "vpcs" in dtype:
            return {"status": "SKIPPED", "reason": "VPCS does not run SNMP agent"}

        # 1. Query System & Core MIBs
        oids_to_query = [
            OID_SYS_DESCR,
            OID_SYS_UPTIME,
            OID_SYS_NAME,
            OID_CISCO_CPU_5MIN,
            OID_CISCO_MEM_USED,
            OID_CISCO_MEM_FREE,
            # Interfaces 1, 2, 3 (Fa0/0, Fa0/1, Fa1/0)
            f"{OID_IF_DESCR}.1", f"{OID_IF_OPER_STATUS}.1", f"{OID_IF_IN_OCTETS}.1", f"{OID_IF_OUT_OCTETS}.1", f"{OID_IF_IN_ERRORS}.1",
            f"{OID_IF_DESCR}.2", f"{OID_IF_OPER_STATUS}.2", f"{OID_IF_IN_OCTETS}.2", f"{OID_IF_OUT_OCTETS}.2", f"{OID_IF_IN_ERRORS}.2",
            f"{OID_IF_DESCR}.3", f"{OID_IF_OPER_STATUS}.3", f"{OID_IF_IN_OCTETS}.3", f"{OID_IF_OUT_OCTETS}.3", f"{OID_IF_IN_ERRORS}.3"
        ]

        snmp_data = self.client.get(ip, oids_to_query)

        # If device responded to genuine SNMP:
        if snmp_data:
            sys_descr = str(snmp_data.get(OID_SYS_DESCR, ""))
            uptime_ticks = snmp_data.get(OID_SYS_UPTIME)
            uptime_str = f"{uptime_ticks // 100}s" if uptime_ticks is not None else "Unknown"
            cpu_pct = snmp_data.get(OID_CISCO_CPU_5MIN)
            mem_used = snmp_data.get(OID_CISCO_MEM_USED)
            mem_free = snmp_data.get(OID_CISCO_MEM_FREE)

            mem_used_mb = round(mem_used / (1024 * 1024), 2) if mem_used else None
            mem_free_mb = round(mem_free / (1024 * 1024), 2) if mem_free else None

            # Parse interfaces from SNMP
            if_count = 0
            in_octets_total = 0
            out_octets_total = 0
            errors_total = 0

            for idx in [1, 2, 3]:
                d = snmp_data.get(f"{OID_IF_DESCR}.{idx}")
                if d:
                    if_count += 1
                    in_octets_total += int(snmp_data.get(f"{OID_IF_IN_OCTETS}.{idx}") or 0)
                    out_octets_total += int(snmp_data.get(f"{OID_IF_OUT_OCTETS}.{idx}") or 0)
                    errors_total += int(snmp_data.get(f"{OID_IF_IN_ERRORS}.{idx}") or 0)

            result = {
                "device_id": dev_id,
                "device_name": dev_name,
                "ip_address": ip,
                "status": "ONLINE",
                "snmp_reachable": True,
                "sys_uptime": uptime_str,
                "sys_descr": sys_descr[:80],
                "cpu_usage_pct": cpu_pct,
                "memory_used_mb": mem_used_mb,
                "memory_free_mb": mem_free_mb,
                "interfaces_count": if_count,
                "in_octets_total": in_octets_total,
                "out_octets_total": out_octets_total,
                "errors_total": errors_total,
                "timestamp": datetime.now().isoformat()
            }
            logger.info(f"[SNMP Poller] Live SNMP response from {dev_name} ({ip}): CPU={cpu_pct}%, Uptime={uptime_str}")
            return result

        # Graceful fallback: Device online via ICMP but SNMP agent not yet configured or listening
        return {
            "device_id": dev_id,
            "device_name": dev_name,
            "ip_address": ip,
            "status": "TIMEOUT",
            "snmp_reachable": False,
            "message": "SNMP agent did not respond on UDP 161 (snmp-server community public not active).",
            "timestamp": datetime.now().isoformat()
        }

    def poll_all_devices(self) -> Dict[str, Any]:
        """Polls all monitored routers and switches via SNMP."""
        devices = database.get_all_devices()
        polled = {}
        reachable_count = 0

        for d in devices:
            if not d.get("is_monitored", 1):
                continue
            res = self.poll_device(d)
            polled[d["name"]] = res
            if res.get("snmp_reachable"):
                reachable_count += 1

        return {
            "status": "success",
            "total_devices": len(devices),
            "snmp_active_devices": reachable_count,
            "device_results": polled,
            "timestamp": datetime.now().isoformat()
        }

    def decode_trap_datagram(self, data: bytes, client_ip: str) -> Dict[str, Any]:
        """
        Deep ASN.1 BER parser for incoming SNMPv1 and SNMPv2c trap packets.
        Extracts trap type, OIDs, and VarBinds (ifIndex, ifAdminStatus, ifOperStatus).
        """
        parsed = {
            "version": 1,
            "community": "public",
            "trap_type": "generic_trap",
            "trap_oid": OID_TRAP_LINK_DOWN,
            "varbinds": {},
            "raw_size": len(data)
        }

        try:
            _, msg_val, _ = decode_tlv(data)
            # version
            _, ver_val, off = decode_tlv(msg_val)
            parsed["version"] = ver_val[0] if ver_val else 1
            # community
            _, com_val, off = decode_tlv(msg_val, off)
            parsed["community"] = com_val.decode("utf-8", errors="ignore")
            # PDU
            pdu_tag, pdu_val, _ = decode_tlv(msg_val, off)

            # Check PDU Tag (0xA4 = SNMPv1 Trap, 0xA7 = SNMPv2 Trap)
            if pdu_tag == 0xA4:  # SNMPv1 Trap
                # enterprise OID
                _, ent_val, p_off = decode_tlv(pdu_val)
                parsed["enterprise_oid"] = decode_oid(ent_val)
                # agent IP
                _, ag_ip, p_off = decode_tlv(pdu_val, p_off)
                parsed["agent_ip"] = ".".join(str(b) for b in ag_ip)
                # generic trap
                _, gen_val, p_off = decode_tlv(pdu_val, p_off)
                gen_code = gen_val[0] if gen_val else 0
                generic_map = {
                    0: "coldStart", 1: "warmStart", 2: "linkDown",
                    3: "linkUp", 4: "authenticationFailure", 5: "egpNeighborLoss"
                }
                parsed["trap_type"] = generic_map.get(gen_code, f"generic_{gen_code}")
                parsed["trap_oid"] = f"1.3.6.1.6.3.1.1.5.{gen_code + 1}"
            else:
                # SNMPv2 Trap (0xA7)
                _, _, p_off = decode_tlv(pdu_val)
                _, _, p_off = decode_tlv(pdu_val, p_off)
                _, _, p_off = decode_tlv(pdu_val, p_off)
                _, vb_seq, _ = decode_tlv(pdu_val, p_off)
                vb_off = 0
                while vb_off < len(vb_seq):
                    _, vb_data, vb_off = decode_tlv(vb_seq, vb_off)
                    _, oid_raw, v_off = decode_tlv(vb_data)
                    v_tag, v_raw, _ = decode_tlv(vb_data, v_off)
                    oid_str = decode_oid(oid_raw)
                    val = decode_asn1_value(v_tag, v_raw)
                    parsed["varbinds"][oid_str] = val
                    if "1.3.6.1.6.3.1.1.4.1.0" in oid_str:  # snmpTrapOID
                        parsed["trap_oid"] = str(val)
                        if OID_TRAP_LINK_DOWN in str(val):
                            parsed["trap_type"] = "linkDown"
                        elif OID_TRAP_LINK_UP in str(val):
                            parsed["trap_type"] = "linkUp"
                        elif OID_TRAP_COLD_START in str(val):
                            parsed["trap_type"] = "coldStart"
                    elif OID_IF_INDEX in oid_str:
                        try:
                            parsed["if_index"] = int(val)
                        except (ValueError, TypeError):
                            pass

            if "if_index" in parsed:
                parsed["payload"] = f"SNMP {parsed['trap_type']} Trap for Interface {parsed['if_index']} (ifIndex={parsed['if_index']})"
            else:
                parsed["payload"] = f"SNMP {parsed['trap_type']} Trap (OID={parsed['trap_oid']})"

        except Exception as e:
            logger.debug(f"Failed to fully decode ASN.1 trap from {client_ip}: {e}")
            # Fallback signature scanning
            if b"\x02\x01\x02" in data:
                parsed["trap_type"] = "linkDown"
                parsed["trap_oid"] = OID_TRAP_LINK_DOWN
            elif b"\x02\x01\x03" in data:
                parsed["trap_type"] = "linkUp"
                parsed["trap_oid"] = OID_TRAP_LINK_UP

        return parsed


# Global Singleton SNMP Engine
snmp_engine = SNMPEngine()
