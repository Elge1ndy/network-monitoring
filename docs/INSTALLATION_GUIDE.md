# NetFault NOC — Installation & Setup Guide

> **Platform:** Windows 10/11 (or Linux)  
> **Python Version:** Python 3.10+ (Tested on Python 3.11)  
> **Target Simulator:** GNS3 3.0+ / 3.1.0a6 with Dynamips and Cisco 3725 IOS  

---

## 1. Prerequisites & System Requirements

Before running NetFault NOC, ensure your machine meets the following requirements:

1. **Python 3.10 or higher**: Download from [python.org](https://www.python.org/downloads/) (ensure **"Add Python to PATH"** is checked during installation).
2. **GNS3 Installation**:
   - GNS3 GUI & GNS3 Server (standalone or VMware Workstation VM).
   - Bundled Cisco 3725 IOS Image: `c3725-adventerprisek9-mz.124-15.T14.image` (automatically detected and copied by the launcher).
3. **PuTTY / Telnet Client**: Included in `gns3_gui/putty_standalone.exe` or installed system-wide.
4. **Git** (optional): For cloning and version control.

---

## 2. Windows Installation Steps (Exact PowerShell Commands)

Open PowerShell as Administrator (or standard user) and execute the following:

### Step 1: Navigate to Project Directory
```powershell
cd <project-directory>  # e.g. cd F:\Projects\network or cd C:\Users\Username\network
```
*(Or your specific installation directory)*

### Step 2: (Optional but Recommended) Create a Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Required Python Packages
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Verify that all dependencies are installed:
```powershell
python -c "import fastapi, uvicorn, httpx, pydantic, netmiko, psutil, dotenv; print('All core libraries installed successfully!')"
```

### Step 4: Configure Environment Settings (`.env`)
Copy the provided `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Open `.env` in any text editor if you wish to set custom paths or configure an API key:
- `NETFAULT_API_KEY`: Leave blank for open local access, or set a secure token (e.g. `secret-token-12345`).
- `GNS3_URL`: Defaults to `http://127.0.0.1:3080`.
- Custom paths for VMware or GNS3 GUI if installed in non-standard folders.

---

## 3. Launching the System

You have two simple ways to launch the complete system:

### Option A: Interactive NOC Master Launcher (Recommended)
```powershell
python launcher.py --menu
```
This opens the interactive master control console:
- `[1]` Starts all services: GNS3 Server, Cisco console server, topology deployment, GNS3 GUI, and Web Dashboard.
- `[2]` Cleanly stops all services and releases ports.
- `[3]` Opens PuTTY interactive Telnet consoles for R1, SW1, SW2, PC1–PC4.
- `[6]` Performs instant system health & auto-detected path checks.

### Option B: Direct One-Click Start
```powershell
python launcher.py
```
This immediately starts all required servers and opens the NOC Dashboard in your default web browser at:
**`http://127.0.0.1:8000`**

---

## 4. Verifying System Health

Run the non-blocking health check command:
```powershell
python launcher.py --health
```
Expected output:
```
[*] Auto-Detected Paths:
    - VMware vmrun:    Detected / Not required
    - GNS3 VM:         Detected / Not required
    - GNS3 GUI:        <project-path>\gns3_gui\gns3.exe
    - PuTTY Telnet:    <project-path>\gns3_gui\putty_standalone.exe
    - Topology File:   C:\Users\username\GNS3\projects\NetFault_Enterprise_Network\...

[*] FastAPI Backend (Port 8000):   [ONLINE]
[*] GNS3 Server (Port 3080):       [ONLINE]
```

---

## 5. Linux / macOS Setup

For Linux / macOS environments:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 launcher.py
```
*Note: On Linux/macOS, ICMP ping probes automatically use `-c 1 -W 1` arguments with standard Unix echo reply parsers.*
