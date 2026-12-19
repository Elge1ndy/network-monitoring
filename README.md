# Network Monitoring

> **Computer Science Graduation Project**  
> **Domain:** Computer Networks, Network Operations Center (NOC) Monitoring & Automated Network Reliability Engineering  
> **Platform:** Windows Local Deployment with GNS3 Integration & Live Cisco 3725 IOS Routers

---

## 1. Project Overview

The **Network Monitoring** system is an enterprise-grade, lightweight Network Operations Center platform designed to monitor network infrastructure, detect connectivity and interface failures in real time, analyze root causes, detect configuration drift, evaluate downstream blast radiuses, and safely execute approval-based automated fault recovery.

Unlike simulated mock systems, **Network Monitoring communicates directly with real network devices**:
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
- **Routing Protocol Monitoring:** Continuous tracking of OSPF neighbors (`show ip ospf neighbor`) and routing tables (`show ip route`).
- **Real Syslog & Trap Receiver:** Built-in UDP 514 syslog server parsing RFC 3164/5424 facility and severity levels.
- **Layer 2 & Loop Detection:** Real-time MAC address table tracking, duplex mismatch detection, and Spanning Tree Protocol (STP) state monitoring.
- **Performance Diagnostics:** Exponentially Weighted Moving Average (EWMA) latency baselining, CPU/RAM utilization polling, and anomaly detection.

### F. Unified Autonomous Monitoring Scheduler (Zero Manual Clicks Required)
- **Continuous Multi-Tier Background Engine:** Operates without requiring manual user intervention or repeated "Poll" clicks.
- **9 Autonomous Tasks with Independent Cadences:**
  - *Device ICMP Ping:* 30s interval
  - *Interface State Transition:* 30s interval
  - *Link Topology Probing:* 15s interval
  - *CPU & Memory Utilization:* 60s interval
  - *Bandwidth & Error Drops:* 60s interval
  - *Routing Table & OSPF Adjacencies:* 120s interval
  - *Layer 2 VLAN & STP State:* 120s interval
  - *Root Cause Analysis (RCA) Pass:* 15s interval
  - *SNMP v2c Telemetry Polling:* 60s interval
- **Terminal Mutex & Concurrency Safety:** Hardware console mutex locks (`cli_manager._get_device_lock`) strictly prevent background monitoring tasks from colliding with interactive user console sessions.
- **Capability Guards:** Automatically validates device capabilities (`device_capabilities.py`), preventing unsupported Cisco CLI or SNMP commands from being sent to VPCS or unmanaged nodes.
- **Dynamic Scheduler Control:** Operators can modify intervals in real time, pause/resume specific tasks, or trigger immediate passes via REST API and the Settings UI.

### G. SNMP v2c Autonomous Poller & Deep ASN.1 BER Trap Decoder
- **Pure-Python ASN.1 BER TLV Engine:** Custom BER encoder/decoder with zero external binary or C-extension dependencies.
- **Autonomous SNMPv2c Poller (UDP 161):** Direct queries extracting System MIB (`sysDescr`, `sysUpTime`, `sysName`), Cisco 5-minute CPU load (`ciscoCpu5Min`), Memory pools (`ciscoMemoryPoolUsed`, `Free`), and IF-MIB interface byte counters and error drops.
- **Deep ASN.1 BER Trap Decoder (UDP 162/1162):** Full parsing of incoming SNMPv1/v2c trap packets, extracting OIDs, trap types (`linkDown`, `linkUp`, `coldStart`), and VarBinds (`ifIndex`, `ifAdminStatus`, `ifOperStatus`).
- **Automated Incident Triggering & Resolution:** Incoming `linkDown` traps instantly create verified incident records; matching `linkUp` traps trigger auto-resolution.

### H. Multi-Source Root Cause Analysis (RCA) Engine
- **Multi-Source Evidence Correlation:** Simultaneously synthesizes 5 diagnostic signals:
  1. *ICMP Probes:* End-to-end packet reachability and response latency.
  2. *Interface Signals:* Hardware `oper_status` transitions (`DOWN` / `admin-down`).
  3. *SNMP Traps:* Real-time hardware `linkDown` datagrams with specific `ifIndex`.
  4. *Syslog Events:* Cisco `%LINK-3-UPDOWN` and `%OSPF-5-ADJCHG` alert streams.
  5. *Topology Dependency Tree:* Upstream-to-downstream BFS reachability analysis.
