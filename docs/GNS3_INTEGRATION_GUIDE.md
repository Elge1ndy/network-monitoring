# NetFault NOC — GNS3 Integration & Architecture Guide

---

## 1. Overview of GNS3 Integration

NetFault NOC interfaces directly with **GNS3 3.x / 3.1.0a6** and Dynamips emulation. Unlike systems that rely on mock APIs or static simulations, NetFault communicates with the running simulation environment at two distinct layers:

1. **Controller Layer (REST API)**:
   - Manages projects, reads node metadata, monitors links, and controls node states.
   - Fully supports both **GNS3 v2** and **GNS3 v3** controllers with auto-negotiation and JWT authentication.
2. **Device Interrogation Layer (Console / CLI)**:
   - Communicates with virtual Cisco IOS devices via interactive Telnet sockets.
   - Executes real Cisco CLI commands, retrieves operational telemetry, and performs non-destructive configuration changes.

---

## 2. Network Topology & Device Mapping

The reference enterprise topology (`NetFault_Enterprise_Network`) consists of 7 physical/virtual devices:

| Device Name | Device Type | Node ID (GNS3 UUID) | Console Port | Real Management IP | Subnet / Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R1** | Cisco 3725 Router | `10c67f49-285d-49b0-b646-445c14180727` | `5000` | `192.168.10.1` | Core Gateway (Fa0/0: `192.168.10.1/24`, Fa0/1: `192.168.20.1/24`) |
| **SW1** | Cisco 3725 EtherSwitch | `cde3a032-631c-4e42-8975-f32cb06e841e` | `5002` | `192.168.10.2` | Core L2/L3 Switch (Vlan1: `192.168.10.2/24`, NM-16ESW module) |
| **SW2** | Cisco 3725 EtherSwitch | `34140b18-88e2-4a12-8e9d-414aa8413146` | `5003` | `192.168.20.2` | Secondary Switch (Vlan1: `192.168.20.2/24`, NM-16ESW module) |
| **PC1** | VPCS Workstation | `39e4f51b-a3c7-40fa-92fd-4832b21567ed` | `5004` | `192.168.10.19` | Client Workstation (Subnet 10) |
| **PC2** | VPCS Workstation | `4a86214c-debe-4384-8e18-5407f05586c8` | `5006` | `192.168.10.20` | Client Workstation (Subnet 10) |
| **PC3** | VPCS Workstation | `6350dfa9-bd62-4dd2-8055-36da3879f23e` | `5008` | `192.168.10.18` | Client Workstation (Subnet 10) |
| **PC4** | VPCS Workstation | `760b4847-dc4a-4f17-980d-0567b968117b` | `5010` | `192.168.20.14` | Client Workstation (Subnet 20) |

> [!IMPORTANT]
> The database dynamically resolves these devices and their assigned GNS3 node UUIDs on startup. Device IDs are never hardcoded in production or verification code.

---

## 3. Real Cisco IOS Interrogation (No Mock Data)

### A. Cisco 3725 Hardware Configuration
- **Platform**: Cisco 3725 Multiservice Router.
- **Image**: `c3725-adventerprisek9-mz.124-15.T14.image` (Enterprise K9 with Full BGP/OSPF/EIGRP/VLAN support).
- **EtherSwitch Module**: NM-16ESW (16 FastEthernet 10/100 ports supporting standard Cisco Catalyst-style VLAN and STP commands).

### B. Supported CLI Interrogation Commands
NetFault NOC executes real commands on Cisco devices:
- `show ip interface brief` — Interface administrative and operational states.
- `show interfaces <name>` — Error counters (CRC, frame, collision), byte rates, and duplex settings.
- `show running-config` — Live configuration extraction for drift analysis and cryptographic hashing.
- `show ip route` — Real-time routing table inspection.
- `show ip ospf neighbor` — OSPF neighbor state and adjacency verification.
- `show vlan-switch brief` — VLAN membership and port mapping.
- `show spanning-tree brief` — STP root bridge, port roles (Root/Designated), and forwarding states.
- `show processes cpu` & `show memory statistics` — Genuine processor and memory usage.

### C. Capability Enforcement Guard (`device_capabilities.py`)
To prevent executing Cisco IOS commands on unmanaged switches or VPCS nodes, every command passes through `validate_device_capability()`:
- Workstations (`VPCS`) reject Cisco configuration or backup requests with a descriptive error.
- Cisco EtherSwitches and Routers are verified for CLI capability before command dispatch.

---

## 4. GNS3 API Endpoints Utilized

| Endpoint | HTTP Method | NetFault NOC Purpose |
| :--- | :--- | :--- |
| `/v3/version` or `/v2/version` | `GET` | Controller detection and version negotiation. |
| `/v3/access/users/login` | `POST` | JWT authentication token retrieval for v3 controllers. |
| `/v2/projects` | `GET` | Enumerate available simulation projects. |
| `/v2/projects/{id}/nodes` | `GET` | Discover compute nodes, console ports, and power status. |
| `/v2/projects/{id}/links` | `GET` | Discover active topology links and connected port adapters. |
| `/v2/projects/{id}/nodes/{node_id}/start` | `POST` | Start a stopped device. |
| `/v2/projects/{id}/nodes/{node_id}/stop` | `POST` | Stop a specific device without stopping the server. |
| `/v2/projects/{id}/nodes/stop` | `POST` | Gracefully stop only this project's nodes during shutdown. |
