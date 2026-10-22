# Network Fault Detection System (NetFault NOC)

> **Computer Science Graduation Project**  
> **Domain:** Computer Networks & Network Operations Center (NOC) Monitoring  
> **Platform:** Windows Local Deployment with GNS3 Integration

---

## 1. Project Overview

The **Network Fault Detection System (NetFault NOC)** is a lightweight, web-based Network Operations Center dashboard designed to monitor network infrastructure, detect connectivity failures in real-time, generate alerts, and track historical fault incidents.

Unlike simulated or mock monitoring systems, **NetFault NOC performs real ICMP Echo requests (Ping probes)** using the host operating system's network stack and communicates directly with the **GNS3 Network Simulator REST API** to inspect network topologies, import simulated nodes, and monitor real IP endpoints.

### Key Capabilities
- **Real-Time ICMP Monitoring:** Executes non-blocking, multi-threaded OS ping probes with configurable intervals and timeouts.
- **Intelligent Fault State Machine:** Implements consecutive failure thresholds (e.g. 2 failed attempts) to prevent false alarms from temporary packet loss.
- **Automated Incident Lifecycle:** Automatically opens critical alerts upon failure and marks them as resolved with exact downtime duration upon recovery.
- **Interactive Network Topology:** Visualizes devices as nodes (color-coded: Green = Online, Red = Offline, Gray = Unknown) with draggable positioning and connection links.
- **GNS3 REST API Integration:** Auto-detects and connects to GNS3 v2 and v3 controllers, lists projects, inspects nodes (Routers, Switches, VPCS), and imports them into monitoring.
- **Zero Heavy Frameworks:** Pure Python (FastAPI), SQLite database, and vanilla HTML5/CSS3/JavaScript for minimal resource usage and simple code defense.

---

## 2. Technology Stack

| Layer | Technology | Justification & Role |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3 + FastAPI | Fast asynchronous ASGI framework with automatic OpenAPI validation and minimal boilerplate. |
| **Server Engine** | Uvicorn | Lightweight, production-grade ASGI web server running locally on Windows. |
| **Database** | SQLite (Standard Library) | Zero-configuration, serverless relational database with WAL mode and foreign key cascading. |
| **Monitoring Engine** | Windows Subprocess `ping.exe` | Uses genuine OS ICMP probes with response time extraction and packet loss calculation. |
| **Concurrency** | `ThreadPoolExecutor` + `asyncio` | Thread-limited concurrent probing (max 5 threads) to prevent process flooding. |
| **Network Simulator** | GNS3 REST API (`httpx`) | Communicates with GNS3 v2/v3 controller (`http://127.0.0.1:3080`) to inspect projects and nodes. |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | High-contrast NOC dark theme, responsive sidebar layout, HTML5 Canvas topology, no bloated npm dependencies. |
| **Visualization** | Chart.js | Real-time round-trip latency (RTT ms) health charts. |

---

## 3. Architecture Overview

```mermaid
flowchart TD
    subgraph Host["Windows Host Environment"]
        subgraph WebBrowser["Web Browser (Frontend)"]
            UI["Dashboard UI\n(Vanilla JS + HTML5 Canvas)"]
        end

        subgraph Backend["FastAPI Application (Port 8000)"]
            API["REST API Endpoints\n(main.py)"]
            Engine["Monitoring Engine\n(monitoring.py)"]
            Logic["Fault Detection Logic\n(fault_detection.py)"]
            GNS3Client["GNS3 REST Client\n(gns3_client.py)"]
            DB[(SQLite Database\nnetwork_monitoring.db)]
        end

        subgraph OS["Windows Networking Subsystem"]
            PingCmd["OS Ping Process\n(ping.exe -n 1 -w 1000)"]
        end
    end

    subgraph Simulator["GNS3 Network Simulator (Port 3080)"]
        GNS3API["GNS3 Controller REST API\n(/v3 or /v2)"]
        RouterNode["Router Node (c7200 / IOU)"]
        SwitchNode["Ethernet Switch (SW1)"]
        PCNode["VPCS Workstation (PC1)"]
    end

    UI <-->|HTTP / JSON| API
    API --> DB
    Engine -->|Spawn Thread Pool| PingCmd
    PingCmd -->|ICMP Echo / Reply| Host
    PingCmd -.->|ICMP over Bridge/NAT| Simulator
    Engine --> Logic
    Logic --> DB
    GNS3Client <-->|REST API / Bearer Token| GNS3API
```

---

## 4. Source Files Explanation (Supervisor Defense Guide)

This section provides a clear explanation of every file in the project so you can confidently explain the code to your graduation project supervisor:

```
network/
├── backend/
│   ├── main.py              # FastAPI application server and REST API routes
│   ├── database.py          # SQLite schema, connection management, and CRUD helpers
│   ├── models.py            # Pydantic data schemas and IPv4 validation
│   ├── monitoring.py        # Windows OS ping subprocess execution & background worker
│   ├── fault_detection.py   # State machine for failure threshold & alert lifecycle
│   └── gns3_client.py       # REST API client for GNS3 v2 and v3 controllers
├── frontend/
│   ├── index.html           # Professional NOC single-page application structure
│   ├── styles.css           # High-contrast NOC dark theme and responsive layout
│   └── app.js               # Dynamic DOM rendering, topology canvas & API polling
├── requirements.txt         # Minimal Python package dependencies
├── run.bat                  # One-click Windows startup script
└── README.md                # Comprehensive documentation & presentation guide
```

