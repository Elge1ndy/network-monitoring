"""
Autonomous Startup and GNS3 Linkage Bootstrap
Ensures the GNS3 project is in place, verifies/opens the project in GNS3 server,
and synchronizes devices with the monitoring database.
"""
import sys
import os
import time
import json
import shutil
import socket

# Ensure backend modules can be imported
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from gns3_client import GNS3Client

PROJECT_NAME = "New_Lab_2R2S1FW6PC"
PROJECT_ID = "f2b7c9a1-4d55-4c8e-9f10-2a6b7c8d9e01"


def check_port_listening(host: str, port: int, timeout: float = 1.0) -> bool:
    """Check if a TCP port is accepting connections."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


def ensure_cisco_ios_image_installed():
    """Ensure genuine Cisco 3725 IOS image is installed in GNS3 images folder."""
    user_home = os.path.expanduser("~")
    target_ios_dir = os.path.join(user_home, "GNS3", "images", "IOS")
    os.makedirs(target_ios_dir, exist_ok=True)
    target_image = os.path.join(target_ios_dir, "c3725-adventerprisek9-mz.124-15.T14.image")

    bundled_image = os.path.join(parent_dir, "images", "IOS", "c3725-adventerprisek9-mz.124-15.T14.image")
    if not os.path.exists(target_image):
        if os.path.exists(bundled_image):
            print(f"[BOOTSTRAP] Installing Cisco 3725 IOS image to {target_image}...")
            shutil.copy2(bundled_image, target_image)
            print("[BOOTSTRAP] Cisco IOS image installed successfully.")
        else:
            print(f"[WARN] Bundled Cisco IOS image not found at {bundled_image}")
    else:
        print("[BOOTSTRAP] Cisco 3725 IOS image verified in GNS3 images directory.")


def ensure_gns3_project_installed() -> str:
    """Ensure the GNS3 project files exist in user's GNS3 projects directory."""
    user_home = os.path.expanduser("~")
    target_projects_dir = os.path.join(user_home, "GNS3", "projects")
    target_proj = os.path.join(target_projects_dir, PROJECT_NAME)

    # Clean any stale dynamips lock files
    for base in [target_proj, os.path.join(parent_dir, "gns3_project", PROJECT_NAME)]:
        dyn_dir = os.path.join(base, "project-files", "dynamips")
        if os.path.exists(dyn_dir):
            for root, dirs, files in os.walk(dyn_dir):
                for f in files:
                    if f.endswith("_lock"):
                        try:
                            os.remove(os.path.join(root, f))
                        except Exception:
                            pass

    bundled_proj = os.path.join(parent_dir, "gns3_project", PROJECT_NAME)

    os.makedirs(target_projects_dir, exist_ok=True)

    if not os.path.exists(target_proj):
        if os.path.exists(bundled_proj):
            print(f"[BOOTSTRAP] Installing GNS3 project to {target_proj}...")
            shutil.copytree(bundled_proj, target_proj)
            print("[BOOTSTRAP] GNS3 project installed successfully.")
        else:
            print(f"[WARN] Bundled project not found at {bundled_proj}")
    else:
        print(f"[BOOTSTRAP] GNS3 project directory verified: {target_proj}")

    return target_proj


