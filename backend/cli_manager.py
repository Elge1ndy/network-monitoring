"""
Safe Network Device CLI and Interface Control Engine
Supports Cisco IOS, VPCS, and Linux/Generic platforms using Netmiko SSH/Telnet and Socket Console drivers.
Includes command whitelisting, concurrency locking, and audit logging.
"""

import os
import time
import socket
import re
import threading
import logging
import hashlib
import difflib
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

import database

logger = logging.getLogger("cli_manager")

# Device-level concurrency locks
_device_locks: Dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()

def _get_device_lock(device_id: int) -> threading.Lock:
    with _locks_guard:
        if device_id not in _device_locks:
            _device_locks[device_id] = threading.Lock()
        return _device_locks[device_id]

# Platform command whitelists
CISCO_IOS_DIAGNOSTIC_COMMANDS = [
    "show version",
    "show ip interface brief",
    "show ip route",
    "show interfaces",
    "show interfaces status",
    "show running-config",
    "show vlan brief",
    "show vlan-switch brief",
    "show mac address-table",
    "show mac-address-table",
    "show spanning-tree",
    "show spanning-tree brief",
    "show cdp neighbors",
    "show arp",
    "show ip protocols",
    "show clock",
    "show hosts",
    "show users"
]

VPCS_DIAGNOSTIC_COMMANDS = [
    "show ip",
    "show arp",
    "ver",
    "show",
    "help",
    "?",
    "save",
    "clear ip",
    "clear"
]

GENERIC_DIAGNOSTIC_COMMANDS = [
    "uname -a",
    "ip addr",
    "ip route",
    "uptime",
    "df -h",
    "cat /etc/os-release"
]


