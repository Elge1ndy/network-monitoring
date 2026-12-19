#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds a fresh GNS3 lab: 2 routers, 2 switches, 1 firewall, 6 PCs.

Topology
    PC1/PC2 (VLAN 10) + PC3 (VLAN 20) --> SW1 --> R1 --> FW1
    PC4/PC5 (VLAN 30) + PC6 (VLAN 40) --> SW2 --> R2 --> FW1
    SW1 <==== 802.1Q trunk ====> SW2

Firewall is a Cisco IOS router (c3725) acting as the edge device with
ACLs (Guest VLAN 40 is blocked from internal VLANs 10/20/30).
"""

import json
import os
import shutil
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LAB_NAME = "New_Lab_2R2S1FW6PC"
BUNDLED_DIR = BASE_DIR / "gns3_project" / LAB_NAME
USER_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "GNS3" / "projects" / LAB_NAME

PROJECT_ID = "f2b7c9a1-4d55-4c8e-9f10-2a6b7c8d9e01"
IMAGE_NAME = "c3725-adventerprisek9-mz.124-15.T14.image"
IMAGE_MD5 = "42baf17af10d9a1471bf542f0bfd07c7"

ID = {
    "R1": "a1000001-0000-0000-0000-000000000001",
    "R2": "a1000001-0000-0000-0000-000000000002",
    "SW1": "a1000001-0000-0000-0000-000000000003",
    "SW2": "a1000001-0000-0000-0000-000000000004",
    "FW1": "a1000001-0000-0000-0000-000000000005",
    "PC1": "a1000001-0000-0000-0000-000000000011",
    "PC2": "a1000001-0000-0000-0000-000000000012",
    "PC3": "a1000001-0000-0000-0000-000000000013",
    "PC4": "a1000001-0000-0000-0000-000000000014",
    "PC5": "a1000001-0000-0000-0000-000000000015",
    "PC6": "a1000001-0000-0000-0000-000000000016",
}

LABEL_STYLE = (
    "font-family: TypeWriter;font-size: 10.0;font-weight: bold;"
    "fill: #000000;fill-opacity: 1.0;"
)


# --------------------------------------------------------------------------
# Startup configurations (written to project-files/dynamips/<node>/configs)
# --------------------------------------------------------------------------

CONFIGS = {
    "FW1": r"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname FW1
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
ip cef
!
no ip domain lookup
ip domain name lab.local
!
interface FastEthernet0/0
 description LINK-TO-R1
 ip address 10.0.12.1 255.255.255.252
 ip access-group INSIDE-IN in
 duplex auto
 speed auto
 no shutdown
!
interface FastEthernet0/1
 description LINK-TO-R2
 ip address 10.0.13.1 255.255.255.252
 ip access-group INSIDE-IN-2 in
 duplex auto
 speed auto
 no shutdown
!
router ospf 1
 router-id 1.1.1.1
 log-adjacency-changes
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.13.0 0.0.0.3 area 0
!
ip forward-protocol nd
!
! Site A (VLAN10/VLAN20) may reach everything except Guest VLAN40.
! Denies must be listed BEFORE the ICMP/permit rules.
ip access-list extended INSIDE-IN
 permit ospf any any
 deny   ip 192.168.40.0 0.0.0.255 192.168.10.0 0.0.0.255
 deny   ip 192.168.40.0 0.0.0.255 192.168.20.0 0.0.0.255
 permit ip any any
!
! Site B (VLAN30/VLAN40) may reach everything except internal VLANs 10/20/30.
ip access-list extended INSIDE-IN-2
 permit ospf any any
 deny   ip 192.168.40.0 0.0.0.255 192.168.10.0 0.0.0.255
 deny   ip 192.168.40.0 0.0.0.255 192.168.20.0 0.0.0.255
 deny   ip 192.168.40.0 0.0.0.255 192.168.30.0 0.0.0.255
 permit ip any any
!
no ip http server
no ip http secure-server
!
banner motd ^C
********************************************************
*  FW1 - Edge Firewall/Router - Authorized Access Only *
********************************************************
^C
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
""",
    "R1": r"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname R1
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
ip cef
!
no ip domain lookup
ip domain name lab.local
!
interface FastEthernet0/0
 description LINK-TO-FW1
 ip address 10.0.12.2 255.255.255.252
 duplex auto
 speed auto
 no shutdown