### 1. `backend/database.py`
- **Purpose:** Manages the SQLite database `network_monitoring.db`.
- **Key Tables:**
  - `devices`: Stores registered nodes (Name, IP, Type, Status, Consecutive Failures, Latency).
  - `monitoring_results`: Historical record of individual ping probes.
  - `fault_incidents`: Tracked fault events with Start Time, Recovery Time, and Duration.
  - `settings`: Configurable parameters (Ping Interval, Failure Threshold, GNS3 URL).
  - `topology_links`: Manually defined or GNS3-imported connections between devices.
- **Key Functions:** `init_db()`, `get_all_devices()`, `update_device_status()`, `create_fault_incident()`, `resolve_fault_incident()`.

### 2. `backend/models.py`
- **Purpose:** Ensures data integrity for all incoming API requests using Pydantic.
- **Key Feature:** Uses Python's `ipaddress.IPv4Address` to reject invalid IP addresses (e.g. `999.1.1.1` or malformed strings) before they reach the database.

### 3. `backend/monitoring.py`
- **Purpose:** Handles the real ICMP network checks.
- **How It Works:**
  - Executes `ping.exe -n <count> -w <timeout_ms> <ip_address>` in a `ThreadPoolExecutor` (maximum 5 concurrent threads).
  - Parses Windows stdout for response times (`time=12ms`, `time<1ms`), packet loss percentage (`0% loss`, `100% loss`), and host unreachable warnings.
  - Runs an asynchronous periodic background loop (`monitoring_background_loop()`) that automatically checks all monitored devices every $N$ seconds.

### 4. `backend/fault_detection.py`
- **Purpose:** Evaluates ping results against thresholds to prevent false positives.
- **Failure Threshold Logic:**
  - If a device fails 1 ping, `consecutive_failures` becomes 1, but status remains non-offline.
  - When `consecutive_failures >= failure_threshold` (default 2), status switches to `offline` and a **Critical** `Device Unreachable` alert is generated.
  - When the device responds again, `consecutive_failures` resets to 0, status switches to `online`, and the active incident is marked **Resolved** with exact downtime duration.

### 5. `backend/gns3_client.py`
- **Purpose:** Connects to the local GNS3 server REST API.
- **Features:**
  - Compatible with both GNS3 2.x (`/v2`) and GNS3 3.x (`/v3`).
  - Supports JWT Bearer token authentication (`/v3/access/users/login`) with `admin` / `admin`.
  - Retrieves real projects (`get_projects()`), nodes (`get_nodes()`), and links (`get_links()`).
  - Distinguishes simulator node status from physical host reachability.

### 6. `backend/main.py`
- **Purpose:** Entry point of the backend. Exposes clean REST endpoints for the frontend, initializes the database on startup, and mounts the static frontend directory.

### 7. `frontend/index.html`, `styles.css`, `app.js`
- **Purpose:** Clean, responsive, English-language NOC dashboard.
- **Pages:**
  1. **Dashboard:** 4 metric cards, device health table, latency chart, and active alert banner.
  2. **Devices:** Table of all devices, Add/Edit/Delete modals, manual Ping diagnostic tool.
  3. **Network Topology:** Interactive HTML5 Canvas diagram with draggable nodes and status colors.
  4. **Fault Alerts:** List of active issues with manual resolve button.
  5. **Fault History:** Persistent log of all past incidents with device/type/status filtering.
  6. **Settings:** Ping interval, failure threshold, timeout, GNS3 controller connection, and node importer.

---

## 5. Installation and Windows Execution

### System Requirements
- Operating System: Windows 10 or Windows 11 (64-bit).
- Python: Version 3.10 or newer (tested with Python 3.11).
- GNS3: GNS3 2.2+ or 3.0+ (Optional, only needed for simulator demonstration).

### One-Click Startup (Recommended)
Simply double-click the **`run.bat`** file in the project root:

1. `run.bat` automatically verifies Python.
2. Checks and installs required packages (`fastapi`, `uvicorn`, `httpx`, `pydantic`).
3. Launches the web server at `http://127.0.0.1:8000`.
4. Automatically opens your default web browser to the dashboard.

### Manual Command Line Startup
If you prefer running commands manually in PowerShell or Command Prompt:

```powershell
# 1. Navigate to the project root directory
cd f:\Projects\network

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Start the FastAPI server
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Then open your browser and navigate to: **`http://127.0.0.1:8000`**

---

## 6. GNS3 Integration Setup

