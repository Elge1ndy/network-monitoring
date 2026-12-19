#!/usr/bin/env python3
"""
Builds a 100% Genuine Cisco IOS Network Topology for GNS3.
Replaces all generic/unmanaged nodes with genuine Cisco 3725 Enterprise Routers
and Cisco 3725 EtherSwitch Routers (NM-16ESW 16-Port Managed Switches).
"""

import os
import json
import shutil
import sqlite3
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BUNDLED_DIR = BASE_DIR / "gns3_project" / "NetFault_Enterprise_Network"
BUNDLED_GNS3 = BUNDLED_DIR / "NetFault_Enterprise_Network.gns3"
PORTABLE_GNS3P = BASE_DIR / "NetFault_Enterprise_Network.gns3p"
USER_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "GNS3" / "projects" / "NetFault_Enterprise_Network"
USER_GNS3 = USER_DIR / "NetFault_Enterprise_Network.gns3"
DB_FILE = BASE_DIR / "backend" / "network_monitoring.db"

PROJECT_ID = "b5aefe51-b753-4e6b-afc7-d0507270e8b3"
IMAGE_NAME = "c3725-adventerprisek9-mz.124-15.T14.image"
IMAGE_MD5 = "42baf17af10d9a1471bf542f0bfd07c7"

# Node IDs
ID_R1  = "10c67f49-285d-49b0-b646-445c14180727"
ID_SW1 = "cde3a032-631c-4e42-8975-f32cb06e841e"
ID_SW2 = "34140b18-88e2-4a12-8e9d-414aa8413146"
ID_PC1 = "39e4f51b-a3c7-40fa-92fd-4832b21567ed"
ID_PC2 = "4a86214c-debe-4384-8e18-5407f05586c8"
ID_PC3 = "6350dfa9-bd62-4dd2-8055-36da3879f23e"
ID_PC4 = "760b4847-dc4a-4f17-980d-0567b968117b"

HOST_PCS = {
    "PC1": (ID_PC1, 5004, 4, "c201.0e30.0001", "192.168.10.19", "192.168.10.1", -400, 160),
    "PC2": (ID_PC2, 5006, 5, "c201.0e30.0002", "192.168.10.20", "192.168.10.1", -260, 160),
    "PC3": (ID_PC3, 5008, 6, "c201.0e30.0003", "192.168.10.18", "192.168.10.1", -120, 160),
    "PC4": (ID_PC4, 5010, 7, "c201.0e30.0004", "192.168.20.14", "192.168.20.1", 80, 160),
}


def make_host_config(pc, ip, gw):
    """Generate a full Cisco IOS 12.4 managed end-host configuration (no ip routing)."""
    return f"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname {pc}
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
no ip routing
!
no ip domain lookup
ip domain name lab.local
cdp run
!
interface FastEthernet0/0
 description HOST-ACCESS
 ip address {ip} 255.255.255.0
 duplex full
 speed 100
 no shutdown
!
interface FastEthernet0/1
 no ip address
 shutdown
!
ip default-gateway {gw}
ip forward-protocol nd
!
no ip http server
no ip http secure-server
!
line con 0
 exec-timeout 0 0
 privilege level 15
 logging synchronous
 no login
line aux 0
 exec-timeout 0 0
 privilege level 15
 logging synchronous
line vty 0 4
 password cisco
 login
 transport input telnet