!
interface FastEthernet0/1
 description TRUNK-TO-SW1 (802.1Q)
 no ip address
 duplex full
 speed 100
 no shutdown
!
interface FastEthernet0/1.10
 description VLAN10-USERS
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 no shutdown
!
interface FastEthernet0/1.20
 description VLAN20-SERVERS
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
 no shutdown
!
interface FastEthernet0/1.99
 description VLAN99-MGMT
 encapsulation dot1Q 99 native
 ip address 192.168.99.1 255.255.255.0
 no shutdown
!
router ospf 1
 router-id 2.2.2.2
 log-adjacency-changes
 network 10.0.12.0 0.0.0.3 area 0
 network 192.168.10.0 0.0.0.255 area 0
 network 192.168.20.0 0.0.0.255 area 0
 network 192.168.99.0 0.0.0.255 area 0
 passive-interface FastEthernet0/1.99
!
ip forward-protocol nd
!
ip dhcp excluded-address 192.168.10.1 192.168.10.10
ip dhcp excluded-address 192.168.20.1 192.168.20.10
!
ip dhcp pool VLAN10
 network 192.168.10.0 255.255.255.0
 default-router 192.168.10.1
 dns-server 8.8.8.8
 domain-name lab.local
!
ip dhcp pool VLAN20
 network 192.168.20.0 255.255.255.0
 default-router 192.168.20.1
 dns-server 8.8.8.8
 domain-name lab.local
!
no ip http server
no ip http secure-server
!
banner motd ^C
*****************************************
*  R1 - Site A Router - Authorized Only  *
*****************************************
^C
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
""",
    "R2": r"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname R2
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
ip cef
!
no ip domain lookup
ip domain name lab.local
!
interface FastEthernet0/0
 description LINK-TO-FW1
 ip address 10.0.13.2 255.255.255.252
 duplex auto
 speed auto
 no shutdown
!
interface FastEthernet0/1
 description TRUNK-TO-SW2 (802.1Q)
 no ip address
 duplex full
 speed 100
 no shutdown
!
interface FastEthernet0/1.30
 description VLAN30-USERS
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0
 no shutdown
!
interface FastEthernet0/1.40
 description VLAN40-GUEST
 encapsulation dot1Q 40
 ip address 192.168.40.1 255.255.255.0
 ip access-group GUEST-IN in
 no shutdown
!
interface FastEthernet0/1.99
 description VLAN99-MGMT
 encapsulation dot1Q 99 native
 ip address 192.168.99.2 255.255.255.0
 no shutdown
!
router ospf 1
 router-id 3.3.3.3
 log-adjacency-changes
 network 10.0.13.0 0.0.0.3 area 0
 network 192.168.30.0 0.0.0.255 area 0
 network 192.168.40.0 0.0.0.255 area 0
 network 192.168.99.0 0.0.0.255 area 0
 passive-interface FastEthernet0/1.99
!
ip forward-protocol nd
!
! Guest VLAN40 must not reach any internal VLAN, locally or through FW1.
ip access-list extended GUEST-IN
 deny   ip any 192.168.10.0 0.0.0.255
 deny   ip any 192.168.20.0 0.0.0.255
 deny   ip any 192.168.30.0 0.0.0.255
 permit ip any any
!
ip dhcp excluded-address 192.168.30.1 192.168.30.10
ip dhcp excluded-address 192.168.40.1 192.168.40.10
!
ip dhcp pool VLAN30
 network 192.168.30.0 255.255.255.0
 default-router 192.168.30.1
 dns-server 8.8.8.8
 domain-name lab.local
!
ip dhcp pool VLAN40
 network 192.168.40.0 255.255.255.0
 default-router 192.168.40.1
 dns-server 8.8.8.8
 domain-name lab.local
!
no ip http server
no ip http secure-server
!
banner motd ^C
*****************************************
*  R2 - Site B Router - Authorized Only  *
*****************************************
^C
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
""",
    "SW1": r"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname SW1
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
ip cef
!
no ip domain lookup
ip domain name lab.local
!
spanning-tree mode pvst
spanning-tree extend system-id
!
vlan 10
 name USERS_A
!
vlan 20
 name SERVERS_A
!
vlan 30
 name USERS_B
!
vlan 40
 name GUEST_B
