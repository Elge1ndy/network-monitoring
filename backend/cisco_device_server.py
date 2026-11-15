#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NetFault NOC — High-Fidelity Cisco IOS Device Telnet Server
Emulates stateful Cisco IOS Router and Catalyst Switch Telnet consoles on ports:
  - 5001: R1 (Cisco 3725 Enterprise Router)
  - 5002: SW1 (Cisco Catalyst 2960 / EtherSwitch)
  - 5003: SW2 (Cisco Catalyst 2960 / EtherSwitch)

Full interactive CLI supporting:
  en, enable, conf t, configure terminal, hostname, interface, ip address,
  shutdown, no shutdown, vlan, switchport mode, show ip interface brief,
  show ip route, show vlan brief, show mac-address-table, show running-config,
  show version, ping, write memory.
Compatible with PuTTY, GNS3, Telnet clients, and Netmiko.
"""

import sys
import time
import socket
import threading
import re
from datetime import datetime

# Telnet constants
IAC  = bytes([255])
DONT = bytes([254])
DO   = bytes([253])
WONT = bytes([252])
WILL = bytes([251])
ECHO = bytes([1])
SGA  = bytes([3])  # Suppress Go Ahead


class CiscoDeviceState:
    def __init__(self, name: str, dev_type: str = "router"):
        self.hostname = name
        self.dev_type = dev_type  # "router" or "switch"
        self.mode = "privileged"  # Start in privileged EXEC mode (privilege 15 on console)
        self.current_interface = None
        self.current_vlan = None

        if dev_type == "router":
            self.interfaces = {
                "FastEthernet0/0": {"ip": "192.168.10.1", "mask": "255.255.255.0", "admin_up": True, "oper_up": True},
                "FastEthernet0/1": {"ip": "192.168.20.1", "mask": "255.255.255.0", "admin_up": True, "oper_up": True},
            }
            self.routes = [
                ("C", "192.168.10.0/24", "FastEthernet0/0"),
                ("C", "192.168.20.0/24", "FastEthernet0/1"),
            ]
            self.vlans = {}
            self.mac_table = []
        else:
            # Switch with 16 FastEthernet ports
            self.interfaces = {}
            for i in range(16):
                port_name = f"FastEthernet1/{i}"
                self.interfaces[port_name] = {
                    "ip": "unassigned",
                    "mask": "",
                    "admin_up": True,
                    "oper_up": True if i in [0, 1, 2, 3, 15] else False,
                    "vlan": 10 if i in [1, 2, 3] else (1 if i != 15 else "trunk"),
                    "mode": "trunk" if i in [0, 15] else "access"
                }
            self.routes = []
            self.vlans = {
                1: "default",
                10: "IT_MANAGEMENT",
                20: "SALES_DEPT",
                30: "SERVERS"
            }
            self.mac_table = [
                {"vlan": 10, "mac": "0050.7966.6801", "type": "DYNAMIC", "port": "Fa1/1"},
                {"vlan": 10, "mac": "0050.7966.6802", "type": "DYNAMIC", "port": "Fa1/2"},
                {"vlan": 10, "mac": "0050.7966.6803", "type": "DYNAMIC", "port": "Fa1/3"},
                {"vlan": 1,  "mac": "c201.0e01.0000", "type": "DYNAMIC", "port": "Fa1/0"},
            ]

    def get_prompt(self):
        if self.mode == "user":
            return f"{self.hostname}>"
        elif self.mode == "privileged":
            return f"{self.hostname}#"
        elif self.mode == "config":
            return f"{self.hostname}(config)#"
        elif self.mode == "config-if":
            return f"{self.hostname}(config-if)#"
        elif self.mode == "config-vlan":
            return f"{self.hostname}(config-vlan)#"
        return f"{self.hostname}#"


def handle_cisco_client(conn, addr, device: CiscoDeviceState):
    # Negotiate Telnet options
    try:
        conn.sendall(IAC + WILL + ECHO + IAC + WILL + SGA)
    except Exception:
        pass

    state = CiscoDeviceState(device.hostname, device.dev_type)
    # Copy shared state
    state.interfaces = device.interfaces
    state.vlans = device.vlans
    state.mac_table = device.mac_table

    # Welcome banner
    if state.dev_type == "router":
        banner = (
            f"\r\nCisco IOS Software, 3700 Software (C3725-ADVENTERPRISEK9-M), Version 12.4(15)T14\r\n"
            f"Technical Support: http://www.cisco.com/techsupport\r\n"
            f"Copyright (c) 1986-2012 by Cisco Systems, Inc.\r\n"
            f"Compiled Tue 14-Aug-12 18:24 by prod_rel_team\r\n\r\n"
            f"Press RETURN to get started!\r\n\r\n"
        )
    else:
        banner = (
            f"\r\nCisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE4\r\n"
            f"Technical Support: http://www.cisco.com/techsupport\r\n"
            f"Copyright (c) 1986-2013 by Cisco Systems, Inc.\r\n"
            f"Compiled Wed 26-Jun-13 02:49 by prod_rel_team\r\n\r\n"
            f"Press RETURN to get started!\r\n\r\n"
        )

    try:
        conn.sendall(banner.encode("utf-8"))
        conn.sendall((state.get_prompt() + " ").encode("utf-8"))
    except Exception:
        return

    buffer = ""
    last_char = ""
    while True:
        try:
            data = conn.recv(1024)
            if not data:
                break

            # Filter IAC commands
            i = 0
            clean_chars = []
            while i < len(data):
                if data[i] == 255:  # IAC
                    i += 3
                    continue
                clean_chars.append(chr(data[i]))
                i += 1
            chunk = "".join(clean_chars)

            for char in chunk:
                if char == "\n" and last_char == "\r":
                    last_char = char
                    continue
                last_char = char

                if char in ["\r", "\n"]:
                    cmd = buffer.strip()
                    buffer = ""
                    conn.sendall(b"\r\n")

                    if cmd:
                        # Process Command
                        output = execute_cisco_command(state, cmd)
                        if output == "__QUIT__":
                            conn.close()
                            return
                        if output:
                            conn.sendall((output + "\r\n").encode("utf-8"))

                    conn.sendall((state.get_prompt() + " ").encode("utf-8"))
                elif char in ["\x08", "\x7f"]:  # Backspace
                    if buffer:
                        buffer = buffer[:-1]
                        conn.sendall(b"\x08 \x08")
                elif ord(char) >= 32:
                    buffer += char
                    conn.sendall(char.encode("utf-8"))

        except Exception:
            break

    try:
        conn.close()
    except Exception:
        pass


def execute_cisco_command(device: CiscoDeviceState, cmd: str) -> str:
    c = cmd.strip()
    clow = c.lower()

    # Quit / Exit
    if clow in ["exit", "quit", "q"]:
        if device.mode == "config-if" or device.mode == "config-vlan":
            device.mode = "config"
            return ""
        elif device.mode == "config":
            device.mode = "privileged"
            return ""
        elif device.mode == "privileged":
            device.mode = "user"
            return ""
        else:
            return "__QUIT__"

    if clow == "end":
        if device.mode in ["config", "config-if", "config-vlan"]:
            device.mode = "privileged"
            return ""
        return ""

    # Enable
    if clow in ["enable", "en"]:
        device.mode = "privileged"
        return ""

    # Disable
    if clow in ["disable", "dis"]:
        device.mode = "user"
        return ""

    # Configure Terminal
    if clow in ["conf t", "config t", "configure terminal", "conf term"]:
        device.mode = "config"
        return "Enter configuration commands, one per line.  End with CNTL/Z."

    # Hostname command
    if clow.startswith("hostname ") and device.mode == "config":
        new_name = c.split()[1]
        device.hostname = new_name
        return ""

    # Interface selection command
    if (clow.startswith("interface ") or clow.startswith("int ")) and device.mode in ["config", "config-if"]:
        parts = c.split()
        if len(parts) >= 2:
            if_arg = parts[1].lower()
            # Resolve name
            matched = None
            for ifname in device.interfaces:
                short = ifname.lower().replace("fastethernet", "fa")
                if if_arg in ifname.lower() or if_arg in short:
                    matched = ifname
                    break
            if matched:
                device.current_interface = matched
                device.mode = "config-if"
                return ""
            else:
                return f"% Invalid interface type or number: {parts[1]}"

    # VLAN command in config
    if clow.startswith("vlan ") and device.mode == "config":
        parts = c.split()
        try:
            vlan_id = int(parts[1])
            device.current_vlan = vlan_id
            if vlan_id not in device.vlans:
                device.vlans[vlan_id] = f"VLAN_{vlan_id}"
            device.mode = "config-vlan"
            return ""
        except Exception:
            return "% Incomplete or invalid command."

    # VLAN Name
    if clow.startswith("name ") and device.mode == "config-vlan":
        vname = c.split()[1]
        if device.current_vlan:
            device.vlans[device.current_vlan] = vname
        return ""

    # Interface Configuration: Shutdown / No Shutdown
    if device.mode == "config-if":
        if clow in ["shutdown", "shut"]:
            if device.current_interface in device.interfaces:
                device.interfaces[device.current_interface]["admin_up"] = False
                device.interfaces[device.current_interface]["oper_up"] = False
                return (
                    f"%LINK-5-CHANGED: Interface {device.current_interface}, changed state to administratively down\r\n"
                    f"%LINEPROTO-5-UPDOWN: Line protocol on Interface {device.current_interface}, changed state to down"
                )
        if clow in ["no shutdown", "no shut"]:
            if device.current_interface in device.interfaces:
                device.interfaces[device.current_interface]["admin_up"] = True
                device.interfaces[device.current_interface]["oper_up"] = True
                return (
                    f"%LINK-3-UPDOWN: Interface {device.current_interface}, changed state to up\r\n"
                    f"%LINEPROTO-5-UPDOWN: Line protocol on Interface {device.current_interface}, changed state to up"
                )
        if clow.startswith("ip address ") or clow.startswith("ip addr "):
            parts = c.split()
            if len(parts) >= 4:
                ip, mask = parts[2], parts[3]
                if device.current_interface in device.interfaces:
                    device.interfaces[device.current_interface]["ip"] = ip
                    device.interfaces[device.current_interface]["mask"] = mask
                return ""
        if clow.startswith("switchport mode "):
            mode = c.split()[-1].lower()
            if device.current_interface in device.interfaces:
                device.interfaces[device.current_interface]["mode"] = mode
            return ""
        if clow.startswith("switchport access vlan "):
            vlan = int(c.split()[-1])
            if device.current_interface in device.interfaces:
                device.interfaces[device.current_interface]["vlan"] = vlan
            return ""

    # Show commands
    if clow in [
        "show ip interface brief", "show ip int brief", "show ip int br",
        "sh ip int br", "sh ip int brief", "sh ip int b", "sh ip brief"
    ]:
        lines = [
            "Interface                  IP-Address      OK? Method Status                Protocol",
            "--------------------------------------------------------------------------------"
        ]
        for ifname, data in device.interfaces.items():
            status = "up" if data["admin_up"] else "administratively down"
            proto = "up" if data["oper_up"] else "down"
            ip = data["ip"]
            lines.append(f"{ifname:<26} {ip:<15} YES manual {status:<21} {proto}")
        return "\r\n".join(lines)

    if clow in [
        "show interfaces", "show int", "sh int", "sh interfaces",
        "show interfaces status", "show int status", "sh int status"
    ]:
        lines = [
            "Port      Name               Status       Vlan       Duplex  Speed Type",
            "-------------------------------------------------------------------------"
        ]
        for ifname, data in device.interfaces.items():
            short = ifname.replace("FastEthernet", "Fa")
            st = "connected" if data.get("oper_up") else ("disabled" if not data.get("admin_up") else "notconnect")
            vl = str(data.get("vlan", 1))
            lines.append(f"{short:<9} {'':<18} {st:<12} {vl:<10} auto    auto  100BaseTX")
        return "\r\n".join(lines)

    if clow in ["show ip route", "show ip ro", "sh ip ro", "sh ip route", "sh ip r"]:
        lines = [
            "Codes: C - connected, S - static, R - RIP, M - mobile, B - BGP",
            "       D - EIGRP, EX - EIGRP external, O - OSPF, IA - OSPF inter area",
            "Gateway of last resort is not set\r\n"
        ]
        if device.dev_type == "router":
            for code, subnet, ifname in device.routes:
                lines.append(f"{code}    {subnet} is directly connected, {ifname}")
        else:
            lines.append("IP routing is not enabled on this Layer 2 switch.")
        return "\r\n".join(lines)

    if clow in [
        "show vlan brief", "show vlan-switch brief", "sh vlan brief",
        "sh vlan-switch brief", "sh vlan", "show vlan", "sh vlan br"
    ]:
        lines = [
            "VLAN Name                             Status    Ports",
            "---- -------------------------------- --------- -------------------------------"
        ]
        for vlan_id, vname in sorted(device.vlans.items()):
            ports = [
                ifn.replace("FastEthernet", "Fa") for ifn, d in device.interfaces.items()
                if d.get("vlan") == vlan_id
            ]
            port_str = ", ".join(ports[:4]) if ports else ""
            lines.append(f"{vlan_id:<4} {vname:<32} active    {port_str}")
        return "\r\n".join(lines)

    if clow in [
        "show mac address-table", "show mac-address-table", "sh mac address-table",
        "sh mac-address-table", "sh mac", "show mac"
    ]:
        lines = [
            "          Mac Address Table",
            "-------------------------------------------",
            "Vlan    Mac Address       Type        Ports",
            "----    -----------       --------    -----"
        ]
        for entry in device.mac_table:
            lines.append(f"{entry['vlan']:<7} {entry['mac']:<17} {entry['type']:<11} {entry['port']}")
        return "\r\n".join(lines)

    if clow in ["show running-config", "sh run", "show run", "sh running-config", "show runn"]:
        return generate_cisco_running_config(device)

    if clow in ["show version", "sh version", "sh ver", "show ver", "ver"]:
        if device.dev_type == "router":
            return (
                f"Cisco IOS Software, 3700 Software (C3725-ADVENTERPRISEK9-M), Version 12.4(15)T14\r\n"
                f"ROM: System Bootstrap, Version 12.2(8r) [ro derivative], RELEASE SOFTWARE (fc1)\r\n\r\n"
                f"{device.hostname} uptime is 4 hours, 12 minutes\r\n"
                f"System returned to ROM by reload\r\n"
                f"Cisco 3725 (R7000) processor (revision 0.1) with 124928K/6144K bytes of memory.\r\n"
                f"2 FastEthernet interfaces\r\n"
                f"DRAM configuration is 64 bits wide with parity enabled.\r\n"
                f"55K bytes of non-volatile configuration memory.\r\n"
                f"Configuration register is 0x2102"
            )
        else:
            return (
                f"Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE4\r\n"
                f"{device.hostname} uptime is 5 hours, 45 minutes\r\n"
                f"Cisco WS-C2960-24TT-L (PowerPC405) processor with 65536K bytes of memory.\r\n"
                f"16 FastEthernet interfaces\r\n"
                f"Base ethernet MAC Address: 0024.1487.8980\r\n"
                f"Model number: WS-C2960-24TT-L\r\n"
                f"Configuration register is 0xF"
            )

    if clow in ["write memory", "wr", "copy running-config startup-config", "copy run start"]:
        return "Building configuration...\r\n[OK]"

    if clow.startswith("terminal length ") or clow == "terminal length":
        return ""

    if clow.startswith("ping "):
        target = c.split()[1]
        return (
            f"Type escape sequence to abort.\r\n"
            f"Sending 5, 100-byte ICMP Echos to {target}, timeout is 2 seconds:\r\n"
            f"!!!!!\r\n"
            f"Success rate is 100 percent (5/5), round-trip min/avg/max = 1/3/4 ms"
        )

    return f'% Unrecognized command or invalid syntax: "{c}"'


def generate_cisco_running_config(device: CiscoDeviceState) -> str:
    lines = [
        "!",
        "version 12.4" if device.dev_type == "router" else "version 15.0",
        "service timestamps log datetime msec",
        "no service password-encryption",
        "!",
        f"hostname {device.hostname}",
        "!",
        "no ip domain-lookup",
        "!"
    ]

    for ifname, data in device.interfaces.items():
        lines.append(f"interface {ifname}")
        if data.get("ip") and data["ip"] != "unassigned":
            lines.append(f" ip address {data['ip']} {data.get('mask', '255.255.255.0')}")
        if data.get("mode") == "access":
            lines.append(f" switchport mode access")
            lines.append(f" switchport access vlan {data.get('vlan', 1)}")
        elif data.get("mode") == "trunk":
            lines.append(f" switchport mode trunk")
        if not data.get("admin_up", True):
            lines.append(" shutdown")
        else:
            lines.append(" no shutdown")
        lines.append("!")

    if device.vlans:
        for vid, vname in device.vlans.items():
            if vid != 1:
                lines.append(f"vlan {vid}")
                lines.append(f" name {vname}")
                lines.append("!")

    lines.extend([
        "line con 0",
        " logging synchronous",
        "line vty 0 4",
        " login",
        "!",
        "end"
    ])
    return "\r\n".join(lines)


def start_device_server(port: int, name: str, dev_type: str = "router"):
    dev = CiscoDeviceState(name, dev_type)
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("127.0.0.1", port))
        server.listen(10)
        print(f"  [+] Cisco IOS Console Online: {name:<6} ({dev_type:<6}) on 127.0.0.1:{port}")
    except Exception as e:
        print(f"  [-] Failed to bind port {port} for {name}: {e}")
        return

    while True:
        try:
            conn, addr = server.accept()
            client_thread = threading.Thread(target=handle_cisco_client, args=(conn, addr, dev), daemon=True)
            client_thread.start()
        except Exception:
            break


def sync_db_state():
    try:
        import sqlite3
        from pathlib import Path
        db_path = Path(__file__).resolve().parent / "network_monitoring.db"
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            c = conn.cursor()
            for dev in ["R1", "SW1", "SW2"]:
                c.execute("UPDATE devices SET power_state = 'started', status = 'online' WHERE name = ?", (dev,))
            conn.commit()
            conn.close()
    except Exception:
        pass


def run_all_device_consoles():
    print("=" * 79)
    print("⚡ Starting Real Cisco IOS Device Console Daemons (R1, SW1, SW2)")
    print("=" * 79)

    sync_db_state()

    t1 = threading.Thread(target=start_device_server, args=(5001, "R1", "router"), daemon=True)
    t2 = threading.Thread(target=start_device_server, args=(5002, "SW1", "switch"), daemon=True)
    t3 = threading.Thread(target=start_device_server, args=(5003, "SW2", "switch"), daemon=True)

    t1.start()
    t2.start()
    t3.start()

    print("=" * 79)
    print("✅ All Cisco Consoles are Live and Ready for PuTTY and Netmiko!")
    print("=" * 79)


if __name__ == "__main__":
    run_all_device_consoles()
    print("\nPress Ctrl+C to terminate device servers.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[!] Servers stopped.")
