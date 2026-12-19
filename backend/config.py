#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Central configuration module for Network Monitoring.
Handles environment variables (.env loading), dynamic tool and path discovery,
security settings, and managed process (PID) tracking.
"""

import os
import json
import time
import shutil
import string
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

log = logging.getLogger(__name__)

# Determine Base Directory
BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
MANAGED_PIDS_FILE = BASE_DIR / ".managed_pids.json"

# Load .env if present
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    try:
        import dotenv
        dotenv.load_dotenv(ENV_FILE)
    except Exception:
        # Fallback simple .env reader if python-dotenv is absent
        try:
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip("'\"")
                        if k and k not in os.environ:
                            os.environ[k] = v
        except Exception as e:
            log.warning(f"Failed to read .env file: {e}")

# Core Configuration Settings
NETFAULT_API_KEY = os.environ.get("NETFAULT_API_KEY")
GNS3_URL = os.environ.get("GNS3_URL", "http://127.0.0.1:3080")
GNS3_USERNAME = os.environ.get("GNS3_USERNAME", "admin")
GNS3_PASSWORD = os.environ.get("GNS3_PASSWORD", "admin")
GNS3_PROJECT_NAME = os.environ.get("GNS3_PROJECT_NAME", "New_Lab_2R2S1FW6PC")
GNS3_PROJECT_ID = os.environ.get("GNS3_PROJECT_ID", "f2b7c9a1-4d55-4c8e-9f10-2a6b7c8d9e01")


def get_available_drives() -> List[str]:
    """Return a list of available drive root paths on Windows, or root on POSIX."""
    if os.name != "nt":
        return ["/"]
    drives = []
    for letter in string.ascii_uppercase:
        drive_path = f"{letter}:\\"
        if os.path.exists(drive_path):
            drives.append(drive_path)
    return drives


# Dynamic Path Discovery Functions
def detect_vmrun_path() -> Optional[Path]:
    """Detect VMware vmrun.exe dynamically without hardcoded drive assumptions."""
    env_path = os.environ.get("VMWARE_VMRUN_PATH")
    if env_path and Path(env_path).exists():
        return Path(env_path).resolve()

    which_path = shutil.which("vmrun")
    if which_path and Path(which_path).exists():
        return Path(which_path).resolve()

    subpaths = [
        Path("Program Files (x86)") / "VMware" / "VMware Workstation" / "vmrun.exe",
        Path("Program Files") / "VMware" / "VMware Workstation" / "vmrun.exe",
        Path("vm ware") / "vmrun.exe",
        Path("VMware") / "vmrun.exe",
    ]

    for drive in get_available_drives():
        for sp in subpaths:
            cand = Path(drive) / sp
            if cand.exists():
                return cand.resolve()

    return None


def detect_gns3_vm_path() -> Optional[Path]:
    """Detect GNS3 VM.vmx dynamically across drives and standard documents folders."""
    env_path = os.environ.get("GNS3_VM_PATH")
    if env_path and Path(env_path).exists():
        return Path(env_path).resolve()

    user_home = Path.home()
    user_candidates = [
        user_home / "Documents" / "Virtual Machines" / "GNS3 VM" / "GNS3 VM.vmx",
        user_home / "Virtual Machines" / "GNS3 VM" / "GNS3 VM.vmx",
    ]
    for cand in user_candidates:
        if cand.exists():
            return cand.resolve()

    subpaths = [
        Path("GNS3 VM") / "GNS3 VM" / "GNS3 VM.vmx",
        Path("GNS3 VM") / "GNS3 VM.vmx",
        Path("Virtual Machines") / "GNS3 VM" / "GNS3 VM.vmx",
    ]

    for drive in get_available_drives():
        for sp in subpaths:
            cand = Path(drive) / sp
            if cand.exists():
                return cand.resolve()

    return None


def detect_gns3_gui_path() -> Optional[Path]:
    """Detect GNS3 GUI executable dynamically across drives and standard paths."""
    env_path = os.environ.get("GNS3_GUI_PATH")
    if env_path and Path(env_path).exists():
        return Path(env_path).resolve()

    local_gui = BASE_DIR / "gns3_gui" / "gns3.exe"
    if local_gui.exists():
        return local_gui.resolve()

    which_path = shutil.which("gns3")
    if which_path and Path(which_path).exists():
        return Path(which_path).resolve()

    user_home = Path.home()
    user_candidates = [
        user_home / "AppData" / "Local" / "Programs" / "GNS3" / "gns3.exe",
    ]
    for cand in user_candidates:
        if cand.exists():
            return cand.resolve()

    subpaths = [
        Path("Program Files") / "GNS3" / "gns3.exe",
        Path("Program Files (x86)") / "GNS3" / "gns3.exe",
        Path("gns1") / "GNS3-3.1.0a6" / "gns3.exe",
        Path("GNS3") / "gns3.exe",
    ]

    for drive in get_available_drives():
        for sp in subpaths:
            cand = Path(drive) / sp
            if cand.exists():
                return cand.resolve()

    return None


def detect_putty_path() -> Optional[Path]:
    """Detect PuTTY executable dynamically."""
    env_path = os.environ.get("PUTTY_PATH")
    if env_path and Path(env_path).exists():
        return Path(env_path).resolve()

    bundled_paths = [
        BASE_DIR / "gns3_gui" / "putty_standalone.exe",
        BASE_DIR / "gns3_tools" / "putty.exe",
        BASE_DIR / "gns3_gui" / "putty.exe",
    ]
    for p in bundled_paths:
        if p.exists():
            return p.resolve()

    which_path = shutil.which("putty")
    if which_path and Path(which_path).exists():
        return Path(which_path).resolve()

    subpaths = [
        Path("Program Files") / "PuTTY" / "putty.exe",
        Path("Program Files (x86)") / "PuTTY" / "putty.exe",
    ]
    for drive in get_available_drives():
        for sp in subpaths:
            cand = Path(drive) / sp
            if cand.exists():
                return cand.resolve()

    return None


def detect_topology_project_path() -> Path:
    """Detect the GNS3 topology project file."""
    env_path = os.environ.get("GNS3_PROJECT_PATH")
    if env_path and Path(env_path).exists():
        return Path(env_path).resolve()

    candidates = [
        Path.home() / "GNS3" / "projects" / GNS3_PROJECT_NAME / f"{GNS3_PROJECT_NAME}.gns3",
        BASE_DIR / "gns3_project" / GNS3_PROJECT_NAME / f"{GNS3_PROJECT_NAME}.gns3",
    ]
    for cand in candidates:
        if cand.exists():
            return cand.resolve()

    return candidates[0]


# Process Management & Tracking
def load_managed_pids() -> List[Dict[str, Any]]:
    """Load list of processes owned/spawned by this application."""
    if not MANAGED_PIDS_FILE.exists():
        return []
    try:
        with open(MANAGED_PIDS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("managed_pids", [])
    except Exception as e:
        log.warning(f"Could not read managed PIDs file: {e}")
        return []


def save_managed_pids(pids: List[Dict[str, Any]]):
    """Save list of processes owned/spawned by this application."""
    try:
        with open(MANAGED_PIDS_FILE, "w", encoding="utf-8") as f:
            json.dump({"managed_pids": pids}, f, indent=2)
    except Exception as e:
        log.warning(f"Could not save managed PIDs file: {e}")


def record_managed_pid(pid: int, name: str):
    """Record a spawned process PID."""
    if not pid:
        return
    pids = load_managed_pids()
    # Remove existing record of same PID if present
    pids = [p for p in pids if p.get("pid") != pid]
    pids.append({
        "pid": pid,
        "name": name,
        "started_at": time.time()
    })
    save_managed_pids(pids)


def remove_managed_pid(pid: int):
    """Remove a process PID from managed tracking."""
    pids = load_managed_pids()
    pids = [p for p in pids if p.get("pid") != pid]
    save_managed_pids(pids)


def is_pid_project_process(pid: int) -> bool:
    """
    Check if a given PID belongs to this project.
    Verifies against recorded managed PIDs and command line arguments.
    """
    # 1. Check if explicitly in managed_pids
    for record in load_managed_pids():
        if record.get("pid") == pid:
            return True

    # 2. Inspect command line if psutil is available
    try:
        import psutil
        if psutil.pid_exists(pid):
            proc = psutil.Process(pid)
            cmd = " ".join(proc.cmdline()).lower()
            base_str = str(BASE_DIR).lower()
            if base_str in cmd or "netfault" in cmd or "cisco_device_server" in cmd or "run_gns3_server" in cmd:
                return True
    except Exception:
        pass

    return False


def terminate_managed_processes():
    """
    Terminate ONLY processes spawned by or belonging to this application.
    Does NOT touch other GNS3 projects or unrelated system processes.
    """
    import psutil
    managed = load_managed_pids()
    for item in managed:
        pid = item.get("pid")
        name = item.get("name", "unknown")
        if not pid or not psutil.pid_exists(pid):
            continue

        try:
            proc = psutil.Process(pid)
            # Verify process ownership
            if is_pid_project_process(pid):
                log.info(f"Terminating managed process {name} (PID: {pid})...")
                proc.terminate()
                try:
                    proc.wait(timeout=2.0)
                except psutil.TimeoutExpired:
                    proc.kill()
            else:
                log.warning(f"PID {pid} recorded as {name} does not match project process signature; skipping.")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        except Exception as e:
            log.warning(f"Error terminating managed PID {pid}: {e}")

    # Clear managed PIDs file
    save_managed_pids([])


def safe_free_ports(ports: List[int]):
    """
    Release ports ONLY if the listening process is verified to belong to this project.
    Prevents terminating other projects or system services.
    """
    import psutil
    terminate_managed_processes()

    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port in ports and conn.status == "LISTEN" and conn.pid:
            pid = conn.pid
            port = conn.laddr.port
            if is_pid_project_process(pid):
                try:
                    p = psutil.Process(pid)
                    log.info(f"Releasing port {port} owned by project process {p.name()} (PID: {pid})...")
                    p.terminate()
                    try:
                        p.wait(timeout=1.5)
                    except psutil.TimeoutExpired:
                        p.kill()
                except Exception as e:
                    log.warning(f"Could not terminate process on port {port}: {e}")
            else:
                log.info(f"Port {port} in use by PID {pid} (external/unmanaged process). Leaving untouched.")
