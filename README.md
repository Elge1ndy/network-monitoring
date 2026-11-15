# Network Fault Detection System (NetFault NOC)

> **Computer Science Graduation Project**  
> **Domain:** Computer Networks, Network Operations Center (NOC) Monitoring & Automated Network Reliability Engineering  
> **Platform:** Windows Local Deployment with GNS3 Integration & Live Cisco 3725 IOS Routers

---

## 1. Project Overview

The **Network Fault Detection System (NetFault NOC)** is an enterprise-grade, lightweight Network Operations Center system designed to monitor network infrastructure, detect connectivity and interface failures in real time, analyze root causes, detect configuration drift, evaluate downstream blast radiuses, and safely execute approval-based automated fault recovery.

Unlike simulated mock systems, **NetFault NOC communicates directly with real network devices**:
- **Real OS ICMP Probes:** Executes non-blocking, multi-threaded Windows ping probes with configurable intervals, timeout handling, and packet loss calculation.
- **GNS3 REST API v3 Integration:** Auto-detects and connects to local GNS3 servers (`http://127.0.0.1:3080`), synchronizing live projects, compute nodes, and link endpoints.
- **Genuine Cisco IOS Device Interrogation:** Interacts directly with Cisco 3725 routers and EtherSwitches via Telnet / Netmiko CLI to extract `show running-config`, `show ip interface brief`, `show interfaces`, `show ip route`, `show ip ospf neighbor`, `show cdp neighbors detail`, and `show mac address-table`.
- **Zero Heavy External Frameworks:** Pure Python (FastAPI), SQLite database with Write-Ahead Logging (WAL), and vanilla HTML5 / CSS3 / JavaScript for responsive, low-overhead performance.

---

## 2. Core & Advanced Capabilities

### A. Automatic Network Discovery & Topology Synchronization
- Queries GNS3 REST API v3 to identify compute nodes, console ports, and link connections.
- Correlates live Cisco `show cdp neighbors detail` to detect device IDs, remote capabilities, and IP addresses.
- Auto-reconciles added and removed nodes, mapping local and remote interface labels (e.g. `FastEthernet0/0` <-> `FastEthernet1/0`).
- Prevents duplicate device records and records topology mutation events in `discovered_topology_changes`.

### B. Configuration Drift Detection & Backup Engine
- Captures running configurations from live Cisco devices (`show running-config`).
- Strips transient console timestamp noise (`%SYS-5-CONFIG_I`) before computing cryptographic SHA-256 checksums.
- Sanitizes sensitive credentials (`password 7`, `enable secret`) to ensure secure storage.
- Generates unified line-by-line diffs between any two snapshots.
- Classifies drift across 5 core categories: `interfaces`, `ip_addresses`, `shutdown_state`, `vlans`, and `routing`.
- Provides safe, operator-confirmed configuration rollback (`restore_configuration`).

### C. Automated Fault Recovery (Approval-Based)
- Analyzes active network incidents in real time (`Interface Down`, `Link Failure`, `Duplex Mismatch`).
- Generates structured remediation recommendations with root cause explanation, proposed Cisco commands, expected outcome, and rollback commands.
- **Safety Protocol:** Requires explicit operator approval. Validates all commands against a strict whitelist `PERMITTED_COMMAND_PATTERNS`.
- Executes approved commands through the CLI driver, captures command output, and performs live post-recovery state verification (`show ip interface brief`).
- Automatically resolves incidents in SQLite only after verified operational recovery, logging tamper-evident audit trails in `recovery_audit_logs`.

### D. Network Impact & Dependency Analysis
- Constructs a directed graph of network dependencies from core gateways down to leaf switches and VPCS.
- Evaluates severed links and correlates with active incidents.
- **Distinguishes Confirmed Failures from Suspected Impact:**
  - *Confirmed Offline:* Device has an active incident or failed health probes.
  - *Suspected Impact:* Upstream link severed, isolating downstream reachability.
- Evaluates affected IP subnets (e.g. `192.168.10.0/24`, `192.168.20.0/24`).
- Calculates impact severity ratings (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) and generates persistent Network Impact Reports.

### E. Telemetry & Protocol Monitoring
- **Interface Monitoring:** Polling `show ip interface brief` and `show interfaces` for administrative/operational transitions, byte counters, and error drops.
- **Link Failure Detection:** Multi-source correlation combining GNS3 link status, interface telemetry, and end-to-end connectivity probes.
- **Root Cause Analysis (RCA):** Rule-based upstream correlation engine identifying root failures and grouping dependent symptoms.
- **Routing Protocol Monitoring:** Continuous tracking of OSPF neighbors (`show ip ospf neighbor`) and routing tables (`show ip route`).
- **Real Syslog & Trap Receiver:** Built-in UDP 514 syslog server parsing RFC 3164/5424 facility and severity levels.
- **Layer 2 & Loop Detection:** Real-time MAC address table tracking, duplex mismatch detection, and Spanning Tree Protocol (STP) state monitoring.
- **Performance Diagnostics:** Exponentially Weighted Moving Average (EWMA) latency baselining, CPU/RAM utilization polling, and anomaly detection.