### One-Click Project Import from GNS3
You can import all nodes and topology connections from your GNS3 project in one click without manual typing:
1. Click the **📥 Import from GNS3** button in the top navigation bar or the Devices page.
2. Select your GNS3 project (e.g. `VNMCS_Graduation_Project`).
3. The modal lists all detected nodes (`PC1`, `PC2`, `SW1`) with pre-filled IPv4 addresses (which you can modify if desired).
4. Keep the checkbox **"Also import network connection links (Topology Map)"** checked.
5. Click **🚀 Import All into Dashboard**.
6. All nodes and their connecting links will instantly appear in the **Dashboard**, **Devices** list, and **Network Topology** canvas.


> **Important Distinction:**  
> GNS3 API node status indicates if the VM or container is running inside the simulator. Real ICMP Ping status indicates if packets can actually reach that IP from the Windows host.

---

## 7. Live Graduation Demonstration Guide

Follow this step-by-step checklist during your graduation project presentation:

### Phase 1: Clean Baseline Setup
1. Open the dashboard at `http://127.0.0.1:8000`.
2. Notice the **Empty State**: Total Registered Devices = 0, Online = 0, Offline = 0, Active Faults = 0.
3. Click **Add Device** and register your first node:
   - Name: `Host-Gateway`
   - IP: `127.0.0.1` (or your local router IP `192.168.1.1`)
   - Type: `Router`
4. Click **Test Now** to perform an on-demand 3-packet probe. Show your supervisor the actual Windows terminal output with `0ms` latency and `0%` packet loss.
5. In the Dashboard, point out that the device status turns **Online (Green)** and latency appears in the Chart.

### Phase 2: Topology Visualizer
1. Navigate to **Network Topology**.
2. Point out that the node appears as a green circle with its hostname and IP.
3. Click and drag the node across the canvas to demonstrate interactive layout positioning.
4. Add a second device (e.g. `Lab-PC` with `192.168.1.50`) and click **Add Connection** to draw a network link between them.

### Phase 3: Simulated Fault Injection (Link Failure)
1. Add a test device with an unreachable IP (or an address in GNS3 where the cable will be disconnected), for example:
   - Name: `Branch-Router`
   - IP: `192.0.2.1` (or a disconnected GNS3 VPCS IP)
   - Type: `Router`
2. **First Check:** Explain to the supervisor that the system does **not** instantly mark the device offline on a single failure (preventing false alarms). The consecutive failure count increments to 1.
3. **Second Check:** When the second consecutive failure occurs (reaching the threshold of 2), point out:
   - The device status turns **Offline (Red)**.
   - The **Active Fault Alerts** counter increments to 1.
   - A pulsing red **Alert Banner** appears at the top of the dashboard.
4. Navigate to **Fault Alerts**: show the supervisor the **Critical** alert with exact detection timestamp and explanation.

### Phase 4: Automatic Recovery & History
1. Edit the device IP or reconnect the link so the device responds to ping (e.g. change IP to `127.0.0.1`).
2. Run a connectivity check.
3. Point out that the device immediately recovers to **Online (Green)** and the active alert disappears automatically.
4. Navigate to **Fault History**:
   - Show the supervisor that the incident was **not deleted**.
   - Point out the **Recovery Time** and the exact **Downtime Duration** (e.g. `45.2 seconds`).
   - Demonstrate the filters (filter by Device, Fault Type, and Status).

---

## 8. Technical Limitations & Troubleshooting

### 1. Windows Firewall Dropping ICMP
- **Symptom:** A device is powered on, but the dashboard reports `Offline (100% loss)`.
- **Cause:** By default, Windows Firewall blocks incoming ICMP Echo requests (ping).
- **Solution:** In the target Windows computer, enable ICMP in Windows Defender Firewall:
  ```powershell
  netsh advfirewall firewall add rule name="Allow ICMPv4" protocol=icmpv4:8,any dir=in action=allow
  ```

### 2. GNS3 Nodes Not Reachable from Host
- **Symptom:** GNS3 node is running (`started`), but ping fails from Windows host.
- **Cause:** In GNS3, VPCS or virtual routers run in an isolated virtual bridge by default.
- **Solution:** To allow the Windows host to ping GNS3 nodes:
  1. Add a **Cloud** node (`Ethernet 0` or Microsoft Loopback Adapter) in your GNS3 workspace.
  2. Connect the Cloud node to your GNS3 switch or router.
  3. Assign IP addresses in the same subnet as the host adapter.

### 3. Port 8000 Conflict
- **Symptom:** `run.bat` displays an error that port 8000 is already in use.
- **Solution:** Change the port in `run.bat`:
  ```cmd
  python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8080
  ```

---

## 9. Graduation Project Submission Checklist

- [x] Complete source code adhering to clean architecture.
- [x] SQLite database with automatic initialization.
- [x] Real ICMP subprocess Ping implementation (no fake data).
- [x] Configurable failure threshold (default 2 consecutive failures).
- [x] Incident lifecycle with automatic recovery and downtime calculation.
- [x] Persistent fault history with multi-criteria filtering.
- [x] HTML5 Canvas network topology map with draggable nodes.
- [x] GNS3 REST API client supporting v2 and v3 controllers with token auth.
- [x] Windows batch file (`run.bat`) for one-click startup.
- [x] English-language professional NOC user interface.
- [x] Comprehensive documentation and supervisor defense guide.
