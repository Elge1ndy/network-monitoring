# Changelog — Network Monitoring

All notable changes to this project are documented in this file.

---

## [2.0.0] — 2026-11-17 (Graduation Project Final Release)

### Added
- **Central Configuration Engine (`backend/config.py`)**:
  - Auto-discovers VMware `vmrun.exe`, `GNS3 VM.vmx`, `gns3.exe`, and `putty.exe` across all active Windows drive letters without assuming drive letters or folders.
  - Full `.env` file loading via `python-dotenv` with fallback parser.
  - Process ownership tracking and safe port management via `.managed_pids.json`.
- **API Key Security Middleware (`verify_api_key_middleware`)**:
  - Enforces `X-API-Key` authentication for all state-mutating requests (`POST`, `PUT`, `DELETE`, `PATCH`) when `NETFAULT_API_KEY` is configured.
- **Global Interface Telemetry Endpoint (`/api/interfaces/history`)**:
  - Supports polling interface history across all devices simultaneously or filtered by `device_id`.
- **Cross-Platform ICMP Ping Support**:
  - Auto-detects operating system (Windows, Linux, macOS) and applies correct CLI arguments (`-n` vs `-c`, `-w` vs `-W`).
  - Added strict echo reply regex (`reply from [^:\n]+:\s+bytes=\d+`) to eliminate Windows false positives on unreachable destinations.
- **Comprehensive Documentation Suite**:
  - [`docs/INSTALLATION_GUIDE.md`](docs/INSTALLATION_GUIDE.md): Step-by-step setup with exact PowerShell commands.
  - [`docs/CONFIGURATION_GUIDE.md`](docs/CONFIGURATION_GUIDE.md): Full reference for `.env` variables, credentials, and paths.
  - [`docs/GNS3_INTEGRATION_GUIDE.md`](docs/GNS3_INTEGRATION_GUIDE.md): Architecture of GNS3 REST API (v2/v3) and Cisco 3725 EtherSwitch integration.
  - [`docs/TROUBLESHOOTING_GUIDE.md`](docs/TROUBLESHOOTING_GUIDE.md): Diagnostic handbook for ports, locks, and sockets.
  - [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md): Instructions for running all 4 automated test suites.
  - [`docs/DEMONSTRATION_GUIDE.md`](docs/DEMONSTRATION_GUIDE.md): Live demonstration walkthrough for academic examination committees.
  - [`FIX_REPORT.md`](FIX_REPORT.md) and [`TEST_REPORT.md`](TEST_REPORT.md): Comprehensive audit and verification deliverables.

### Fixed
- **Cisco CLI Driver (`backend/cli_manager.py`)**:
  - Fixed `TypeError: 'bool' object is not iterable` caused by wrapping `startswith((...))` in `any()`. Live command execution on Cisco devices now succeeds reliably.
- **Device ID Hardcoding**:
  - Replaced all hardcoded device IDs (`13`, `14`) across test scripts (`verify_features.py`, `verify_advanced_features.py`, `verify_bug_fixes_and_stabilization.py`) and `app.js` with dynamic database lookup.
- **Root Cause Analysis Engine (`backend/rca_engine.py`)**:
  - Fixed `AttributeError: 'NoneType' object has no attribute 'endswith'` by guarding dictionary IP retrieval (`d.get("ip_address") or ""`).
- **Layer 2 & STP Monitoring (`backend/l2_monitor.py`, `scripts/verify_features.py`)**:
  - Resolved `NoneType is not subscriptable` by dynamically resolving switch SW1.
  - Added fallback interface matching in `detect_duplex_mismatches()` for links with generic GNS3 labels.
- **Recovery Manager Reachability Verification (`backend/recovery_manager.py`)**:
  - Enhanced post-recovery verification to perform device self-ping probes via Cisco CLI when the host machine lacks a native route into the virtual GNS3 subnet.
- **Frontend Interface History 404 (`frontend/app.js`)**:
  - Pointed telemetry table to `/api/interfaces/history` instead of non-existent device 13 endpoint.

### Changed
- **GNS3 Launcher (`launcher.py`)**:
  - Replaced global `taskkill /F /IM dynamips.exe /IM gns3.exe` with targeted termination of application-owned PIDs tracked in `.managed_pids.json`.
  - Added graceful REST API node shutdown (`POST /v2/projects/{project_id}/nodes/stop`).
  - Added non-interactive health check CLI flag (`python launcher.py --health`).
  - Restricted dynamips lock file cleanup strictly to `NetFault_Enterprise_Network`, preventing topology disruption in unrelated projects.
- **Startup IP Synchronization (`backend/gns3_sync.py`)**:
  - Extracted genuine startup IPs from Cisco IOS `startup-config.cfg` and VPCS `startup.vpc` files instead of generating synthetic addresses.

### Security
- **Credential & Secret Sanitization (`backend/config_drift.py`)**:
  - Expanded regex masking to cover 13 secret types (Cisco enable secrets type 5, 8, 9, 7, 0, console passwords, SNMP communities, VPN PSKs, TACACS/RADIUS keys).
  - Masked passwords and secrets in `GET /api/settings` responses (`"******"`).
  - Enforced path traversal validation (`validate_safe_backup_path()`) on all configuration backup operations.