---

## 3. Technology Stack

| Layer | Technology | Justification & Role |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3 + FastAPI | Asynchronous ASGI framework with automatic OpenAPI validation and minimal boilerplate. |
| **Server Engine** | Uvicorn | Lightweight, production-grade ASGI web server running locally on Windows. |
| **Database** | SQLite (Standard Library) | Serverless relational database with WAL mode and foreign key cascading. |
| **CLI & Device Control** | Netmiko / Telnet / Socket | Direct console communication with Cisco IOS routers and EtherSwitches. |
| **Monitoring Engine** | Windows Subprocess `ping.exe` | Genuine OS ICMP probes with response time extraction and packet loss calculation. |
| **Concurrency** | `ThreadPoolExecutor` + `asyncio` | Thread-limited concurrent probing (max 5 threads) to prevent process flooding. |
| **Network Simulator** | GNS3 REST API v3 (`httpx`) | Communicates with GNS3 controller (`http://127.0.0.1:3080`) to inspect and manipulate nodes. |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | High-contrast NOC dark theme, responsive sidebar layout, HTML5 Canvas topology, no heavy npm dependencies. |
| **Visualization** | Chart.js | Real-time round-trip latency (RTT ms) health charts. |

---

## 4. System Architecture

```mermaid
graph TD
    subgraph Live Network Environment
        R1[Cisco 3725 Router R1]
        SW1[EtherSwitch SW1]
        SW2[EtherSwitch SW2]
        VPCS[VPCS Workstations]
        GNS3_API[GNS3 REST API v3<br/>Port 3080]
    end

    subgraph Backend Engines
        DISC[Network Discovery Engine<br/>network_discovery.py]
        DRIFT[Config Drift Engine<br/>config_drift.py]
        RECOV[Automated Recovery Manager<br/>recovery_manager.py]
        IMPACT[Impact Analysis Engine<br/>impact_analysis.py]
        CLI[Telnet/Netmiko CLI Manager<br/>cli_manager.py]
        RCA[Root Cause Analysis Engine<br/>rca_engine.py]
        ROUTING[Routing Monitor<br/>routing_monitor.py]
        IF_MON[Interface & Link Monitors]
        SYSLOG[Syslog Receiver UDP 514]
    end

    subgraph Storage Layer
        DB[(SQLite Database<br/>network_monitoring.db)]
    end

    subgraph Frontend NOC Dashboard
        UI_DASH[Operations Dashboard]
        UI_DISC[Network Discovery View]
        UI_DRIFT[Config Drift & Backups]
        UI_RECOV[Recovery Center]
        UI_IMPACT[Impact Analysis View]
        UI_TOPO[Interactive Topology Canvas]
    end

    GNS3_API --> DISC
    R1 & SW1 <--> CLI
    CLI --> DRIFT & RECOV & IF_MON & ROUTING
    DISC & DRIFT & RECOV & IMPACT & RCA & ROUTING & SYSLOG --> DB
    DB --> UI_DASH & UI_DISC & UI_DRIFT & UI_RECOV & UI_IMPACT & UI_TOPO
```

---

## 5. Source Code Directory Structure

```
network/
├── backend/
│   ├── main.py                 # FastAPI application server and REST API routes
│   ├── database.py             # SQLite schema, migrations, connection pool, and CRUD helpers
│   ├── models.py               # Pydantic data schemas and IPv4 validation
│   ├── monitoring.py           # Windows OS ping subprocess execution & background worker
│   ├── fault_detection.py      # State machine for failure threshold & alert lifecycle
│   ├── gns3_client.py          # REST API client for GNS3 v2 and v3 controllers
│   ├── gns3_sync.py            # GNS3 node and link synchronization manager
│   ├── cli_manager.py          # Telnet/Netmiko driver for live Cisco CLI execution
│   ├── network_discovery.py    # Automatic network discovery & CDP neighbor correlation
│   ├── config_drift.py         # Configuration backup, SHA-256 checksum, unified diff, and rollback
│   ├── recovery_manager.py     # Approval-based automated fault recovery & post-recovery verification
│   ├── impact_analysis.py      # Dependency graph blast-radius analysis & subnet impact evaluation
│   ├── interface_monitor.py    # Live Cisco interface state and transition monitoring
│   ├── link_monitor.py         # Multi-source link failure detection engine
│   ├── rca_engine.py           # Root Cause Analysis correlation engine
│   ├── routing_monitor.py      # OSPF neighbor and routing table monitor
│   ├── syslog_receiver.py      # UDP 514 Syslog and SNMP trap receiver server
│   ├── l2_monitor.py           # Layer 2 MAC table, STP, and duplex mismatch monitor
│   ├── performance_monitor.py  # EWMA latency baselining and anomaly detection
│   └── diagnostics.py          # Advanced diagnostic traceroute and port testing
├── frontend/
│   ├── index.html              # Comprehensive NOC single-page application structure
│   ├── styles.css              # High-contrast dark NOC theme and responsive styling
│   └── app.js                  # Frontend controllers, modals, Cytoscape topology, and API polling
├── scripts/
│   └── verify_advanced_features.py  # 14-point automated live verification test suite
├── launcher.py                 # Master system controller and GNS3 orchestrator
├── START_SYSTEM.bat            # One-click Windows startup batch script
├── HOW_TO_RUN_دليل_التشغيل.md   # Unified user run guide (Arabic & English)
├── requirements.txt            # Python package dependencies
└── README.md                   # Complete system technical documentation
```