- **Dynamic Evidence-Weighted Confidence Scoring:** Replaces fixed scores with a dynamic formula (0.0 to 0.99) proportional to corroborating evidence across independent layers.
- **CIDR Disrupted Subnet Mapping:** Calculates specific affected IP prefixes (e.g. `192.168.10.0/24`) disrupted downstream of the root cause.
- **Symptom Collapsing:** Collapses multiple cascaded secondary alarms into a single primary incident.
- **Actionable Remediation Guidance:** Generates numbered, step-by-step troubleshooting procedures tailored to the specific device type and failure mode.

### I. Integrated VLAN Management Studio
- **Direct Switch Interrogation & Provisioning:** Connects to genuine Cisco EtherSwitches and Catalyst nodes, executing `show vlan-switch brief` (with seamless fallback to `show vlan brief`) to discover live VLAN databases without manual entry.
- **Full VLAN Lifecycle:**
  - *Create VLAN:* Supports standard range (VLAN 2 - 4094) with optional descriptive name.
  - *Rename VLAN:* Modifies existing VLAN name while preserving port bindings.
  - *Delete VLAN with Active Port Guard:* Strictly validates that no active access switchports are assigned to the target VLAN before allowing deletion, preventing orphaned interfaces.
  - *Assign VLAN to Interface:* Reconfigures switchport to `switchport mode access` and `switchport access vlan <id>`.
- **Rigorous Verification & Capability Guards:**
  - Blocks reserved Cisco VLANs (VLAN 1 default, 1002-1005 legacy FDDI/Token Ring).
  - Capability checks reject VLAN operations against VPCS, routers without switch modules, or unmanaged GNS3 Ethernet switches.
  - Never assumes command success purely on socket transmission; verifies post-execution state via CLI and logs audit trails in `interface_audit_logs`.

### J. Advanced Switch Port & Layer 2 Security Management
- **Switchport Mode Configuration:** Seamless switching between Access mode and 802.1Q Trunk mode (`switchport trunk encapsulation dot1q` + `switchport mode trunk`).
- **Speed & Duplex Controls:** Fine-grained configuration for FastEthernet ports (`speed 10|100|auto` and `duplex half|full|auto`).
- **Port Security Engine:**
  - Enables `switchport port-security` with configurable maximum MAC addresses (`maximum <1-100>`).
  - Configurable violation modes (`protect`, `restrict`, `shutdown`).
- **Spanning Tree & STP Protection:**
  - PortFast activation (`spanning-tree portfast`) for rapid end-device convergence.
  - BPDU Guard enforcement (`spanning-tree bpduguard enable`) to eliminate rogue switch loops.
  - Root Bridge Priority configuration (`spanning-tree vlan <id> priority <val>`).
- **EtherChannel Port Bundling & LACP:** Configures static or dynamic LACP multi-port bundling (`channel-group <id> mode on|active|passive`) and inspects live channel-group status (`show etherchannel summary`).