def ensure_gns3_gui_configured():
    """Pre-configure GNS3 GUI ini settings so it connects directly with zero setup dialogs."""
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return
    gui_dir = os.path.join(appdata, "GNS3", "3.1")
    os.makedirs(gui_dir, exist_ok=True)
    gui_ini_path = os.path.join(gui_dir, "gns3_gui.ini")

    gns3_portable_dir = os.path.join(parent_dir, "gns3_gui")
    vpcs_path = os.path.join(gns3_portable_dir, "vpcs.exe")
    ubridge_path = os.path.join(gns3_portable_dir, "ubridge", "ubridge.exe")
    dynamips_path = os.path.join(gns3_portable_dir, "dynamips", "dynamips.exe")
    putty_path = os.path.join(gns3_portable_dir, "putty_standalone.exe")

    data = {}
    if os.path.exists(gui_ini_path):
        try:
            with open(gui_ini_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

    controller = data.setdefault("Controller", {})
    controller["host"] = "127.0.0.1"
    controller["port"] = 3080
    controller["protocol"] = "http"
    controller["username"] = os.environ.get("GNS3_USERNAME", "admin")
    controller["password"] = os.environ.get("GNS3_PASSWORD", "admin")
    controller["remote"] = False
    controller["auto_start"] = False
    if os.path.exists(ubridge_path):
        controller["ubridge_path"] = ubridge_path

    vpcs_sec = data.setdefault("VPCS", {})
    if os.path.exists(vpcs_path):
        vpcs_sec["vpcs_path"] = vpcs_path

    dyn_sec = data.setdefault("Dynamips", {})
    if os.path.exists(dynamips_path):
        dyn_sec["dynamips_path"] = dynamips_path
    dyn_sec["ghost_ios_support"] = False
    dyn_sec["mmap_support"] = False
    dyn_sec["sparse_memory_support"] = False

    main_sec = data.setdefault("MainWindow", {})
    main_sec["hide_setup_wizard"] = True
    main_sec["hide_getting_started_dialog"] = True
    if os.path.exists(putty_path):
        main_sec["telnet_console_command"] = f'"{putty_path}" -telnet {{host}} {{port}} -loghost "{{name}}"'

    try:
        with open(gui_ini_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        print("[BOOTSTRAP] Pre-configured GNS3 GUI preferences (Zero-setup).")
    except Exception as e:
        print(f"[BOOTSTRAP] Note: {e}")


def wait_for_gns3_server(max_wait_seconds: int = 20) -> bool:
    """Wait until GNS3 server on 127.0.0.1:3080 responds."""
    print("[BOOTSTRAP] Waiting for GNS3 server on 127.0.0.1:3080...", end="", flush=True)
    start = time.time()
    while time.time() - start < max_wait_seconds:
        if check_port_listening("127.0.0.1", 3080, timeout=0.8):
            print(" [READY]")
            return True
        time.sleep(1)
        print(".", end="", flush=True)
    print(" [TIMEOUT]")
    return False


def link_gns3_and_open_project():
    """Authenticate and open project in GNS3 server."""
    gns3_u = os.environ.get("GNS3_USERNAME", "admin")
    gns3_p = os.environ.get("GNS3_PASSWORD", "admin")
    client = GNS3Client(base_url="http://127.0.0.1:3080", username=gns3_u, password=gns3_p)
    conn_info = client.test_connection()
    if not conn_info.get("connected"):
        print(f"[BOOTSTRAP] Warning: GNS3 Server test connection failed: {conn_info.get('message')}")
        return False

    print(f"[BOOTSTRAP] Connected to GNS3: {conn_info.get('message')}")

    # Ensure database selected project points to New_Lab_2R2S1FW6PC
    try:
        database.update_settings({"gns3_selected_project_id": PROJECT_ID})
    except Exception:
        pass

    # Ensure project is opened
    opened = client.open_project(PROJECT_ID)
    print(f"[BOOTSTRAP] Project '{PROJECT_NAME}' ({PROJECT_ID}) opened: {opened}")

    # Ensure all nodes are started so console ports are active
    try:
        started = client.start_all_nodes(PROJECT_ID)
        print(f"[BOOTSTRAP] Started all network nodes: {started}")
    except Exception as e:
        print(f"[BOOTSTRAP] Node start note: {e}")

    # Synchronize nodes with database
    try:
        from gns3_sync import sync_manager
        sync_result = sync_manager.reconcile()
        print(f"[BOOTSTRAP] Auto-synced GNS3 nodes into Database: {sync_result}")
    except Exception as e:
        print(f"[BOOTSTRAP] Sync note: {e}")

    return True


if __name__ == "__main__":
    ensure_cisco_ios_image_installed()
    ensure_gns3_project_installed()
    ensure_gns3_gui_configured()
    if wait_for_gns3_server(max_wait_seconds=15):
        link_gns3_and_open_project()
    else:
        print("[BOOTSTRAP] GNS3 server was not ready in time. Proceeding with database startup.")