---

## 6. REST API Reference

### Network Discovery
- `POST /api/discovery/run` — Trigger manual or background network discovery.
- `GET /api/discovery/status` — Get status of latest discovery pass.
- `GET /api/discovery/runs` — List historical discovery runs.
- `GET /api/discovery/changes` — Retrieve topology mutation logs.

### Configuration Backups & Drift Detection
- `POST /api/config/backup/{device_id}` — Capture running configuration from live Cisco device.
- `GET /api/config/backups` — List stored configuration backups.
- `GET /api/config/backups/{backup_id}` — Retrieve sanitized configuration text.
- `POST /api/config/compare` — Compare two snapshots and generate unified diff with drift categorization.
- `POST /api/config/drift/check/{device_id}` — Check live device against its baseline snapshot.
- `GET /api/config/drift/history` — List historical configuration drift events.
- `POST /api/config/restore/{device_id}` — Roll back device to a selected configuration snapshot.

### Fault Recovery Center
- `GET /api/recovery/recommendations` — Fetch active recovery recommendations.
- `POST /api/recovery/recommendations/generate` — Trigger on-demand recommendation scan.
- `POST /api/recovery/recommendations/{rec_id}/approve` — Approve and execute recovery with verification.
- `POST /api/recovery/recommendations/{rec_id}/reject` — Reject a proposed recovery action.
- `GET /api/recovery/audit-logs` — Retrieve tamper-evident recovery audit logs.

### Network Impact Analysis
- `GET /api/impact/latest` — Fetch latest Network Impact Report.
- `POST /api/impact/analyze` — Run instant dependency graph blast-radius analysis.
- `GET /api/impact/reports` — List historical impact reports.

### Interface & Link Monitoring
- `GET /api/interfaces/{device_id}` — Get interface states, IP addresses, speeds, and error counters.
- `POST /api/interfaces/poll/{device_id}` — Poll interface states on demand via Cisco CLI.
- `GET /api/links` — List topology connections with evaluated health status.
- `POST /api/links/evaluate` — Run link failure evaluation.

### Root Cause Analysis & Protocols
- `GET /api/rca/latest` — Get latest Root Cause Analysis correlation.
- `GET /api/routing/ospf` — List discovered OSPF neighbors and adjacency states.
- `GET /api/routing/table/{device_id}` — Inspect device routing table.
- `GET /api/syslog/messages` — Fetch received syslog messages.

---

## 7. Automated 14-Point Live Verification Suite