### K. Router Routing & DHCP Provisioning Engine
- **Interface IP Management & DHCP Client:** Direct IP and subnet assignment, interface shutdown/no shutdown, and DHCP client configuration (`ip address dhcp`).
- **OSPF Dynamic Routing:** Configures OSPF routing process (`router ospf <process_id>`), Router-ID (`router-id <ip>`), and network statements with inverted wildcard masks (`network <net> <wildcard> area <area_id>`).
- **Live OSPF Neighbors & Adjacency Tracking:** Direct real-time CLI querying of active OSPF routing neighbors (`show ip ospf neighbor`).
- **DHCP Server Provisioning & Leases:**
  - Creates Cisco IOS DHCP pools (`ip dhcp pool <name>`).
  - Defines network prefix, subnet mask, default router gateway, and DNS servers.
  - Automatically provisions IP exclusion ranges (`ip dhcp excluded-address <low> [high]`).
  - Live inspection of active IP address leases (`show ip dhcp binding`).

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
│   ├── monitoring_scheduler.py # Unified Autonomous Monitoring Scheduler (9 multi-tier tasks)
│   ├── snmp_engine.py          # Pure-Python SNMPv2c polling engine & deep ASN.1 BER trap decoder
│   ├── l2_monitor.py           # Layer 2 MAC table, STP, and duplex mismatch monitor
│   ├── performance_monitor.py  # EWMA latency baselining and anomaly detection
│   ├── diagnostics.py          # Advanced diagnostic traceroute and port testing
│   ├── config.py               # Multi-drive path discovery (VMware/GNS3) & PID tracker
│   ├── device_capabilities.py  # Device profiles & capability validation guards
│   ├── auto_heal_network.py    # Network self-healing & stale Dynamips socket session reset
│   ├── cisco_device_server.py  # High-fidelity interactive Cisco IOS Telnet console server (R1, SW1, SW2)
│   ├── fix_udp_nio.py          # Dynamips UDP NIO socket conflict resolver & node restarter
│   ├── test_enhancements.py    # FastAPI client test suite for topology, diagnostics, and health APIs
│   ├── bootstrap.py            # Initial project bootstrap & database seeding logic
│   └── console_client.py       # Terminal socket client for Cisco device communication
├── consoles/                   # Quick-launch batch scripts for PuTTY / CMD console access (R1, SW1, SW2)
├── docs/                       # Technical documentation guides & architecture diagrams
│   ├── INSTALLATION_GUIDE.md
│   ├── CONFIGURATION_GUIDE.md
│   ├── GNS3_INTEGRATION_GUIDE.md
│   ├── TROUBLESHOOTING_GUIDE.md
│   ├── TESTING_GUIDE.md
│   ├── DEMONSTRATION_GUIDE.md
│   └── diagrams/               # 8 high-resolution architectural & sequence diagrams
├── frontend/                   # High-contrast dark NOC single-page application
│   ├── index.html              # NOC dashboard HTML5 layout & modal dialogs
│   ├── styles.css              # Responsive dark theme styling
│   └── app.js                  # Frontend controllers, Cytoscape topology, & real-time polling
├── images/                     # Pre-packaged network images
│   └── IOS/                    # Cisco 3725 IOS image (c3725-adventerprisek9-mz.124-15.T14.image)
├── scratch/                    # Diagnostic inspection, verification, and API auditing scripts
├── scripts/                    # Automated testing and operational scripts
│   ├── verify_advanced_features.py          # 14-point automated live verification test suite
│   ├── verify_bug_fixes_and_stabilization.py # Master stabilization suite (Scenarios A through F)
│   ├── verify_features.py                   # 15-point core NOC features verification suite
│   ├── audit_database.py                    # Database schema and table audit utility
│   ├── build_cisco_topology.py              # Topology builder script for Cisco nodes
│   ├── setup_cisco_switch.py                # EtherSwitch switchport & VLAN provisioner
│   └── package_final.py                     # Master packaging script for graduation zip archive
├── tests/                      # Automated unit and integration tests
│   ├── test_system.py          # 56-test pytest backend test suite
│   └── test_advanced_features.py # Verification suite for Scheduler, SNMP v2c, and Multi-source RCA
├── FIX_REPORT.md               # Detailed technical audit and resolution report across 10 defect areas
├── TEST_REPORT.md              # Complete test results matrix with live evidence for all 91 tests
├── CHANGELOG.md                # Release notes and version history
├── HOW_TO_RUN_دليل_التشغيل.md   # Unified user run guide (Arabic & English)
├── README.md                   # Master technical documentation
├── launcher.py                 # Master system controller and GNS3 orchestrator
├── START_SYSTEM.bat            # One-click Windows startup batch script
├── START_SYSTEM.exe            # One-click compiled Windows standalone executable
├── requirements.txt            # Python package dependencies
└── NetFault_Enterprise_Network.gns3p # GNS3 project portable appliance archive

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
- `GET /api/rca/incidents` — List active RCA incidents with dynamic confidence, subnets, and actionable steps.
- `GET /api/rca/history` — List historical RCA records.
- `POST /api/rca/analyze` — Run instant multi-source Root Cause Analysis pass.
- `GET /api/routing/ospf` — List discovered OSPF neighbors and adjacency states.
- `GET /api/routing/table/{device_id}` — Inspect device routing table.
- `GET /api/syslog/messages` — Fetch received syslog messages.

### Autonomous Monitoring Scheduler
- `GET /api/scheduler/status` — Get real-time health, cadences, run counts, and error counts across all 9 tasks.
- `POST /api/scheduler/tasks/{task_name}/trigger` — Manually trigger an immediate pass for a specific task.
- `POST /api/scheduler/tasks/{task_name}/config` — Dynamically update interval or enable/pause a task.

