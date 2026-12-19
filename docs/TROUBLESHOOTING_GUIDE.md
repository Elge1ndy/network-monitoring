# NetFault NOC — Troubleshooting Guide

---

## 1. Common Issues & Quick Solutions

### Issue 1: `Port 8000 or 3080 already in use`
- **Cause**: A previous backend instance or GNS3 server is still running in the background.
- **Solution**:
  Execute safe port cleanup via the launcher:
  ```powershell
  python launcher.py stop
  ```
  Or check what process is using the port without terminating unrelated applications:
  ```powershell
  python launcher.py --health
  ```

---

### Issue 2: `[WinError 64] The specified network name is no longer available`
- **Cause**: Occurs when Dynamips console socket closed unexpectedly because the node was stopped or restarted.
- **Solution**:
  The system automatically catches `WinError 64` and `ConnectionResetError` in `cli_manager.py`, retries with exponential backoff, and sets console status to `disconnected` without crashing the application.
  Verify the node is started in GNS3 GUI or start it via:
  ```powershell
  python scripts/inspect_gns3_nodes.py
  ```

---

### Issue 3: `ICMP Ping reporting Destination Host Unreachable as Online`
- **Cause**: On Windows, pinging an unreachable IP sometimes returns a response from a gateway router (e.g., `Reply from 192.168.1.1: Destination host unreachable`). Naive ping parsers looking for "Reply from" incorrectly classify this as a successful echo reply.
- **Solution**:
  NetFault NOC uses strict regex validation (`reply from [^:\n]+:\s+bytes=\d+`) ensuring only real echo replies containing `bytes=` and `time=` are counted. Any output containing "Destination host unreachable", "Request timed out", or packet loss = 100% is strictly marked as `is_online = False`.

---

### Issue 4: `GNS3 GUI not launching automatically`
- **Cause**: GNS3 was installed in a non-standard directory and auto-discovery did not find it.
- **Solution**:
  Add the exact path of your `gns3.exe` to the `.env` file:
  ```ini
  GNS3_GUI_PATH=C:\CustomPath\GNS3\gns3.exe
  ```
  Verify via:
  ```powershell
  python launcher.py --health
  ```

---

### Issue 5: `VPCS Workstation displays 'Command Not Supported'`
- **Cause**: An operator attempted to execute a Cisco IOS configuration command (like `configure terminal` or `show running-config`) on a VPCS workstation.
- **Solution**:
  This is intended behavior protected by `device_capabilities.py`. VPCS is a lightweight testing workstation that supports basic IP and ping commands, not Cisco IOS configuration. To configure routing or switches, select **R1**, **SW1**, or **SW2**.

---

### Issue 6: `Dynamips lock file errors (*_lock)`
- **Cause**: Improper shutdown of GNS3 leaving stale lock files in the project directory.
- **Solution**:
  Run:
  ```powershell
  python launcher.py stop
  ```
  The launcher's `kill_processes()` routine automatically cleans stale lock files specifically in `NetFault_Enterprise_Network`, enabling fresh startup without corrupting project topologies.