The system includes an automated test suite ([scripts/verify_advanced_features.py](file:///f:/Projects/network/scripts/verify_advanced_features.py)) that executes against live Cisco 3725 routers, switches, and the GNS3 REST API:

```powershell
python scripts/verify_advanced_features.py
```

### Verification Outcome: 14 / 14 Tests Passed (100.0%)

| # | Test Scenario | Verification Method | Expected Outcome | Actual Result | Status |
|:---:|:---|:---|:---|:---|:---:|
| **1** | Add new router in GNS3 & verify discovery | `client.create_node()` via GNS3 API + `discover_network()` | Discovered in DB, added to devices, change logged | GNS3 node created, discovered in DB: `True`, Total Discovered=8 | **PASS** |
| **2** | Add new link & verify topology synchronization | GNS3 link creation + `discover_network()` pass | Synchronize link endpoints, local & remote interface labels | Synchronized 6 topology links with interface labels mapped | **PASS** |
| **3** | Change actual Cisco interface configuration | Live Cisco CLI `configure terminal -> description` on R1 Fa0/1 | Configuration executed on live router | Configured description on R1 Fa0/1 via Cisco CLI | **PASS** |
| **4** | Verify configuration drift detection | `config_drift.check_device_drift(13)` vs baseline | Detect configuration drift and classify as interface change | Drift detected: `True`. Categories: `['interfaces']` | **PASS** |
| **5** | Compare two actual configuration backups | `config_drift.compare_snapshots()` unified diff | Generate line-by-line diff with added/removed lines | Unified diff generated showing modified description | **PASS** |
| **6** | Create an interface failure | CLI `shutdown` on R1 Fa0/1 + `interface_monitor` poll | Detect transition to administratively down, raise incident | Active incident created for Fa0/1 `administratively down` | **PASS** |
| **7** | Automated recovery recommendation generation | `recovery_manager.generate_recommendations()` | Generate structured recommendation with `no shutdown` | Recommendation generated in `pending_approval` state | **PASS** |
| **8** | Operator approval & execution of recovery | `execute_approved_recovery(rec_id, operator='admin')` | Execute via CLI, verify post-recovery state, log audit | Status: `executed_success`, Verified: UP (Oper: up, Admin: up) | **PASS** |
| **9** | Verify actual Cisco command execution | Inspect `execution_output` captured from console | Raw prompt output contains `R1#`, commands parsed | Captured genuine Cisco output from live console prompt | **PASS** |
| **10** | Post-recovery state verification & incident resolution | Poll device interface status & active faults list | Interface verified UP/UP, active incident resolved, audit recorded | Fa0/1 `oper_status='up'`, incident cleared, audit logged | **PASS** |
| **11** | Disconnect upstream link | CLI `shutdown` on primary uplink R1 Fa0/0 + link poll | Detect link failure through multi-source evidence | Uplink disconnected, evaluated link status: `'failed'` | **PASS** |
| **12** | Network dependency & cascade impact analysis | `impact_analyzer.analyze_network_impact()` | Isolate root failure, calculate blast-radius, evaluate subnets | Severity=`CRITICAL`, Total Affected=6 (Confirmed=1, Suspected=5) | **PASS** |
| **13** | Dashboard real-time API endpoint health | HTTP GET against live FastAPI endpoints | All endpoints return HTTP 200 OK with live telemetry | HTTP 200 OK across `/dashboard/stats`, `/discovery/status`, `/config/backups`, etc. | **PASS** |
| **14** | Telemetry SQLite persistence after restart | Query SQLite tables across all 4 advanced features | Persistent relational storage with complete integrity | Discovery Runs, Backups, Drift Records, Recs, Audits, Impact Reports persisted | **PASS** |

---

## 8. Installation and Execution Guide

### System Requirements
- Operating System: Windows 10 or Windows 11 (64-bit).
- Python: Version 3.10 or newer (tested with Python 3.11).
- GNS3: GNS3 2.2+ or 3.0+ (Optional, for live simulator topology).

### One-Click System Startup
Double-click the **`START_SYSTEM.exe`** standalone executable (or `START_SYSTEM.bat`) in the project root:
- Automatically starts the GNS3 VM and local server (Port 3080).
- Boots network devices (R1, SW1, SW2, PC1-PC4).
- Starts the FastAPI backend web server (Port 8000).
- Launches the browser dashboard at `http://127.0.0.1:8000`.

### Manual Startup
```powershell
# 1. Install dependencies
python -m pip install -r requirements.txt

# 2. Start FastAPI server
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```
Open your browser at: **`http://127.0.0.1:8000`**

---

## 9. Graduation Project Supervisor Defense Q&A

**Q1: How does NetFault NOC detect configuration drift without third-party agents?**  
*Answer:* NetFault NOC connects directly to Cisco IOS via Telnet / Netmiko, executes `show running-config`, strips transient timestamps (`%SYS-5-CONFIG_I`), and generates SHA-256 checksums. Comparing checksums and running Python's `difflib.unified_diff` isolates additions and deletions, categorizing them into interfaces, IP addresses, shutdown states, VLANs, and routing.

**Q2: What prevents automated recovery from executing dangerous or destructive commands?**  
*Answer:* Two strict safety layers are enforced:
1. **Approval Gate:** Recommendations default to `pending_approval` state, requiring operator confirmation.
2. **Strict Regex Whitelist:** Commands are validated against `PERMITTED_COMMAND_PATTERNS` (`no shutdown`, `duplex full`, etc.). Destructive commands or arbitrary scripts are blocked and logged.

**Q3: How does the system distinguish Confirmed Failures from Suspected Impact?**  
*Answer:* Confirmed failures represent nodes with active fault incidents or failing direct ICMP health checks. Suspected impact represents healthy downstream nodes isolated by an upstream gateway or link failure, identified through directed dependency graph traversal.