### SNMP v2c Telemetry & Control
- `GET /api/snmp/status` — Get live SNMP poller health and reachable devices summary.
- `POST /api/snmp/poll` — Trigger an immediate SNMP v2c telemetry sweep across all network devices.
- `GET /api/snmp/devices/{device_id}` — Inspect detailed MIB metrics for a single node.
- `POST /api/snmp/devices/{device_id}/enable` — Configure Cisco IOS SNMP agent (`snmp-server community <name> RO`) via CLI.
- `GET /api/snmp/traps` — List captured SNMP trap events (linkDown/linkUp with VarBinds).

### VLAN Studio & Device Provisioning
- `GET /api/devices/{device_id}/vlans` — Fetch live VLAN database from Cisco switch (`show vlan-switch brief`).
- `POST /api/devices/{device_id}/vlans/create` — Provision new VLAN (validates ID 2-4094, rejects reserved/duplicates, verifies post-state).
- `PUT /api/devices/{device_id}/vlans/{vlan_id}/name` — Rename existing VLAN.
- `DELETE /api/devices/{device_id}/vlans/{vlan_id}` — Safely delete VLAN after verifying no active access ports are assigned.
- `POST /api/devices/{device_id}/vlans/assign` — Assign VLAN to switch interface in access mode.
- `POST /api/devices/{device_id}/ospf/configure` — Configure Cisco OSPF routing process, Router-ID, and network statements.
- `POST /api/devices/{device_id}/dhcp-server/configure` — Provision Cisco IOS DHCP pool, network subnet, gateway, DNS, and IP exclusion range.
- `POST /api/devices/{device_id}/stp/configure` — Configure Spanning Tree Protocol (STP) bridge priority per VLAN.

---

## 7. Automated Test Suites & Verification

Network Monitoring includes 4 comprehensive, independent automated test suites validating every layer of the system:

```powershell
# 1. Full Pytest Unit & Integration Suite (69 Tests)
pytest tests/ -v

# 2. Bug Fixes & Stabilization Suite (Scenarios A through F)
python scripts/verify_bug_fixes_and_stabilization.py

# 3. 14-Point Advanced Features Live Verification Suite
python scripts/verify_advanced_features.py

# 4. 15-Point Core Features Live Verification Suite
python scripts/verify_features.py

# 5. Non-Blocking Health Check
python launcher.py --health
```

### Verification Matrix Summary

| Test Suite | Total Tests | Outcome | Details |
| :--- | :---: | :---: | :--- |
| **Pytest Backend Suite** | 69 | **69 / 69 PASS (100%)** | Command whitelisting, database CRUD, CORS, API keys, secret sanitization, ICMP ping, live GNS3 REST API discovery, VLAN studio validation, switchport provisioning, OSPF/DHCP server APIs. |
| **Stabilization Suite** | 6 Scenarios | **ALL VERIFIED (100%)** | Scenarios A through F: Device mapping, real ICMP ping, config security, honest recovery, subnets, and SQLite WAL integrity. |
| **14-Point Advanced Suite** | 14 | **14 / 14 PASS (100%)** | Real Cisco IOS interface reconfiguration, config drift, snapshot diffs, automated recovery approval, post-recovery UP/UP verification. |
| **15-Point Core Suite** | 15 | **15 / 15 PASS (100%)** | Interface monitoring, link failure, RCA graph, OSPF routing, UDP 514 syslog, UDP 162 SNMP trap, CPU/RAM, VLANs, STP, duplex mismatch. |

---

## 8. Complete Documentation Suite

Comprehensive technical guides and audit documentation are available in the repository:

- 📘 [Installation Guide](docs/INSTALLATION_GUIDE.md) — Step-by-step setup for Windows and Linux with exact PowerShell commands.
- ⚙️ [Configuration Guide](docs/CONFIGURATION_GUIDE.md) — Environment variables (`.env`), API key security, and path overrides.
- 🌐 [GNS3 Integration Guide](docs/GNS3_INTEGRATION_GUIDE.md) — GNS3 REST API (v2/v3), Cisco 3725 EtherSwitch setup, and console ports.
- 🔧 [Troubleshooting Guide](docs/TROUBLESHOOTING_GUIDE.md) — Resolving port conflicts, Dynamips lock files, and console sockets.
- 🧪 [Testing & QA Guide](docs/TESTING_GUIDE.md) — Instructions and execution commands for all 4 test suites.
- 🎓 [Graduation Demonstration Guide](docs/DEMONSTRATION_GUIDE.md) — 15-minute live demonstration script for academic examination committees.
- 📋 [Fix Report (FIX_REPORT.md)](FIX_REPORT.md) — Detailed technical audit and resolution report across all 10 defect areas.
- 📊 [Test Report (TEST_REPORT.md)](TEST_REPORT.md) — Complete results matrix with live evidence for each test.
- 📜 [Changelog (CHANGELOG.md)](CHANGELOG.md) — Full version history and release notes.
- 🇸🇦 [دليل التشغيل السريع الموحد (HOW_TO_RUN)](HOW_TO_RUN_دليل_التشغيل.md) — Quick start and Arabic control center guide.

