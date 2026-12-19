# NetFault NOC — Graduation Project Live Demonstration Guide

> **Audience:** Graduation Project Examination Committee / Academic Evaluators  
> **Topic:** Intelligent Network Fault Detection & Automated Recovery System  
> **Duration:** 15–20 minutes  

---

## 1. Demonstration Scenario Overview

This walkthrough is designed to prove that NetFault NOC is a **production-grade, genuine network management system** operating with **zero mock data** against real Cisco 3725 IOS devices in GNS3.

---

## 2. Step-by-Step Live Demonstration Script

### Act 1: System Startup & Real Architecture (2 Minutes)
1. **Launch the Master NOC Center**:
   Open PowerShell and execute:
   ```powershell
   python launcher.py --menu
   ```
   Show the committee the Arabic & English unified control interface.
2. Select `[1]` to launch all services.
   - Point out that GNS3 Server on port 3080 and FastAPI on port 8000 are started.
   - Show that the GNS3 simulation GUI opens alongside the Web Dashboard (`http://127.0.0.1:8000`).
3. Show the **PuTTY Consoles** (`[3]`):
   - Open PuTTY for **R1 Router** (port 5000) and **SW1 Switch** (port 5002).
   - Type `show version` on R1 to demonstrate genuine Cisco IOS 12.4 Enterprise software running on Dynamips.

---

### Act 2: Healthy Network Baseline & Dashboard Telemetry (3 Minutes)
1. In the Web Dashboard (`http://127.0.0.1:8000`):
   - **Interactive Topology**: Show the live HTML5 Canvas topology with green status indicators across R1, SW1, SW2, PC1–PC4.
   - **Device Telemetry**: Click on **SW1**. Show that the system displays genuine Cisco EtherSwitch data:
     - 5 VLANs (`VLAN 1 default` with FastEthernet switchports).
     - STP State (Root Bridge: `c201.0e10.0000`, 5 Designated Forwarding Ports).
   - **Live Latency Graph**: Show real ICMP round-trip latency (RTT ~0.5ms–4.0ms) updated continuously.

---

### Act 3: Fault Injection & Real-Time Detection (4 Minutes)
1. **Inject a Real Interface Fault on Cisco Router R1**:
   - In R1's PuTTY console, shut down the primary uplink to the secondary subnet:
     ```cisco
     R1# configure terminal
     R1(config)# interface FastEthernet0/1
     R1(config-if)# shutdown
     R1(config-if)# end
     ```
2. **Observe Instant NOC Detection**:
   - Within 1–2 seconds, the dashboard rings a red alert banner.
   - **Incident Log**: An active incident appears:
     `Interface FastEthernet0/1 on R1 (192.168.10.1) went DOWN (Admin: ADMINISTRATIVELY DOWN).`
   - **Topology Canvas**: FastEthernet0/1 and its linked segment turn red.
   - **Link Monitor**: The link between R1 and SW2 transitions to `FAILED`.

---

### Act 4: Root Cause & Network Impact Analysis (3 Minutes)
1. Navigate to the **Impact Analysis** tab in the dashboard:
   - Show the committee the computed blast radius report:
     - Root failure identified: `R1 (FastEthernet0/1)`.
     - Severity: `CRITICAL`.
     - Affected Subnets: `192.168.20.0/24`.
     - **Confirmed vs Suspected**: The system clearly distinguishes confirmed offline nodes from isolated downstream hosts.

---

### Act 5: Configuration Drift & Cryptographic Checksum (3 Minutes)
1. **Modify a Router Parameter**:
   - In R1 PuTTY console:
     ```cisco
     R1(config)# interface FastEthernet0/0
     R1(config-if)# description WAN_BACKBONE_OVERRIDE
     R1(config-if)# end
     ```
2. Navigate to the **Config Drift** tab:
   - Click **"Check Configuration Drift"**.
   - Show that the SHA-256 hash changed.
   - The unified diff highlights the exact added line:
     `+ description WAN_BACKBONE_OVERRIDE`
   - Show the committee that passwords and enable secrets remain masked for security.

---

### Act 6: Approval-Based Automated Remediation (3 Minutes)
1. Navigate to the **Recovery Center**:
   - Notice that the system has automatically generated a structured recommendation for the FastEthernet0/1 outage:
     - Root Cause: `Interface Administratively Down`.
     - Proposed Cisco Commands:
       ```cisco
       configure terminal
       interface FastEthernet0/1
       no shutdown
       end
       ```
     - Status: `PENDING_APPROVAL`.
   - **Explain Safety Architecture**: The system does NOT blindly execute commands; it requires an authorized human operator to approve.
2. Click **"Approve & Execute Recovery"**:
   - The backend validates the command against the safety whitelist.
   - The command is sent directly to R1's CLI console.
   - The system performs post-recovery verification:
     - Confirms `Admin: UP`, `Oper: UP`.
     - Executes device self-ping (`5/5 packets received`).
   - The active incident automatically transitions to `RESOLVED` with a recorded timestamp.
   - The topology canvas turns green again.
   - Show the permanent audit entry in the **Recovery Audit Log** table.

---

## 3. Committee Q&A Preparation

- **Q: "Are you using fake data or static timers?"**
  - *Answer*: Absolutely not. Show the committee `backend/cli_manager.py` sending socket commands to port 5000 and reading stdout directly from Dynamips. Show the PuTTY console echoing the commands in real time.
- **Q: "What prevents dangerous commands like `erase startup-config` or `reload`?"**
  - *Answer*: Show `backend/recovery_manager.py` whitelist validation (`is_command_safe()`). Any command containing `reload`, `erase`, `format`, or `rmdir` is strictly rejected before reaching the CLI.
- **Q: "How does the system handle database crashes?"**
  - *Answer*: Show `backend/database.py` configured with SQLite Write-Ahead Logging (`PRAGMA journal_mode=WAL`), ensuring zero data loss and concurrent read/write access.
