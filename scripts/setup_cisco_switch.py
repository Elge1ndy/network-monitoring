#!/usr/bin/env python3
"""
NetFault NOC — Cisco IOS Infrastructure Automation Tool
Automatically transforms the GNS3 topology and backend database to use
genuine Cisco IOS Routers and Managed Switches (Cisco 3725 + NM-16ESW EtherSwitch modules).
Provides identical experience to Cisco Packet Tracer CLI with real live IOS execution!
"""

import os
import sys
import json
import shutil
import hashlib
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"
GNS3_IMAGES_DIR = Path(os.environ.get("USERPROFILE", "C:/Users/saide")) / "GNS3" / "images" / "IOS"
TOPOLOGY_FILE = BASE_DIR / "gns3_project" / "NetFault_Enterprise_Network" / "NetFault_Enterprise_Network.gns3"
DB_FILE = BASE_DIR / "backend" / "network_monitoring.db"
GNS3_CONTROLLER_INI = Path(os.environ.get("APPDATA", "C:/Users/saide/AppData/Roaming")) / "GNS3" / "2.2" / "gns3_controller.ini"

KNOWN_IMAGES = [
    "c3725-adventerprisek9-mz.124-15.T14.image",
    "c3725-adventerprisek9-mz.124-15.T14.bin",
    "c3725-adventerprisek9-mz.124-15.T10.image",
    "c3725-adventerprisek9-mz.124-15.T10.bin",
    "c3640-jk9s-mz.124-13b.image",
    "c3640-jk9s-mz.124-13b.bin",
    "c2691-adventerprisek9-mz.124-15.T14.image",
    "c2691-adventerprisek9-mz.124-15.T14.bin"
]

def md5_file(filepath: Path) -> str:
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def find_ios_image(custom_path: str = None) -> Path:
    if custom_path:
        p = Path(custom_path)
        if p.is_file():
            return p
        print(f"[-] Specified image file not found: {custom_path}")

    # Search in project images dir
    if IMAGES_DIR.exists():
        for f in IMAGES_DIR.glob("*"):
            if f.suffix.lower() in [".image", ".bin", ""]:
                if any(x in f.name.lower() for x in ["c3725", "3725", "c3640", "c2691", "c7200"]):
                    return f
        # Any .bin or .image > 10MB
        for f in IMAGES_DIR.glob("*"):
            if f.is_file() and f.stat().st_size > 10 * 1024 * 1024:
                return f

    # Search in GNS3 images dir
    if GNS3_IMAGES_DIR.exists():
        for f in GNS3_IMAGES_DIR.glob("*"):
            if f.suffix.lower() in [".image", ".bin", ""]:
                if any(x in f.name.lower() for x in ["c3725", "3725", "c3640", "c2691", "c7200"]):
                    return f

    return None