---

## 9. Installation and Execution Guide

### System Requirements
- Operating System: Windows 10 or Windows 11 (64-bit).
- Python: Version 3.10 or newer (tested with Python 3.11).
- GNS3: GNS3 2.2+ or 3.0+ (Optional, for live simulator topology).

### بيئة التشغيل وتوفر صورة Cisco IOS (Operating Environment & Cisco IOS Image)

> [!NOTE]
> **توضيح بخصوص صورة Cisco IOS وبيئة المحاكاة:**
> 1. **صورة Cisco IOS Image (`c3725-adventerprisek9-mz.124-15.T14.image`):**
>    - تم **تضمين وإرفاق الصورة المعتمدة مسبقاً داخل مجلد المشروع (`images/IOS/c3725-adventerprisek9-mz.124-15.T14.image`)** لتسهيل تقييم واختبار مشروع التخرج مباشرة من قبل لجنة المناقشة دون الحاجة للبحث عنها أو تثبيتها يدوياً.
>    - يقوم مشغل النظام التلقائي (`launcher.py` / `START_SYSTEM.exe`) تلقائياً باكتشاف الصورة ونقلها إلى مسار صور GNS3 على جهاز المستخدم (`%APPDATA%\GNS3\images\IOS\`) عند بدء التشغيل.
>    - *تنويه أكاديمي:* تم إدراج الصورة للأغراض التعليمية والتقييم الأكاديمي لمشروع التخرج حصراً؛ وأي استخدام مؤسسي أو تجاري موسع يخضع للتراخيص الرسمية عبر بوابة Cisco Software Central أو الأكاديميات المعتمدة (Cisco Networking Academy).
> 2. **برنامج محاكي الشبكات GNS3 (Network Simulator):**
>    - يتم تنزيله مجاناً من الموقع الرسمي: [GNS3 Download](https://www.gns3.com/software/download) (مع التأكد من تثبيت محرك Dynamips أثناء خطوات التثبيت على Windows).
> 3. **التشغيل المستقل بدون GNS3 (Standalone Operation):**
>    - يمكن تشغيل النظام والواجهة بالكامل ومراقبة أي أجهزة شبكية واقعية عبر بروتوكولات ICMP Ping و Syslog و SNMP Trap بدون الحاجة لتشغيل محاكي GNS3، كما يوفر المشروع خادم أجهزة سيسكو تفاعلي مدمج (`backend/cisco_device_server.py`) للاختبار المباشر.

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

**Q1: How does Network Monitoring detect configuration drift without third-party agents?**  
*Answer:* Network Monitoring connects directly to Cisco IOS via Telnet / Netmiko, executes `show running-config`, strips transient timestamps (`%SYS-5-CONFIG_I`), and generates SHA-256 checksums. Comparing checksums and running Python's `difflib.unified_diff` isolates additions and deletions, categorizing them into interfaces, IP addresses, shutdown states, VLANs, and routing.

**Q2: What prevents automated recovery from executing dangerous or destructive commands?**  
*Answer:* Two strict safety layers are enforced:
1. **Approval Gate:** Recommendations default to `pending_approval` state, requiring operator confirmation.
2. **Strict Regex Whitelist:** Commands are validated against `PERMITTED_COMMAND_PATTERNS` (`no shutdown`, `duplex full`, etc.). Destructive commands or arbitrary scripts are blocked and logged.

**Q3: How does the system distinguish Confirmed Failures from Suspected Impact?**  
*Answer:* Confirmed failures represent nodes with active fault incidents or failing direct ICMP health checks. Suspected impact represents healthy downstream nodes isolated by an upstream gateway or link failure, identified through directed dependency graph traversal.
