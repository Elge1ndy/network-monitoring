# NetFault NOC — Configuration Guide

This guide details all configuration options, environment variables, security settings, and process isolation options available in NetFault NOC.

---

## 1. Environment Configuration File (`.env`)

All project settings can be customized through the `.env` file located in the root project directory. The system automatically reads `.env` on startup via `backend/config.py`.

### Configuration Variables Matrix

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `NETFAULT_API_KEY` | *(None / Empty)* | When set, all state-modifying HTTP methods (`POST`, `PUT`, `DELETE`, `PATCH`) require the `X-API-Key` HTTP request header. |
| `GNS3_URL` | `http://127.0.0.1:3080` | URL of the GNS3 Controller REST API. |
| `GNS3_USERNAME` | `admin` | Username for GNS3 v3 controller authentication. |
| `GNS3_PASSWORD` | `admin` | Password for GNS3 v3 controller authentication. |
| `GNS3_PROJECT_NAME` | `NetFault_Enterprise_Network` | Name of the primary GNS3 simulation project. |
| `GNS3_PROJECT_ID` | `b5aefe51-b753-4e6b-afc7-d0507270e8b3` | UUID of the GNS3 project for node and link REST endpoints. |
| `VMWARE_VMRUN_PATH` | *(Auto-detected)* | Full path to VMware Workstation `vmrun.exe`. |
| `GNS3_VM_PATH` | *(Auto-detected)* | Full path to `GNS3 VM.vmx` virtual machine configuration. |
| `GNS3_GUI_PATH` | *(Auto-detected)* | Custom path to the GNS3 executable (`gns3.exe`). |
| `PUTTY_PATH` | *(Auto-detected)* | Custom path to the PuTTY executable (`putty.exe`). |
| `GNS3_PROJECT_PATH` | *(Auto-detected)* | Custom path to the `.gns3` topology file. |

---

## 2. Dynamic Path Auto-Discovery

NetFault NOC eliminates all hardcoded drive letters (`C:`, `F:`, etc.). If environment variables are omitted, `backend/config.py` uses intelligent auto-discovery:

1. **VMware `vmrun.exe`**:
   - Searches `PATH` via `shutil.which("vmrun")`.
   - Iterates over all active Windows drive letters (`C:\`, `D:\`, `E:\`, `F:\`) checking `Program Files\VMware`, `Program Files (x86)\VMware`, and `vm ware`.
2. **GNS3 VM `.vmx`**:
   - Searches the user's `Documents/Virtual Machines/GNS3 VM` and `Virtual Machines/GNS3 VM`.
   - Scans all detected drive roots for `GNS3 VM\GNS3 VM.vmx`.
3. **GNS3 GUI `gns3.exe`**:
   - Searches `gns3_gui/gns3.exe`.
   - Searches system `PATH` and user `AppData/Local/Programs/GNS3`.
   - Scans `Program Files/GNS3` and `Program Files (x86)/GNS3`.
4. **PuTTY `putty.exe`**:
   - Searches `gns3_gui/putty_standalone.exe` and `gns3_tools/putty.exe`.
   - Searches system `PATH` and `Program Files/PuTTY`.

---

## 3. Security Settings & API Key Enforcement

### Enabling API Key Protection
To secure your backend against unauthorized configuration changes:

1. Open `.env` and set:
   ```ini
   NETFAULT_API_KEY=MySecureGraduationKey2026!
   ```
2. Restart the backend service.
3. Every write operation (e.g. triggering an automated recovery, taking a config backup, or updating settings) must now include the header:
   ```http
   X-API-Key: MySecureGraduationKey2026!
   ```
4. Read-only GET requests (such as dashboard live stats and interface monitoring) remain unhindered for live monitoring screens.

### Password Masking
The system automatically sanitizes all device passwords and community strings before storing them in SQLite or returning them through REST endpoints:
- In `GET /api/settings`, sensitive fields (`gns3_password`, `cisco_enable_secret`, `snmp_community`) are returned as `"******"`.
- In `config_drift.py`, running configurations pass through `sanitize_sensitive_config()`, masking enable secrets, console passwords, SNMP communities, and VPN keys.

---

## 4. Safe Process Tracking (`.managed_pids.json`)

To prevent terminating unrelated GNS3 projects or killing a user's existing virtual machines:
- The launcher tracks every process it spawns in `.managed_pids.json`.
- `launcher.py stop` only terminates processes recorded in this tracking file or verified by command-line signature as belonging to this project.
- Unrelated Dynamips instances, VPCS processes, or other GNS3 projects remain completely untouched.