!
vlan 99
 name MGMT
!
interface FastEthernet0/0
 no ip address
 shutdown
!
interface FastEthernet0/1
 no ip address
 shutdown
!
interface FastEthernet1/0
 description TRUNK-TO-R1
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,40,99
 duplex full
 speed 100
!
interface FastEthernet1/1
 description PC1-VLAN10
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 duplex full
 speed 100
!
interface FastEthernet1/2
 description PC2-VLAN10
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 duplex full
 speed 100
!
interface FastEthernet1/3
 description PC3-VLAN20
 switchport mode access
 switchport access vlan 20
 spanning-tree portfast
 duplex full
 speed 100
!
interface range FastEthernet1/4 - 14
 switchport mode access
 switchport access vlan 10
 shutdown
!
interface FastEthernet1/15
 description TRUNK-TO-SW2
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,40,99
 duplex full
 speed 100
!
interface Vlan1
 no ip address
 shutdown
!
interface Vlan99
 description MANAGEMENT
 ip address 192.168.99.11 255.255.255.0
 no shutdown
!
ip default-gateway 192.168.99.1
ip forward-protocol nd
!
no ip http server
no ip http secure-server
!
banner motd ^C
*********************************
*  SW1 - Site A Switch - Lab    *
*********************************
^C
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
""",
    "SW2": r"""!
version 12.4
service timestamps debug datetime msec
service timestamps log datetime msec
service password-encryption
!
hostname SW2
!
enable secret cisco
!
no aaa new-model
memory-size iomem 5
ip cef
!
no ip domain lookup
ip domain name lab.local
!
spanning-tree mode pvst
spanning-tree extend system-id
!
vlan 10
 name USERS_A
!
vlan 20
 name SERVERS_A
!
vlan 30
 name USERS_B
!
vlan 40
 name GUEST_B
!
vlan 99
 name MGMT
!
interface FastEthernet0/0
 no ip address
 shutdown
!
interface FastEthernet0/1
 no ip address
 shutdown
!
interface FastEthernet1/0
 description TRUNK-TO-R2
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,40,99
 duplex full
 speed 100
!
interface FastEthernet1/1
 description PC4-VLAN30
 switchport mode access
 switchport access vlan 30
 spanning-tree portfast
 duplex full
 speed 100
!
interface FastEthernet1/2
 description PC5-VLAN30
 switchport mode access
 switchport access vlan 30
 spanning-tree portfast
 duplex full
 speed 100
!
interface FastEthernet1/3
 description PC6-VLAN40
 switchport mode access
 switchport access vlan 40
 spanning-tree portfast
 duplex full
 speed 100
!
interface range FastEthernet1/4 - 14
 switchport mode access
 switchport access vlan 30
 shutdown
!
interface FastEthernet1/15
 description TRUNK-TO-SW1
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 99
 switchport trunk allowed vlan 10,20,30,40,99
 duplex full
 speed 100
!
interface Vlan1
 no ip address
 shutdown
!
interface Vlan99
 description MANAGEMENT
 ip address 192.168.99.12 255.255.255.0
 no shutdown