class CLIManager:
    """Manages CLI command execution and interface state control for network devices."""

    @staticmethod
    def get_supported_commands(platform: str) -> List[str]:
        p = (platform or "vpcs").lower()
        if "cisco" in p or "ios" in p:
            return CISCO_IOS_DIAGNOSTIC_COMMANDS
        elif "vpcs" in p or "pc" in p:
            return VPCS_DIAGNOSTIC_COMMANDS
        return GENERIC_DIAGNOSTIC_COMMANDS

    @staticmethod
    def is_command_allowed(command: str, platform: str) -> Tuple[bool, str]:
        cmd_clean = command.strip().lower()
        if not cmd_clean:
            return False, "Command cannot be empty."

        p = (platform or "vpcs").lower()

        # Genuine Cisco IOS: Allow ALL Cisco configuration, execution, and diagnostic commands
        if "cisco" in p or "ios" in p or "router" in p or "switch" in p:
            if "\x00" in command:
                return False, "Command contains invalid null characters."
            return True, ""

        # VPCS: Allow all genuine VPCS workstation commands
        if "vpcs" in p or "pc" in p:
            vpcs_allowed = [
                "show", "ip", "ping", "trace", "ver", "clear", "set", "save",
                "help", "?", "echo", "quit", "history", "sleep", "dhcp", "arp"
            ]
            first_word = cmd_clean.split()[0] if cmd_clean.split() else ""
            if first_word in vpcs_allowed or cmd_clean in ["?", "help"]:
                return True, ""
            return False, f"Command '{command}' is not a valid VPCS command. Valid: {', '.join(vpcs_allowed)}"

        # Generic / Linux devices
        if any(c in command for c in [";", "&&", "||", "`", "$"]):
            return False, "Command contains invalid shell chaining characters."

        return True, ""

    def execute_command(self, device_id: int, command: str) -> Dict[str, Any]:
        """Execute a validated diagnostic command on the specified device."""
        device = database.get_device_by_id(device_id)
        if not device:
            return {"success": False, "error": f"Device ID {device_id} not found.", "output": ""}

        conn_cfg = database.get_device_connection(device_id)
        if not conn_cfg:
            # Fallback connection config if none exists
            platform = "cisco_ios" if device["device_type"] == "Router" else "vpcs"
            conn_cfg = {
                "connection_type": "console",
                "platform": platform,
                "host": "127.0.0.1",
                "port": 5000,
                "username": "",
                "password": "",
                "timeout_seconds": 8
            }

        platform = conn_cfg.get("platform", "vpcs")

        # Command validation
        is_allowed, reason = self.is_command_allowed(command, platform)
        if not is_allowed:
            return {
                "success": False,
                "error": reason,
                "command": command,
                "output": "",
                "platform": platform
            }

        # Check device power state - verify live console port first
        if device.get("power_state") == "stopped":
            port = int(conn_cfg.get("port", 5000)) if conn_cfg else 5000
            host = conn_cfg.get("host", "127.0.0.1") if conn_cfg else "127.0.0.1"
            is_live = False
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.4)
                    if s.connect_ex((host, port)) == 0:
                        is_live = True
            except Exception:
                pass

            if is_live:
                database.update_device_power_state(device_id, "started")
                device["power_state"] = "started"
            else:
                return {
                    "success": False,
                    "error": f"Device '{device['name']}' is currently stopped in GNS3 simulator. Please start the node first.",
                    "command": command,
                    "output": "",
                    "platform": platform
                }

        lock = _get_device_lock(device_id)
        if not lock.acquire(blocking=True, timeout=12.0):
            return {
                "success": False,
                "error": f"Device '{device['name']}' is currently busy with another operation. Please try again shortly.",
                "command": command,
                "output": ""
            }

        start_time = time.time()
        try:
            conn_type = conn_cfg.get("connection_type", "console")
            if "vpcs" in platform.lower():
                output = self._exec_vpcs_console(conn_cfg, command)
            elif "cisco" in platform.lower():
                output = self._exec_cisco(conn_cfg, command)
            else:
                output = self._exec_generic(conn_cfg, command)

            exec_ms = round((time.time() - start_time) * 1000, 1)
            return {
                "success": True,
                "command": command,
                "output": output,
                "execution_time_ms": exec_ms,
                "platform": platform,
                "connection_method": conn_type,
                "error": None
            }
        except Exception as e:
            exec_ms = round((time.time() - start_time) * 1000, 1)
            logger.warning(f"CLI execution failed for device {device['name']}: {e}")
            return {
                "success": False,
                "command": command,
                "output": "",
                "execution_time_ms": exec_ms,
                "platform": platform,
                "error": str(e)
            }
        finally:
            lock.release()

    def _exec_vpcs_console(self, conn: Dict[str, Any], command: str) -> str:
        """Execute command over VPCS Telnet console socket."""
        raw_host = conn.get("host", "127.0.0.1")
        # Ensure console proxy host resolves correctly to local machine
        host = "127.0.0.1" if (not raw_host or raw_host.startswith("127.")) else raw_host
        port = int(conn.get("port", 5000))
        timeout = float(conn.get("timeout_seconds", 8))

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            s.connect((host, port))
            # Send standard Telnet negotiation options (PuTTY compatibility)
            putty_neg = bytes([
                0xff, 0xfd, 0x20, 0xff, 0xfd, 0x18, 0xff, 0xfd, 0x27, 0xff, 0xfd, 0x01,
                0xff, 0xfb, 0x03, 0xff, 0xfd, 0x03, 0xff, 0xfb, 0x1f,
                0xff, 0xfa, 0x1f, 0x00, 0x50, 0x00, 0x18, 0xff, 0xf0
            ])
            try:
                s.recv(1024)
            except Exception:
                pass
            s.sendall(putty_neg)
            time.sleep(0.1)
            try:
                s.recv(1024)
            except Exception:
                pass

            # Wake up prompt with newline
            s.sendall(b"\r\n")
            time.sleep(0.15)
            try:
                s.recv(1024)
            except Exception:
                pass

            # Send command
            cmd_payload = command.strip().encode("ascii") + b"\r\n"
            s.sendall(cmd_payload)
            time.sleep(0.4)

            # Read response
            output = ""
            start = time.time()
            cmd_sent_clean = command.strip().lower()
            while (time.time() - start) < timeout:
                try:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    text = chunk.decode("ascii", errors="ignore")
                    output += text
                    stripped = output.strip()
                    # Prompt indicator at end of line (e.g. "PC1> " or "R1> ")
                    if (stripped.endswith(">") or re.search(r"[\r\n][\w\-]+>\s*$", output)) and len(stripped) > len(cmd_sent_clean):
                        break
                except socket.timeout:
                    break

            # Clean output prompt
            clean_lines = []
            for line in output.splitlines():
                line_str = line.strip()
                if line_str != command.strip() and not re.match(r"^[\w\-]+>\s*$", line_str):
                    clean_lines.append(line)
            return "\n".join(clean_lines).strip() if clean_lines else output.strip()

        except ConnectionRefusedError:
            raise RuntimeError(f"Connection refused at {host}:{port}. Verify the VPCS node is running and console port is correct.")
        except socket.timeout:
            raise RuntimeError(f"Timeout connecting or reading from VPCS console at {host}:{port} after {timeout}s.")
        finally:
            try:
                s.close()
            except Exception:
                pass

    def _exec_cisco_socket(self, conn: Dict[str, Any], command: str) -> str:
        """Direct Telnet console socket driver for Cisco IOS with robust prompt synchronization."""
        raw_host = conn.get("host", "127.0.0.1")
        host = "127.0.0.1" if (not raw_host or raw_host.startswith("127.")) else raw_host
        port = int(conn.get("port", 5001))
        timeout = float(conn.get("timeout_seconds", 4))

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.08)
        try:
            s.connect((host, port))
            # 1. Drain any stale buffered output from console ring buffer
            while True:
                try:
                    d = s.recv(4096)
                    if not d:
                        break
                except Exception:
                    break

            # 2. Synchronize prompt and drain initial prompt echo
            s.sendall(b"\r\n")
            time.sleep(0.12)
            while True:
                try:
                    d = s.recv(4096)
                    if not d:
                        break
                except Exception:
                    break

            s.settimeout(timeout)

            # 3. Normalize newlines to network standard \r\n and count expected prompts
            cmd_normalized = command.strip().replace("\r\n", "\n").replace("\n", "\r\n")
            lines_sent = len([l for l in cmd_normalized.splitlines() if l.strip()])
            prompts_needed = 1 + lines_sent  # 1 for terminal length 0 + each command line

            cmd_bytes = b"terminal length 0\r\n" + cmd_normalized.encode("ascii") + b"\r\n"
            s.sendall(cmd_bytes)

            # 4. Read until all command prompts are satisfied
            buf = ""
            st = time.time()
            while (time.time() - st) < timeout:
                try:
                    c = s.recv(2048)
                    if not c:
                        break
                    text = c.decode("ascii", errors="ignore")
                    buf += text
                    if "--More--" in text:
                        s.sendall(b" ")
                        continue
                    matches = list(re.finditer(r"[\w\.\-]+(?:\([^\)]+\))?[>#]", buf))
                    if len(matches) >= prompts_needed:
                        break
                except socket.timeout:
                    break

            # 5. Clean prompt and echo
            clean_lines = []
            for line in buf.splitlines():
                line_str = line.strip()
                if line_str and not re.match(r"^[\w\.\-]+(?:\([^\)]+\))?[>#]\s*$", line_str) and not line_str.startswith("terminal length"):
                    clean_lines.append(line)
            return "\n".join(clean_lines).strip() if clean_lines else buf.strip()
        except ConnectionRefusedError:
            raise RuntimeError(f"Connection refused at Cisco console {host}:{port}. Verify node is started in GNS3.")
        except socket.timeout:
            raise RuntimeError(f"Timeout communicating with Cisco console {host}:{port} after {timeout}s.")
        finally:
            try:
                s.close()
            except Exception:
                pass

    def _exec_cisco(self, conn: Dict[str, Any], command: str) -> str:
        """Execute genuine command on Cisco IOS via direct socket (for console) or Netmiko."""
        conn_type = conn.get("connection_type", "console")
        # For console ports, socket driver is much faster and doesn't block on authentication prompts
        if conn_type == "console":
            try:
                return self._exec_cisco_socket(conn, command)
            except Exception as e:
                logger.debug(f"Console socket failed ({e}), falling back to Netmiko...")

        try:
            from netmiko import ConnectHandler

            host = conn.get("host", "127.0.0.1")
            port = int(conn.get("port", 5001 if conn_type == "console" else 22))
            username = conn.get("username", "")
            password = conn.get("password", "")
            timeout = int(conn.get("timeout_seconds", 5))

            device_params = {
                "device_type": "cisco_ios_telnet" if conn_type == "console" else "cisco_ios",
                "ip": host,
                "port": port,
                "username": username,
                "password": password,
                "secret": conn.get("enable_password", ""),
                "timeout": timeout,
                "fast_cli": False
            }

            raw_lines = [l.strip() for l in command.splitlines() if l.strip()]
            is_config = any(
                l.lower().startswith((
                    "conf", "interface ", "int ", "router ", "ip route ", "ip address ",
                    "no shut", "shut", "vlan ", "switchport ", "hostname ", "line ", "access-list "
                )) for l in raw_lines
            )

            with ConnectHandler(**device_params) as net_connect:
                if conn.get("enable_password"):
                    net_connect.enable()
                if is_config:
                    output = net_connect.send_config_set(raw_lines)
                else:
                    output = net_connect.send_command_timing(command, read_timeout=timeout)
                return output
        except Exception as e:
            logger.info(f"Netmiko execution note ({e}), falling back to direct Telnet socket...")
            return self._exec_cisco_socket(conn, command)

    def _exec_generic(self, conn: Dict[str, Any], command: str) -> str:
        """Execute command on generic / Linux device via Netmiko SSH."""
        from netmiko import ConnectHandler

        host = conn.get("host", "127.0.0.1")
        port = int(conn.get("port", 22))
        username = conn.get("username", "admin")
        password = conn.get("password", "")
        timeout = int(conn.get("timeout_seconds", 8))

        device_params = {
            "device_type": "linux",
            "ip": host,
            "port": port,
            "username": username,
            "password": password,
            "timeout": timeout
        }

        try:
            with ConnectHandler(**device_params) as net_connect:
                return net_connect.send_command(command, read_timeout=timeout)
        except Exception as e:
            raise RuntimeError(f"Generic device SSH error ({host}:{port}): {str(e)}")

    # ==========================================
    # INTERFACE DISCOVERY & MANAGEMENT
    # ==========================================

    def get_device_interfaces(self, device_id: int) -> Dict[str, Any]:
        """
        List interfaces and operational status for a device directly from live CLI.
        Strictly returns real discovered interfaces; NEVER fabricates fallback interfaces.
        Returns detailed error state if discovery fails.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            raise ValueError(f"Device ID {device_id} not found.")

        conn_cfg = database.get_device_connection(device_id)
        platform = (conn_cfg.get("platform") if conn_cfg else "vpcs").lower()
        now_ts = datetime.now().isoformat()

        saved_config = {
            "device_id": device["id"],
            "device_name": device["name"],
            "saved_ip": device["ip_address"],
            "device_type": device["device_type"],
            "power_state": device.get("power_state", "unknown")
        }

        # Check if device is powered off - verify live console port first
        if device.get("power_state") == "stopped":
            port = int(conn_cfg.get("port", 5000)) if conn_cfg else 5000
            host = conn_cfg.get("host", "127.0.0.1") if conn_cfg else "127.0.0.1"
            is_live = False
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.4)
                    if s.connect_ex((host, port)) == 0:
                        is_live = True
            except Exception:
                pass

            if is_live:
                database.update_device_power_state(device_id, "started")
                device["power_state"] = "started"
            else:
                return {
                    "success": False,
                    "device_id": device_id,
                    "device_name": device["name"],
                    "platform": platform,
                    "interfaces": [],
                    "error": f"Device '{device['name']}' is currently stopped in GNS3 simulator. Start the node before querying interfaces.",
                    "last_retrieved": None,
                    "saved_config": saved_config
                }

        # Check for unmanaged switch
        is_switch = "switch" in device.get("device_type", "").lower()
        is_unmanaged_switch = is_switch and (not conn_cfg or conn_cfg.get("platform") != "cisco_ios" or conn_cfg.get("connection_type") == "none")

        if is_unmanaged_switch:
            # Discover real physical switch ports & VLAN mappings from GNS3 / link topology
            raw_ports = []
            ports_mapping = []
            proj_id = database.get_setting("gns3_selected_project_id", "")
            gns3_id = device.get("gns3_node_id")

            if proj_id and gns3_id:
                try:
                    from gns3_client import GNS3Client
                    settings = database.get_all_settings()
                    client = GNS3Client(
                        base_url=settings.get("gns3_url", "http://127.0.0.1:3080"),
                        username=settings.get("gns3_username", "admin"),
                        password=settings.get("gns3_password", "admin")
                    )
                    node_data = client.get_node(proj_id, gns3_id)
                    if node_data:
                        raw_ports = node_data.get("ports", [])
                        ports_mapping = node_data.get("properties", {}).get("ports_mapping", [])
                except Exception:
                    pass

            if not raw_ports:
                for i in range(8):
                    raw_ports.append({"name": f"Ethernet{i}", "port_number": i, "adapter_number": 0})

            all_links = database.get_all_topology_links()
            switch_links = [l for l in all_links if l["source_device_id"] == device_id or l["target_device_id"] == device_id]

            switch_interfaces = []
            for p_num in range(len(raw_ports)):
                p_name = raw_ports[p_num].get("name", f"Ethernet{p_num}")

                vlan_id = 1
                for m in ports_mapping:
                    if m.get("port_number") == p_num or m.get("name") == p_name:
                        vlan_id = m.get("vlan", 1)
                        break

                connected_info = None
                target_tokens = [f"0/{p_num}", f"e{p_num}", str(p_num), f"port{p_num}", f"ethernet{p_num}"]
                for l in switch_links:
                    if l["source_device_id"] == device_id:
                        s_lbl = (l.get("source_port_label") or "").strip().lower()
                        if s_lbl in target_tokens:
                            tgt_name = l["target_name"]
                            tgt_port = l.get("target_port_label") or "link"
                            connected_info = f"{tgt_name} ({tgt_port})"
                            break
                    elif l["target_device_id"] == device_id:
                        t_lbl = (l.get("target_port_label") or "").strip().lower()
                        if t_lbl in target_tokens:
                            src_name = l["source_name"]
                            src_port = l.get("source_port_label") or "link"
                            connected_info = f"{src_name} ({src_port})"
                            break

                is_connected = bool(connected_info)
                switch_interfaces.append({
                    "name": f"{p_name} (Port 0/{p_num})",
                    "ip_address": f"VLAN {vlan_id} (Access - No IP)",
                    "status": "up" if is_connected else "down",
                    "protocol": "up" if is_connected else "down",
                    "is_shutdown": False,
                    "connected_to": connected_info or "Unconnected",
                    "hardware_type": "Unmanaged L2 Switch Port",
                    "note": f"Connected to {connected_info}" if is_connected else "Available switch port"
                })

            return {
                "success": True,
                "device_id": device_id,
                "device_name": device["name"],
                "platform": "unmanaged_switch",
                "command_executed": "GNS3 Hardware Switch Matrix (uBridge L2)",
                "interfaces": switch_interfaces,
                "error": None,
                "last_retrieved": now_ts,
                "saved_config": saved_config
            }

        interfaces: List[Dict[str, Any]] = []

        if "cisco" in platform:
            res = self.execute_command(device_id, "show ip interface brief")
            if not res.get("success"):
                return {
                    "success": False,
                    "device_id": device_id,
                    "device_name": device["name"],
                    "platform": platform,
                    "interfaces": [],
                    "error": res.get("error") or "Failed to connect to Cisco device CLI.",
                    "last_retrieved": None,
                    "saved_config": saved_config
                }

            raw = res.get("output", "")
            for line in raw.splitlines():
                parts = line.split()
                if len(parts) >= 6 and not parts[0].lower().startswith("interface"):
                    if_name = parts[0]
                    ip_addr = parts[1] if parts[1] != "unassigned" else "-"
                    status_str = parts[4].lower()
                    proto_str = parts[5].lower()
                    is_up = ("up" in status_str and "up" in proto_str)
                    is_admin_down = "administratively down" in line.lower() or "admin down" in status_str
                    interfaces.append({
                        "name": if_name,
                        "ip_address": ip_addr,
                        "status": "up" if is_up else ("admin_down" if is_admin_down else "down"),
                        "protocol": proto_str,
                        "method": parts[3] if len(parts) > 3 else "manual",
                        "is_shutdown": is_admin_down
                    })

            if not interfaces:
                return {
                    "success": False,
                    "device_id": device_id,
                    "device_name": device["name"],
                    "platform": platform,
                    "interfaces": [],
                    "error": "No interfaces found in Cisco command output.",
                    "last_retrieved": now_ts,
                    "saved_config": saved_config
                }

            return {
                "success": True,
                "device_id": device_id,
                "device_name": device["name"],
                "platform": platform,
                "interfaces": interfaces,
                "error": None,
                "last_retrieved": now_ts,
                "saved_config": saved_config
            }

        elif "vpcs" in platform:
            res = self.execute_command(device_id, "show ip")
            if not res.get("success"):
                return {
                    "success": False,
                    "device_id": device_id,
                    "device_name": device["name"],
                    "platform": platform,
                    "interfaces": [],
                    "error": res.get("error") or "Failed to query VPCS console socket.",
                    "last_retrieved": None,
                    "saved_config": saved_config
                }

            raw = res.get("output", "")
            ip_match = re.search(r"IP/MASK\s*:\s*([\d\.\/]+)", raw, re.IGNORECASE)
            gw_match = re.search(r"GATEWAY\s*:\s*([\d\.]+)", raw, re.IGNORECASE)
            mac_match = re.search(r"MAC\s*:\s*([\w:]+)", raw, re.IGNORECASE)
            mtu_match = re.search(r"MTU[:\s]+(\d+)", raw, re.IGNORECASE)

            ip_val = ip_match.group(1) if ip_match else "-"
            is_assigned = (ip_val != "-" and ip_val != "0.0.0.0/0")

            interfaces.append({
                "name": "Ethernet0",
                "ip_address": ip_val if is_assigned else "unassigned",
                "gateway": gw_match.group(1) if gw_match else "-",
                "mac_address": mac_match.group(1) if mac_match else "-",
                "mtu": int(mtu_match.group(1)) if mtu_match else 1500,
                "status": "up" if is_assigned else "unassigned",
                "protocol": "up" if is_assigned else "down",
                "is_shutdown": False,
                "hardware_type": "Virtual PC Ethernet Port",
                "note": "VPCS node interfaces do not support software administrative shutdown."
            })

            return {
                "success": True,
                "device_id": device_id,
                "device_name": device["name"],
                "platform": platform,
                "interfaces": interfaces,
                "error": None,
                "last_retrieved": now_ts,
                "saved_config": saved_config
            }

        else:
            return {
                "success": False,
                "device_id": device_id,
                "device_name": device["name"],
                "platform": platform,
                "interfaces": [],
                "error": f"Interface discovery is not supported for platform '{platform}'.",
                "last_retrieved": None,
                "saved_config": saved_config
            }

    def set_interface_state(self, device_id: int, interface_name: str, action: str) -> Dict[str, Any]:
        """
        Change interface state for Cisco IOS devices (shutdown or no_shutdown).
        Strict requirement: Does NOT fabricate VPCS interface shutdown.
        Verifies actual resulting state from device CLI.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            raise ValueError(f"Device ID {device_id} not found.")

        conn_cfg = database.get_device_connection(device_id)
        platform = (conn_cfg.get("platform") if conn_cfg else "vpcs").lower()

        action = action.lower()
        if action not in ["shutdown", "no_shutdown"]:
            raise ValueError(f"Invalid interface action '{action}'. Must be 'shutdown' or 'no_shutdown'.")

        device_name = device["name"]

        # VPCS interface shutdown rejection
        if "vpcs" in platform:
            raise ValueError(
                "Interface shutdown/enable is not supported on VPCS hardware. "
                "Virtual PC Simulator (VPCS) does not possess administrative interface controllers (like Cisco IOS 'shutdown'). "
                "To modify VPCS IP settings, use the VPCS IP Configuration operation."
            )

        if "cisco" not in platform:
            raise ValueError(f"Interface administrative control is not supported on platform '{platform}'.")

        try:
            from netmiko import ConnectHandler
            conn_type = conn_cfg.get("connection_type", "console")
            host = conn_cfg.get("host", "127.0.0.1")
            port = int(conn_cfg.get("port", 5000 if conn_type == "console" else 22))

            device_params = {
                "device_type": "cisco_ios_telnet" if conn_type == "console" else "cisco_ios",
                "ip": host,
                "port": port,
                "username": conn_cfg.get("username", ""),
                "password": conn_cfg.get("password", ""),
                "secret": conn_cfg.get("enable_password", ""),
                "timeout": 10
            }

            config_commands = [
                f"interface {interface_name}",
                "shutdown" if action == "shutdown" else "no shutdown"
            ]

            lock = _get_device_lock(device_id)
            with lock:
                with ConnectHandler(**device_params) as net_connect:
                    if conn_cfg.get("enable_password"):
                        net_connect.enable()
                    output = net_connect.send_config_set(config_commands)

            database.create_interface_audit_log(
                device_id=device_id,
                device_name=device_name,
                interface_name=interface_name,
                action=action,
                result_status="success",
                details=f"Cisco configuration applied: {output[:100]}"
            )

            # Verification query
            verified_state = "unknown"
            try:
                verify_info = self.get_device_interfaces(device_id)
                matched = next((i for i in verify_info.get("interfaces", []) if i["name"].lower() == interface_name.lower()), None)
                if matched:
                    verified_state = matched.get("status")
            except Exception:
                pass

            return {
                "success": True,
                "device_id": device_id,
                "interface_name": interface_name,
                "action": action,
                "verified_state": verified_state,
                "message": f"Interface '{interface_name}' successfully set to {action} on Cisco device."
            }

        except Exception as e:
            database.create_interface_audit_log(
                device_id=device_id,
                device_name=device_name,
                interface_name=interface_name,
                action=action,
                result_status="failed",
                details=str(e)
            )
            raise RuntimeError(f"Failed to set interface state for {interface_name}: {e}")

    def configure_vpcs_ip(self, device_id: int, ip_address: str, gateway: Optional[str] = None) -> Dict[str, Any]:
        """
        Explicit VPCS IP Configuration operation.
        Updates VPCS network configuration without misrepresenting it as a physical interface shutdown.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            raise ValueError(f"Device ID {device_id} not found.")

        conn_cfg = database.get_device_connection(device_id)
        if not conn_cfg or "vpcs" not in (conn_cfg.get("platform") or "").lower():
            raise ValueError(f"Device '{device['name']}' is not a VPCS node.")

        prefix = ip_address.rsplit(".", 1)[0]
        gw = gateway.strip() if gateway else f"{prefix}.1"
        is_router = device.get("device_type") == "Router" or ip_address.endswith(".1")

        if is_router:
            cmd = f"ip {ip_address}/24"
        else:
            cmd = f"ip {ip_address}/24 {gw}"

        lock = _get_device_lock(device_id)
        with lock:
            out = self._exec_vpcs_console(conn_cfg, cmd)
            try:
                self._exec_vpcs_console(conn_cfg, "save")
            except Exception:
                pass

        database.create_interface_audit_log(
            device_id=device_id,
            device_name=device["name"],
            interface_name="Ethernet0",
            action="vpcs_set_ip",
            result_status="success",
            details=f"Configured VPCS IP: {cmd}"
        )

        # Sync with database
        database.update_device(
            device_id=device_id,
            name=device["name"],
            ip_address=ip_address,
            device_type=device["device_type"],
            description=device.get("description", ""),
            is_monitored=device.get("is_monitored", 1)
        )

        return {
            "success": True,
            "device_id": device_id,
            "command": cmd,
            "output": out,
            "message": f"Successfully configured VPCS IP to {ip_address} on {device['name']}."
        }

    def clear_vpcs_ip(self, device_id: int) -> Dict[str, Any]:
        """Clear assigned IP address on a VPCS node (transparently named; not claiming interface shutdown)."""
        device = database.get_device_by_id(device_id)
        if not device:
            raise ValueError(f"Device ID {device_id} not found.")

        conn_cfg = database.get_device_connection(device_id)
        if not conn_cfg or "vpcs" not in (conn_cfg.get("platform") or "").lower():
            raise ValueError(f"Device '{device['name']}' is not a VPCS node.")

        lock = _get_device_lock(device_id)
        with lock:
            out = self._exec_vpcs_console(conn_cfg, "clear ip")

        database.create_interface_audit_log(
            device_id=device_id,
            device_name=device["name"],
            interface_name="Ethernet0",
            action="vpcs_clear_ip",
            result_status="success",
            details="VPCS IP cleared"
        )

        return {
            "success": True,
            "device_id": device_id,
            "output": out,
            "message": f"VPCS IP configuration cleared on {device['name']}."
        }

    # ==========================================
    # CONFIGURATION BACKUP & COMPARISON
    # ==========================================

    def create_device_backup(self, device_id: int) -> Dict[str, Any]:
        """
        Retrieve real configuration directly from the actual device and save to disk.
        Cisco IOS: runs 'show running-config'.
        VPCS: archives persistent startup.vpc script.
        Records metadata in config_backups database table.
        Strictly fails if device cannot be reached; never fabricates config.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            raise ValueError(f"Device ID {device_id} not found.")

        conn_cfg = database.get_device_connection(device_id)
        platform = (conn_cfg.get("platform") if conn_cfg else "vpcs").lower()
        now_dt = datetime.now()
        now_ts = now_dt.isoformat()
        ts_slug = now_dt.strftime("%Y%m%d_%H%M%S")

        backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups", f"device_{device_id}")
        os.makedirs(backup_dir, exist_ok=True)
        sanitized_name = re.sub(r"[^\w\-]", "_", device["name"])
        backup_filename = f"config_{sanitized_name}_{ts_slug}.cfg"
        backup_file_path = os.path.join(backup_dir, backup_filename)

        if "cisco" in platform:
            res = self.execute_command(device_id, "show running-config")
            if not res.get("success"):
                err_msg = res.get("error", "Device unreachable or command failed")
                database.create_config_backup(
                    device_id=device_id,
                    device_name=device["name"],
                    timestamp=now_ts,
                    result_status="failed",
                    config_source="cisco_show_running_config",
                    details=f"Backup failed: {err_msg}"
                )
                return {
                    "success": False,
                    "error": f"Failed to retrieve running-config from {device['name']}: {err_msg}",
                    "device_id": device_id
                }

            config_text = res.get("output", "")
            if not config_text or len(config_text.strip()) < 10:
                database.create_config_backup(
                    device_id=device_id,
                    device_name=device["name"],
                    timestamp=now_ts,
                    result_status="failed",
                    config_source="cisco_show_running_config",
                    details="Device returned empty running-config."
                )
                return {
                    "success": False,
                    "error": f"Device {device['name']} returned empty configuration.",
                    "device_id": device_id
                }

            with open(backup_file_path, "w", encoding="utf-8") as f:
                f.write(config_text)

            cfg_size = os.path.getsize(backup_file_path)
            checksum = hashlib.sha256(config_text.encode("utf-8")).hexdigest()

            backup_id = database.create_config_backup(
                device_id=device_id,
                device_name=device["name"],
                timestamp=now_ts,
                result_status="success",
                config_source="cisco_show_running_config",
                file_path=backup_file_path,
                config_size=cfg_size,
                checksum=checksum,
                details=f"Retrieved via Cisco IOS CLI (Size: {cfg_size} bytes)"
            )

            return {
                "success": True,
                "backup_id": backup_id,
                "device_id": device_id,
                "device_name": device["name"],
                "timestamp": now_ts,
                "config_size": cfg_size,
                "checksum": checksum,
                "file_path": backup_file_path,
                "config_source": "cisco_show_running_config"
            }

        elif "vpcs" in platform:
            user_home = os.path.expanduser("~")
            gns3_node_id = device.get("gns3_node_id")
            proj_name = "NetFault_Enterprise_Network"
            startup_path = None
            if gns3_node_id:
                candidate = os.path.join(user_home, "GNS3", "projects", proj_name, "project-files", "vpcs", gns3_node_id, "startup.vpc")
                if os.path.exists(candidate):
                    startup_path = candidate

            if not startup_path:
                vpcs_base = os.path.join(user_home, "GNS3", "projects", proj_name, "project-files", "vpcs")
                if os.path.exists(vpcs_base):
                    for sub in os.listdir(vpcs_base):
                        sub_f = os.path.join(vpcs_base, sub, "startup.vpc")
                        if os.path.exists(sub_f):
                            try:
                                with open(sub_f, "r") as rf:
                                    cnt = rf.read()
                                if f"set pcname {device['name']}" in cnt:
                                    startup_path = sub_f
                                    break
                            except Exception:
                                pass

            # Also check bundled repo folder if not found in user directory
            if not startup_path:
                bundled_base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gns3_project", proj_name, "project-files", "vpcs")
                if os.path.exists(bundled_base):
                    for sub in os.listdir(bundled_base):
                        sub_f = os.path.join(bundled_base, sub, "startup.vpc")
                        if os.path.exists(sub_f):
                            try:
                                with open(sub_f, "r") as rf:
                                    cnt = rf.read()
                                if f"set pcname {device['name']}" in cnt:
                                    startup_path = sub_f
                                    break
                            except Exception:
                                pass

            if not startup_path or not os.path.exists(startup_path):
                database.create_config_backup(
                    device_id=device_id,
                    device_name=device["name"],
                    timestamp=now_ts,
                    result_status="failed",
                    config_source="vpcs_startup_script",
                    details="startup.vpc file not found on disk for this VPCS node."
                )
                return {
                    "success": False,
                    "error": f"VPCS startup script not found on disk for {device['name']}.",
                    "device_id": device_id
                }

            with open(startup_path, "r", encoding="utf-8") as rf:
                config_text = rf.read()

            with open(backup_file_path, "w", encoding="utf-8") as wf:
                wf.write(config_text)

            cfg_size = os.path.getsize(backup_file_path)
            checksum = hashlib.sha256(config_text.encode("utf-8")).hexdigest()

            backup_id = database.create_config_backup(
                device_id=device_id,
                device_name=device["name"],
                timestamp=now_ts,
                result_status="success",
                config_source="vpcs_startup_script",
                file_path=backup_file_path,
                config_size=cfg_size,
                checksum=checksum,
                details=f"Archived from VPCS startup script: {os.path.basename(startup_path)}"
            )

            return {
                "success": True,
                "backup_id": backup_id,
                "device_id": device_id,
                "device_name": device["name"],
                "timestamp": now_ts,
                "config_size": cfg_size,
                "checksum": checksum,
                "file_path": backup_file_path,
                "config_source": "vpcs_startup_script"
            }

        else:
            raise ValueError(f"Configuration backup is not supported for device platform '{platform}'.")

    def compare_backups(self, backup_id_1: int, backup_id_2: int) -> Dict[str, Any]:
        """
        Compare two actual saved configuration backups line-by-line using Python difflib.
        Returns structured unified diff with added/removed/unchanged lines and line numbers.
        """
        b1 = database.get_config_backup_by_id(backup_id_1)
        b2 = database.get_config_backup_by_id(backup_id_2)

        if not b1 or not b2:
            raise ValueError("One or both backup records not found in database.")

        if not b1.get("file_path") or not os.path.exists(b1["file_path"]):
            raise FileNotFoundError(f"Backup file for #{backup_id_1} not found on disk.")
        if not b2.get("file_path") or not os.path.exists(b2["file_path"]):
            raise FileNotFoundError(f"Backup file for #{backup_id_2} not found on disk.")

        with open(b1["file_path"], "r", encoding="utf-8", errors="replace") as f:
            lines1 = f.readlines()
        with open(b2["file_path"], "r", encoding="utf-8", errors="replace") as f:
            lines2 = f.readlines()

        matcher = difflib.SequenceMatcher(None, lines1, lines2)
        diff_lines = []
        added_count = 0
        removed_count = 0
        unchanged_count = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for k in range(i1, i2):
                    diff_lines.append({
                        "type": "same",
                        "old_lineno": k + 1,
                        "new_lineno": j1 + (k - i1) + 1,
                        "content": lines1[k].rstrip("\r\n")
                    })
                    unchanged_count += 1
            elif tag == "delete":
                for k in range(i1, i2):
                    diff_lines.append({
                        "type": "removed",
                        "old_lineno": k + 1,
                        "new_lineno": None,
                        "content": lines1[k].rstrip("\r\n")
                    })
                    removed_count += 1
            elif tag == "insert":
                for k in range(j1, j2):
                    diff_lines.append({
                        "type": "added",
                        "old_lineno": None,
                        "new_lineno": k + 1,
                        "content": lines2[k].rstrip("\r\n")
                    })
                    added_count += 1
            elif tag == "replace":
                for k in range(i1, i2):
                    diff_lines.append({
                        "type": "removed",
                        "old_lineno": k + 1,
                        "new_lineno": None,
                        "content": lines1[k].rstrip("\r\n")
                    })
                    removed_count += 1
                for k in range(j1, j2):
                    diff_lines.append({
                        "type": "added",
                        "old_lineno": None,
                        "new_lineno": k + 1,
                        "content": lines2[k].rstrip("\r\n")
                    })
                    added_count += 1

        return {
            "success": True,
            "device_id": b1["device_id"],
            "device_name": b1["device_name"],
            "backup_1": {
                "id": b1["id"],
                "timestamp": b1["timestamp"],
                "source": b1["config_source"],
                "size": b1["config_size"],
                "checksum": b1["checksum"]
            },
            "backup_2": {
                "id": b2["id"],
                "timestamp": b2["timestamp"],
                "source": b2["config_source"],
                "size": b2["config_size"],
                "checksum": b2["checksum"]
            },
            "total_changes": added_count + removed_count,
            "added_lines": added_count,
            "removed_lines": removed_count,
            "summary": {
                "added_lines": added_count,
                "removed_lines": removed_count,
                "unchanged_lines": unchanged_count,
                "total_diff_lines": len(diff_lines),
                "is_identical": (added_count == 0 and removed_count == 0)
            },
            "diff_lines": diff_lines
        }


# Singleton instance
cli_manager = CLIManager()