def update_topology(image_name: str, image_md5: str) -> bool:
    if not TOPOLOGY_FILE.exists():
        print(f"[-] Topology file not found: {TOPOLOGY_FILE}")
        return False

    backup_file = TOPOLOGY_FILE.with_suffix(".gns3.bak")
    if not backup_file.exists():
        shutil.copy2(TOPOLOGY_FILE, backup_file)
        print(f"[+] Created topology backup: {backup_file.name}")

    with open(TOPOLOGY_FILE, "r", encoding="utf-8") as f:
        topo = json.load(f)

    nodes = topo.get("topology", {}).get("nodes", [])
    nodes_by_name = {n.get("name"): n for n in nodes}

    # 1. Upgrade R1 to Cisco 3725 Router
    if "R1" in nodes_by_name:
        r1 = nodes_by_name["R1"]
        r1["node_type"] = "dynamips"
        r1["console_type"] = "telnet"
        r1["console"] = 5001
        r1["symbol"] = ":/symbols/router.svg"
        r1["port_name_format"] = "FastEthernet{0}"
        r1["properties"] = {
            "auto_delete_disks": True,
            "chassis": None,
            "exec_area": 64,
            "idlemax": 500,
            "idlepc": "0x60c08970",
            "idlesleep": 30,
            "image": image_name,
            "image_md5sum": image_md5,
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
            "usage": "Cisco 3725 Enterprise Core Router (Fa0/0, Fa0/1)"
        }
        print("  [+] Converted 'R1' -> Cisco 3725 Router (Genuine Cisco IOS CLI).")

    # 2. Upgrade SW1 to Cisco 3725 EtherSwitch (NM-16ESW)
    if "SW1" in nodes_by_name:
        sw1 = nodes_by_name["SW1"]
        sw1["node_type"] = "dynamips"
        sw1["console_type"] = "telnet"
        sw1["console"] = 5002
        sw1["symbol"] = ":/symbols/ethernet_switch.svg"
        sw1["port_name_format"] = "FastEthernet{0}"
        sw1["properties"] = {
            "auto_delete_disks": True,
            "chassis": None,
            "exec_area": 64,
            "idlemax": 500,
            "idlepc": "0x60c08970",
            "idlesleep": 30,
            "image": image_name,
            "image_md5sum": image_md5,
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
            "usage": "Cisco EtherSwitch Router (NM-16ESW 16-Port Managed L2/L3 Switch)"
        }
        print("  [+] Converted 'SW1' -> Cisco EtherSwitch Router (16 Managed Switch Ports Fa1/0 - Fa1/15).")

    # 3. Upgrade SW2 to Cisco 3725 EtherSwitch (NM-16ESW)
    if "SW2" in nodes_by_name:
        sw2 = nodes_by_name["SW2"]
        sw2["node_type"] = "dynamips"
        sw2["console_type"] = "telnet"
        sw2["console"] = 5003
        sw2["symbol"] = ":/symbols/ethernet_switch.svg"
        sw2["port_name_format"] = "FastEthernet{0}"
        sw2["properties"] = {
            "auto_delete_disks": True,
            "chassis": None,
            "exec_area": 64,
            "idlemax": 500,
            "idlepc": "0x60c08970",
            "idlesleep": 30,
            "image": image_name,
            "image_md5sum": image_md5,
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
            "usage": "Cisco EtherSwitch Router (NM-16ESW 16-Port Managed L2/L3 Switch)"
        }
        print("  [+] Converted 'SW2' -> Cisco EtherSwitch Router (16 Managed Switch Ports Fa1/0 - Fa1/15).")

    # Remap links:
    # For SW1 and SW2, switch ports live on slot 1 (NM-16ESW): adapter_number = 1
    # For R1, router ports live on slot 0 (GT96100-FE): adapter_number = 0
    sw_ids = set()
    if "SW1" in nodes_by_name: sw_ids.add(nodes_by_name["SW1"]["node_id"])
    if "SW2" in nodes_by_name: sw_ids.add(nodes_by_name["SW2"]["node_id"])

    r1_id = nodes_by_name.get("R1", {}).get("node_id")

    for link in topo.get("topology", {}).get("links", []):
        for end in link.get("nodes", []):
            nid = end.get("node_id")
            if nid in sw_ids:
                end["adapter_number"] = 1
                if "port_number" not in end:
                    end["port_number"] = 0
            elif nid == r1_id:
                end["adapter_number"] = 0
                if "port_number" not in end:
                    end["port_number"] = 0

    with open(TOPOLOGY_FILE, "w", encoding="utf-8") as f:
        json.dump(topo, f, indent=4)

    print(f"[+] Successfully saved updated topology to '{TOPOLOGY_FILE.name}'.")
    return True

def update_database() -> bool:
    if not DB_FILE.exists():
        print(f"[-] Database file not found: {DB_FILE}")
        return False

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    devices_config = [
        ("R1", "192.168.10.1", 5001, "router", "cisco_ios"),
        ("SW1", "192.168.10.2", 5002, "switch", "cisco_ios"),
        ("SW2", "192.168.20.2", 5003, "switch", "cisco_ios"),
    ]

    for name, ip, port, dev_type, platform in devices_config:
        c.execute("SELECT id FROM devices WHERE name = ?", (name,))
        row = c.fetchone()
        if row:
            c.execute("""
                UPDATE devices 
                SET platform = ?,
                    connection_type = 'console',
                    port = ?,
                    host = '127.0.0.1',
                    device_type = ?
                WHERE name = ?
            """, (platform, port, dev_type, name))
            print(f"  [+] Updated '{name}' in DB -> platform: {platform}, console port: {port}, type: {dev_type}.")
        else:
            c.execute("""
                INSERT INTO devices (name, ip_address, host, port, device_type, platform, connection_type, status)
                VALUES (?, ?, '127.0.0.1', ?, ?, ?, 'console', 'online')
            """, (name, ip, port, dev_type, platform))
            print(f"  [+] Created '{name}' in DB -> platform: {platform}, console port: {port}, type: {dev_type}.")

    conn.commit()
    conn.close()
    return True