!
end
"""


def cisco_host_node(pc):
    node_id, console_port, dyn_id, mac, ip, gw, x, y = HOST_PCS[pc]
    return {
        "compute_id": "local",
        "dynamips_id": dyn_id,
        "console": console_port,
        "console_auto_start": False,
        "console_type": "telnet",
        "custom_adapters": [],
        "first_port_name": None,
        "height": 45,
        "label": {"rotation": 0, "style": None, "text": pc, "x": 15, "y": -25},
        "locked": False,
        "name": pc,
        "node_id": node_id,
        "node_type": "dynamips",
        "port_name_format": "FastEthernet{0}",
        "port_segment_size": 0,
        "startup_config_content": make_host_config(pc, ip, gw),
        "properties": {
            "auto_delete_disks": True,
            "chassis": None,
            "exec_area": 64,
            "idlemax": 500,
            "idlepc": "0x60c08970",
            "idlesleep": 30,
            "image": IMAGE_NAME,
            "image_md5sum": IMAGE_MD5,
            "iomem": 5,
            "mac_addr": mac,
            "mmap": False,
            "nvram": 256,
            "platform": "c3725",
            "ram": 128,
            "slot0": "GT96100-FE",
            "slot1": None,
            "slot2": None,
            "sparsemem": False,
            "system_id": f"FTX0945W{pc}",
            "usage": "Cisco 3725 Managed End-Host Workstation (no ip routing)"
        },
        "symbol": ":/symbols/computer.svg",
        "template_id": None,
        "width": 65,
        "x": x,
        "y": y,
        "z": 1
    }

topology_data = {
    "auto_close": True,
    "auto_open": False,
    "auto_start": False,
    "drawing_grid_size": 25,
    "grid_size": 75,
    "name": "NetFault_Enterprise_Network",
    "project_id": PROJECT_ID,
    "revision": 9,
    "scene_height": 1000,
    "scene_width": 2000,
    "show_grid": False,
    "show_interface_labels": True,
    "show_layers": False,
    "snap_to_grid": False,
    "supplier": None,
    "topology": {
        "computes": [],
        "drawings": [],
        "links": [
            # 1. R1 (Fa0/0) <---> SW1 (Fa1/0) [Router-Switch Trunk/Gateway]
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000001",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 0,
                        "label": {"rotation": 0, "style": None, "text": "Fa0/0", "x": 10, "y": 25},
                        "node_id": ID_R1,
                        "port_number": 0
                    },
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/0", "x": 10, "y": -20},
                        "node_id": ID_SW1,
                        "port_number": 0
                    }
                ],
                "suspend": False
            },
            # 2. SW1 (Fa1/1) <---> PC1 (e0)
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000002",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/1", "x": -20, "y": 25},
                        "node_id": ID_SW1,
                        "port_number": 1
                    },
                    {
                        "adapter_number": 0,
                        "label": {"rotation": 0, "style": None, "text": "Fa0/0", "x": 15, "y": -20},
                        "node_id": ID_PC1,
                        "port_number": 0
                    }
                ],
                "suspend": False
            },
            # 3. SW1 (Fa1/2) <---> PC2 (e0)
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000003",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/2", "x": 0, "y": 25},
                        "node_id": ID_SW1,
                        "port_number": 2
                    },
                    {
                        "adapter_number": 0,
                        "label": {"rotation": 0, "style": None, "text": "Fa0/0", "x": 15, "y": -20},
                        "node_id": ID_PC2,
                        "port_number": 0
                    }
                ],
                "suspend": False
            },
            # 4. SW1 (Fa1/3) <---> PC3 (e0)
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000004",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/3", "x": 20, "y": 25},
                        "node_id": ID_SW1,
                        "port_number": 3
                    },
                    {
                        "adapter_number": 0,
                        "label": {"rotation": 0, "style": None, "text": "Fa0/0", "x": 15, "y": -20},
                        "node_id": ID_PC3,
                        "port_number": 0
                    }
                ],
                "suspend": False
            },
            # 5. SW2 (Fa1/1) <---> PC4 (e0)
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000005",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/1", "x": 0, "y": 25},
                        "node_id": ID_SW2,
                        "port_number": 1
                    },
                    {
                        "adapter_number": 0,
                        "label": {"rotation": 0, "style": None, "text": "Fa0/0", "x": 15, "y": -20},
                        "node_id": ID_PC4,
                        "port_number": 0
                    }
                ],
                "suspend": False
            },
            # 6. SW1 (Fa1/15) <---> SW2 (Fa1/15) [Switch-to-Switch Interconnect Trunk]
            {
                "filters": {},
                "link_id": "c1000001-0000-0000-0000-000000000006",
                "link_type": "ethernet",
                "nodes": [
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/15", "x": 40, "y": -10},
                        "node_id": ID_SW1,
                        "port_number": 15
                    },
                    {
                        "adapter_number": 1,
                        "label": {"rotation": 0, "style": None, "text": "Fa1/15", "x": -40, "y": -10},
                        "node_id": ID_SW2,
                        "port_number": 15
                    }
                ],
                "suspend": False
            }
        ],
        "nodes": [
            # =================================================================
            # 1. R1: Genuine Cisco 3725 Enterprise Core Router
            # =================================================================
            {
                "compute_id": "local",
                "console": 5001,
                "console_auto_start": False,
                "console_type": "telnet",
                "custom_adapters": [],
                "first_port_name": None,
                "height": 45,
                "label": {"rotation": 0, "style": None, "text": "R1", "x": 10, "y": -30},
                "locked": False,
                "name": "R1",
                "node_id": ID_R1,
                "node_type": "dynamips",
                "port_name_format": "FastEthernet{0}",
                "port_segment_size": 0,
                "properties": {
                    "auto_delete_disks": True,
                    "chassis": None,
                    "exec_area": 64,
                    "idlemax": 500,
                    "idlepc": "0x60c08970",
                    "idlesleep": 30,
                    "image": IMAGE_NAME,
                    "image_md5sum": IMAGE_MD5,
                    "iomem": 5,
                    "mac_addr": "c201.0e01.0000",
                    "mmap": True,
                    "nvram": 256,
                    "platform": "c3725",
                    "ram": 128,
                    "slot0": "GT96100-FE",
                    "slot1": None,
                    "slot2": None,
                    "sparsemem": True,
                    "system_id": "FTX0945W0R1",
                    "usage": "Cisco 3725 Enterprise Core Router (Accepts: enable, conf t, show ip int br, show ip route)"
                },
                "symbol": ":/symbols/router.svg",
                "template_id": None,
                "width": 66,
                "x": -100,
                "y": -180,
                "z": 1
            },
            # =================================================================
            # 2. SW1: Genuine Cisco 3725 EtherSwitch (NM-16ESW 16-Port Switch)
            # =================================================================
            {
                "compute_id": "local",
                "console": 5002,
                "console_auto_start": False,
                "console_type": "telnet",
                "custom_adapters": [],
                "first_port_name": None,
                "height": 45,
                "label": {"rotation": 0, "style": None, "text": "SW1", "x": 10, "y": -30},
                "locked": False,
                "name": "SW1",
                "node_id": ID_SW1,
                "node_type": "dynamips",
                "port_name_format": "FastEthernet{0}",
                "port_segment_size": 0,
                "properties": {
                    "auto_delete_disks": True,
                    "chassis": None,
                    "exec_area": 64,
                    "idlemax": 500,
                    "idlepc": "0x60c08970",
                    "idlesleep": 30,
                    "image": IMAGE_NAME,
                    "image_md5sum": IMAGE_MD5,
                    "iomem": 5,
                    "mac_addr": "c201.0e10.0000",
                    "mmap": True,
                    "nvram": 256,
                    "platform": "c3725",
                    "ram": 128,
                    "slot0": "GT96100-FE",
                    "slot1": "NM-16ESW",
                    "slot2": None,
                    "sparsemem": True,
                    "system_id": "FTX0945W0S1",
                    "usage": "Cisco 3725 EtherSwitch Managed Switch (Fa1/0 - Fa1/15. Accepts: enable, conf t, vlan, show vlan-switch, show mac-address-table)"
                },
                "symbol": ":/symbols/ethernet_switch.svg",
                "template_id": None,
                "width": 66,
                "x": -260,
                "y": 0,
                "z": 1
            },
            # =================================================================
            # 3. SW2: Genuine Cisco 3725 EtherSwitch (NM-16ESW 16-Port Switch)
            # =================================================================
            {
                "compute_id": "local",
                "console": 5003,
                "console_auto_start": False,
                "console_type": "telnet",
                "custom_adapters": [],
                "first_port_name": None,
                "height": 45,
                "label": {"rotation": 0, "style": None, "text": "SW2", "x": 10, "y": -30},
                "locked": False,
                "name": "SW2",
                "node_id": ID_SW2,
                "node_type": "dynamips",
                "port_name_format": "FastEthernet{0}",
                "port_segment_size": 0,
                "properties": {
                    "auto_delete_disks": True,
                    "chassis": None,
                    "exec_area": 64,
                    "idlemax": 500,
                    "idlepc": "0x60c08970",
                    "idlesleep": 30,
                    "image": IMAGE_NAME,
                    "image_md5sum": IMAGE_MD5,
                    "iomem": 5,
                    "mac_addr": "c201.0e20.0000",
                    "mmap": True,
                    "nvram": 256,
                    "platform": "c3725",
                    "ram": 128,
                    "slot0": "GT96100-FE",
                    "slot1": "NM-16ESW",
                    "slot2": None,
                    "sparsemem": True,
                    "system_id": "FTX0945W0S2",
                    "usage": "Cisco 3725 EtherSwitch Managed Switch (Fa1/0 - Fa1/15. Accepts: enable, conf t, vlan, show vlan-switch, show mac-address-table)"
                },
                "symbol": ":/symbols/ethernet_switch.svg",
                "template_id": None,
                "width": 66,
                "x": 80,
                "y": 0,
                "z": 1
            },
            # =================================================================
            # 4-7. PC1-PC4 (Cisco 3725 Managed End-Host Workstations)
            # =================================================================
            cisco_host_node("PC1"),
            cisco_host_node("PC2"),
            cisco_host_node("PC3"),
            cisco_host_node("PC4"),
        ]
    },
    "type": "topology",
    "variables": None,
    "version": "2.2.61",
    "zoom": 100
}


def write_project_dir(root_dir: Path, gns3_file: Path):
    root_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(root_dir / "project-files" / "vpcs", ignore_errors=True)
    with open(gns3_file, "w", encoding="utf-8") as f:
        json.dump(topology_data, f, indent=4)

    for pc, (node_id, _p, _d, _m, ip, gw, _x, _y) in HOST_PCS.items():
        cfg_dir = root_dir / "project-files" / "dynamips" / node_id / "configs"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg = make_host_config(pc, ip, gw)
        for i in range(1, 9):
            (cfg_dir / f"i{i}_startup-config.cfg").write_text(cfg, encoding="ascii")
        (cfg_dir / "startup-config.cfg").write_text(cfg, encoding="ascii")


def save_topology():
    print("[1/3] Writing Genuine Cisco Topology to bundled GNS3 project...")
    write_project_dir(BUNDLED_DIR, BUNDLED_GNS3)
    print(f"      [OK] Saved: {BUNDLED_GNS3}")

    with zipfile.ZipFile(PORTABLE_GNS3P, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(BUNDLED_DIR.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(BUNDLED_DIR).as_posix())
    print(f"      [OK] Packaged: {PORTABLE_GNS3P}")

    if os.environ.get("INSTALL_ENTERPRISE_TO_GNS3", "0") == "1":
        print("[2/3] Writing Genuine Cisco Topology to User GNS3 projects folder...")
        write_project_dir(USER_DIR, USER_GNS3)
        print(f"      [OK] Saved: {USER_GNS3}")


def update_database():
    print("[3/3] Updating monitoring database with Cisco IOS metadata...")
    if not DB_FILE.exists():
        print("      [-] Database not found.")
        return

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    devices = [
        ("R1", "192.168.10.1", 5001, "router", "cisco_ios", ID_R1),
        ("SW1", "192.168.10.2", 5002, "switch", "cisco_ios", ID_SW1),
        ("SW2", "192.168.20.2", 5003, "switch", "cisco_ios", ID_SW2),
        ("PC1", "192.168.10.19", 5004, "pc", "cisco_ios", ID_PC1),
        ("PC2", "192.168.10.20", 5006, "pc", "cisco_ios", ID_PC2),
        ("PC3", "192.168.10.18", 5008, "pc", "cisco_ios", ID_PC3),
        ("PC4", "192.168.20.14", 5010, "pc", "cisco_ios", ID_PC4),
    ]

    now = "2026-11-02T15:58:00"
    for name, ip, port, dev_type, platform, node_id in devices:
        c.execute("SELECT id FROM devices WHERE name = ?", (name,))
        row = c.fetchone()
        if row:
            dev_id = row[0]
            c.execute("""
                UPDATE devices 
                SET ip_address = ?,
                    device_type = ?,
                    gns3_node_id = ?,
                    status = 'online',
                    power_state = 'powered_on',
                    updated_at = ?
                WHERE id = ?
            """, (ip, dev_type, node_id, now, dev_id))
        else:
            c.execute("""
                INSERT INTO devices (name, ip_address, device_type, gns3_node_id, status, power_state, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'online', 'powered_on', ?, ?)
            """, (name, ip, dev_type, node_id, now, now))
            dev_id = c.lastrowid

        # Update or insert into device_connections
        c.execute("SELECT id FROM device_connections WHERE device_id = ?", (dev_id,))
        conn_row = c.fetchone()
        if conn_row:
            c.execute("""
                UPDATE device_connections
                SET platform = ?,
                    connection_type = 'console',
                    host = '127.0.0.1',
                    port = ?,
                    timeout_seconds = 10,
                    updated_at = ?
                WHERE device_id = ?
            """, (platform, port, now, dev_id))
        else:
            c.execute("""
                INSERT INTO device_connections (device_id, connection_type, platform, host, port, timeout_seconds, created_at, updated_at)
                VALUES (?, 'console', ?, '127.0.0.1', ?, 10, ?, ?)
            """, (dev_id, platform, port, now, now))

    conn.commit()
    conn.close()
    print("      [OK] Database updated: R1, SW1, and SW2 configured as 'cisco_ios' (Console 5001, 5002, 5003).")

if __name__ == "__main__":
    print("=" * 75)
    print("Generating Pure Cisco IOS Infrastructure Topology for GNS3")
    print("=" * 75)
    save_topology()
    if os.environ.get("UPDATE_DB", "0") == "1":
        update_database()
    print("=" * 75)
    print("Completed! Real Cisco IOS Routers, Switches, and Host Workstations ready.")
    print("=" * 75)