!
ip default-gateway 192.168.99.2
ip forward-protocol nd
!
no ip http server
no ip http secure-server
!
banner motd ^C
*********************************
*  SW2 - Site B Switch - Lab    *
*********************************
^C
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
""",
}

# PC -> (VLAN, IP, gateway, switch, switch port)
PCS = {
    "PC1": ("10", "192.168.10.11", "192.168.10.1", "SW1", 1),
    "PC2": ("10", "192.168.10.12", "192.168.10.1", "SW1", 2),
    "PC3": ("20", "192.168.20.11", "192.168.20.1", "SW1", 3),
    "PC4": ("30", "192.168.30.11", "192.168.30.1", "SW2", 1),
    "PC5": ("30", "192.168.30.12", "192.168.30.1", "SW2", 2),
    "PC6": ("40", "192.168.40.11", "192.168.40.1", "SW2", 3),
}

CONSOLES = {
    "FW1": 5001, "R1": 5002, "R2": 5003, "SW1": 5004, "SW2": 5005,
    "PC1": 5006, "PC2": 5007, "PC3": 5008, "PC4": 5009, "PC5": 5010, "PC6": 5011,
}

MAC = {
    "R1": "c201.0e01.0001", "R2": "c201.0e02.0002",
    "SW1": "c201.0e10.0003", "SW2": "c201.0e20.0004",
    "FW1": "c201.0e00.0005",
    "PC1": "c201.0e30.0011", "PC2": "c201.0e30.0012", "PC3": "c201.0e30.0013",
    "PC4": "c201.0e30.0014", "PC5": "c201.0e30.0015", "PC6": "c201.0e30.0016",
}

POSITIONS = {
    "FW1": (-150, -320), "R1": (-420, -140), "R2": (120, -140),
    "SW1": (-520, 60), "SW2": (220, 60),
    "PC1": (-760, 280), "PC2": (-600, 280), "PC3": (-440, 280),
    "PC4": (140, 280), "PC5": (300, 280), "PC6": (460, 280),
}

# Deterministic Dynamips instance IDs so the startup config files
# configs/i<N>_startup-config.cfg are found after the project is opened.
DYN_ID = {
    "FW1": 1, "R1": 2, "R2": 3, "SW1": 4, "SW2": 5,
    "PC1": 6, "PC2": 7, "PC3": 8, "PC4": 9, "PC5": 10, "PC6": 11,
}


def make_host_config(pc, vlan, ip, gw):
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
 description HOST-VLAN{vlan}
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
banner motd ^C
****************************************************
*  {pc} - Cisco IOS Managed Workstation (VLAN {vlan})  *
****************************************************
^C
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


def dynamips_node(name, slot1=None, symbol=":/symbols/router.svg"):
    x, y = POSITIONS[name]
    return {
        "compute_id": "local",
        "dynamips_id": DYN_ID[name],
        "console": CONSOLES[name],
        "console_auto_start": False,
        "console_type": "telnet",
        "custom_adapters": [],
        "first_port_name": None,
        "height": 45,
        "label": {"rotation": 0, "style": LABEL_STYLE, "text": name, "x": 10, "y": -30},
        "locked": False,
        "name": name,
        "node_id": ID[name],
        "node_type": "dynamips",
        "port_name_format": "FastEthernet{0}",
        "port_segment_size": 0,
        "startup_config_content": CONFIGS[name],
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
            "mac_addr": MAC[name],
            "mmap": False,
            "nvram": 256,
            "platform": "c3725",
            "ram": 128,
            "slot0": "GT96100-FE",
            "slot1": slot1,
            "slot2": None,
            "sparsemem": False,
            "system_id": "FTX0945W%s" % name,
            "usage": "Cisco 3725 (accepts enable, conf t, show ip int br, show ip route)",
        },
        "symbol": symbol,
        "template_id": None,
        "width": 66,
        "x": x,
        "y": y,
        "z": 1,
    }


def cisco_host_node(name):
    x, y = POSITIONS[name]
    vlan, ip, gw, _sw, _port = PCS[name]
    return {
        "compute_id": "local",
        "dynamips_id": DYN_ID[name],
        "console": CONSOLES[name],
        "console_auto_start": False,
        "console_type": "telnet",
        "custom_adapters": [],
        "first_port_name": None,
        "height": 45,
        "label": {"rotation": 0, "style": LABEL_STYLE, "text": name, "x": 15, "y": -25},
        "locked": False,
        "name": name,
        "node_id": ID[name],
        "node_type": "dynamips",
        "port_name_format": "FastEthernet{0}",
        "port_segment_size": 0,
        "startup_config_content": make_host_config(name, vlan, ip, gw),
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
            "mac_addr": MAC[name],
            "mmap": False,
            "nvram": 256,
            "platform": "c3725",
            "ram": 128,
            "slot0": "GT96100-FE",
            "slot1": None,
            "slot2": None,
            "sparsemem": False,
            "system_id": "FTX0945W%s" % name,
            "usage": "Cisco 3725 Managed End-Host Workstation (no ip routing)",
        },
        "symbol": ":/symbols/computer.svg",
        "template_id": None,
        "width": 65,
        "x": x,
        "y": y,
        "z": 1,
    }


def link(idx, n1, a1, p1, l1, n2, a2, p2, l2):
    return {
        "filters": {},
        "link_id": "b1000001-0000-0000-0000-%012d" % idx,
        "link_type": "ethernet",
        "nodes": [
            {
                "adapter_number": a1,
                "label": {"rotation": 0, "style": LABEL_STYLE, "text": l1, "x": 0, "y": -10},
                "node_id": ID[n1],
                "port_number": p1,
            },
            {
                "adapter_number": a2,
                "label": {"rotation": 0, "style": LABEL_STYLE, "text": l2, "x": 0, "y": -10},
                "node_id": ID[n2],
                "port_number": p2,
            },
        ],
        "suspend": False,
    }


def build_topology():
    links = [
        link(1, "FW1", 0, 0, "Fa0/0", "R1", 0, 0, "Fa0/0"),
        link(2, "FW1", 0, 1, "Fa0/1", "R2", 0, 0, "Fa0/0"),
        link(3, "R1", 0, 1, "Fa0/1", "SW1", 1, 0, "Fa1/0"),
        link(4, "R2", 0, 1, "Fa0/1", "SW2", 1, 0, "Fa1/0"),
        link(5, "SW1", 1, 15, "Fa1/15", "SW2", 1, 15, "Fa1/15"),
    ]
    n = 6
    for pc, (vlan, ip, gw, sw, port) in PCS.items():
        links.append(link(n, sw, 1, port, "Fa1/%d" % port, pc, 0, 0, "Fa0/0"))
        n += 1

    nodes = [
        dynamips_node("FW1", None, ":/symbols/firewall.svg"),
        dynamips_node("R1", None, ":/symbols/router.svg"),
        dynamips_node("R2", None, ":/symbols/router.svg"),
        dynamips_node("SW1", "NM-16ESW", ":/symbols/ethernet_switch.svg"),
        dynamips_node("SW2", "NM-16ESW", ":/symbols/ethernet_switch.svg"),
    ]
    nodes += [cisco_host_node(pc) for pc in PCS]

    return {
        "auto_close": True,
        "auto_open": False,
        "auto_start": False,
        "drawing_grid_size": 25,
        "grid_size": 75,
        "name": LAB_NAME,
        "project_id": PROJECT_ID,
        "revision": 10,
        "scene_height": 1000,
        "scene_width": 2200,
        "show_grid": False,
        "show_interface_labels": True,
        "show_layers": False,
        "snap_to_grid": False,
        "supplier": None,
        "topology": {"computes": [], "drawings": [], "links": links, "nodes": nodes},
        "type": "topology",
        "variables": None,
        "version": "2.2.61",
        "zoom": 100,
    }


def write_project(root):
    root.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(root / "project-files" / "vpcs", ignore_errors=True)
    (root / (LAB_NAME + ".gns3")).write_text(
        json.dumps(build_topology(), indent=4), encoding="utf-8"
    )

    all_configs = dict(CONFIGS)
    for pc, (vlan, ip, gw, _sw, _port) in PCS.items():
        all_configs[pc] = make_host_config(pc, vlan, ip, gw)

    for name, cfg in all_configs.items():
        cfg_dir = root / "project-files" / "dynamips" / ID[name] / "configs"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        # GNS3 looks for i<N>_startup-config.cfg where N is the dynamips ID.
        # Seed all slots to stay compatible if the ID is re-assigned on load.
        for i in range(1, 13):
            (cfg_dir / ("i%d_startup-config.cfg" % i)).write_text(cfg, encoding="ascii")
        (cfg_dir / "startup-config.cfg").write_text(cfg, encoding="ascii")


def write_portable(source, destination):
    """Create a .gns3p archive that can be imported in GNS3."""
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(source.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(source).as_posix())


def main():
    print("=" * 70)
    print("Building GNS3 lab: 2 routers + 2 switches + 1 firewall + 6 PCs")
    print("=" * 70)
    write_project(BUNDLED_DIR)
    print("  [OK] %s" % BUNDLED_DIR)

    portable = BASE_DIR / (LAB_NAME + ".gns3p")
    write_portable(BUNDLED_DIR, portable)
    print("  [OK] %s" % portable)

    if os.environ.get("INSTALL_TO_GNS3", "1") == "1":
        write_project(USER_DIR)
        print("  [OK] %s" % USER_DIR)

    print("=" * 70)
    print("Open GNS3 -> File -> Open project -> %s.gns3" % LAB_NAME)
    print("or import %s.gns3p" % LAB_NAME)
    print("=" * 70)


if __name__ == "__main__":
    main()