def register_gns3_template(image_path: Path, image_md5: str) -> bool:
    GNS3_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    dest_image = GNS3_IMAGES_DIR / image_path.name
    if not dest_image.exists() or dest_image.stat().st_size != image_path.stat().st_size:
        try:
            shutil.copy2(image_path, dest_image)
            print(f"[+] Copied image to GNS3 images directory: {dest_image}")
        except Exception as e:
            print(f"[!] Warning: Could not copy image to GNS3 dir: {e}")

    # Register in gns3_controller.ini if exists
    if GNS3_CONTROLLER_INI.exists():
        try:
            with open(GNS3_CONTROLLER_INI, "r", encoding="utf-8") as f:
                data = json.load(f)

            templates = data.get("templates", [])
            existing_names = {t.get("name") for t in templates}

            # 1. EtherSwitch template
            if "c3725-EtherSwitch" not in existing_names:
                templates.append({
                    "builtin": False,
                    "category": "switch",
                    "compute_id": "local",
                    "console_auto_start": False,
                    "console_type": "telnet",
                    "default_name_format": "SW{0}",
                    "name": "c3725-EtherSwitch",
                    "symbol": ":/symbols/ethernet_switch.svg",
                    "template_id": "c3725-etherswitch-auto",
                    "template_type": "dynamips",
                    "properties": {
                        "chassis": None,
                        "exec_area": 64,
                        "idlemax": 500,
                        "idlepc": "0x60c08970",
                        "idlesleep": 30,
                        "image": image_path.name,
                        "image_md5sum": image_md5,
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
                        "system_id": "FTX0945W0MY",
                        "usage": "Cisco EtherSwitch Router with NM-16ESW 16-port switch module."
                    }
                })
                print("[+] Added 'c3725-EtherSwitch' template to GNS3 controller settings.")

            # 2. Router template
            if "c3725-Router" not in existing_names:
                templates.append({
                    "builtin": False,
                    "category": "router",
                    "compute_id": "local",
                    "console_auto_start": False,
                    "console_type": "telnet",
                    "default_name_format": "R{0}",
                    "name": "c3725-Router",
                    "symbol": ":/symbols/router.svg",
                    "template_id": "c3725-router-auto",
                    "template_type": "dynamips",
                    "properties": {
                        "chassis": None,
                        "exec_area": 64,
                        "idlemax": 500,
                        "idlepc": "0x60c08970",
                        "idlesleep": 30,
                        "image": image_path.name,
                        "image_md5sum": image_md5,
                        "iomem": 5,
                        "mac_addr": "c201.0e10.0000",
                        "mmap": True,
                        "nvram": 256,
                        "platform": "c3725",
                        "ram": 128,
                        "slot0": "GT96100-FE",
                        "slot1": None,
                        "slot2": None,
                        "sparsemem": True,
                        "system_id": "FTX0945W0RTR",
                        "usage": "Cisco 3725 Enterprise Core Router."
                    }
                })
                print("[+] Added 'c3725-Router' template to GNS3 controller settings.")

            data["templates"] = templates
            with open(GNS3_CONTROLLER_INI, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"[!] Note: Could not update gns3_controller.ini: {e}")

    return True

def main():
    print("=" * 79)
    print("⚡ NetFault NOC — Cisco IOS Infrastructure Setup Automation Tool")
    print("   ترقية الروترات والسويتشات لتطابق Cisco Packet Tracer والواقع 100%")
    print("=" * 79)

    custom_img = sys.argv[1] if len(sys.argv) > 1 else None
    image_path = find_ios_image(custom_img)

    if not image_path:
        print("\n❌ Cisco IOS Image file not detected yet.")
        print(f"\n📂 Please place your Cisco IOS image (e.g. c3725-*.bin or c3725-*.image) in:")
        print(f"   👉 {IMAGES_DIR}")
        print("\nAlternatively, run this script providing the file path:")
        print('   👉 python setup_cisco_switch.py "C:\\path\\to\\c3725-adventerprisek9-mz.124-15.T14.image"')
        print("\n" + "=" * 79)
        return 1

    print(f"\n[+] Found Cisco IOS Image: {image_path.name}")
    print(f"    Size: {image_path.stat().st_size / (1024 * 1024):.2f} MB")
    print(f"    Path: {image_path}")

    print("\n[1/4] Calculating MD5 checksum...")
    image_md5 = md5_file(image_path)
    print(f"      MD5: {image_md5}")

    print("\n[2/4] Registering Cisco Templates in GNS3 (Router & EtherSwitch)...")
    register_gns3_template(image_path, image_md5)

    print("\n[3/4] Upgrading GNS3 Topology Nodes (R1, SW1, SW2 -> Cisco 3725 Real IOS)...")
    if not update_topology(image_path.name, image_md5):
        return 1

    print("\n[4/4] Updating NetFault Monitoring Database...")
    if not update_database():
        return 1

    print("\n" + "=" * 79)
    print("🎉 SUCCESS! Genuine Cisco IOS Infrastructure setup is complete!")
    print("   أصبحت الروترات والسويتشات الآن أجهزة سيسكو حقيقية 100% مثل Packet Tracer!")
    print("=" * 79)
    print("\nNext steps:")
    print("1. Launch the system via START_SYSTEM.bat (Option 1).")
    print("2. In GNS3 or via Option 3 (Consoles):")
    print("   - Double-click R1: opens PuTTY with genuine Cisco Router CLI (Router> / Router#).")
    print("   - Double-click SW1 or SW2: opens PuTTY with genuine Cisco Switch CLI (Switch> / Switch#).")
    print("3. In the NetFault Web Dashboard (http://localhost:8000):")
    print("   - Interface Discovery reads real Cisco FastEthernet interfaces.")
    print("   - Troubleshooting runs real Cisco commands (show vlan brief, show ip route, show mac-address-table).")
    print("   - Config Backups saves real Cisco running-configs and diffs.")
    print("=" * 79)
    return 0

if __name__ == "__main__":
    sys.exit(main())
