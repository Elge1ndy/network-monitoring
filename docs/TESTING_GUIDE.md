# NetFault NOC — Testing & QA Guide

This guide details all automated test suites, their execution commands, and expected results.

---

## 1. Test Suite Architecture

NetFault NOC provides four levels of verification:

1. **Unit & Integration Suite (`pytest tests/test_system.py`)**:
   - 56 comprehensive automated test cases.
   - Tests command security whitelisting, database CRUD, CORS security, API key authentication, configuration drift normalization, secret masking, ICMP ping handling on Windows and Unix, and live GNS3 REST API discovery.
2. **Master Bug Fixes & Stabilization Suite (`scripts/verify_bug_fixes_and_stabilization.py`)**:
   - Tests Scenarios A through F covering device identity mapping, honest multi-dimensional state separation, path traversal prevention, command whitelisting, subnet blast radius mapping, and zero data loss SQLite WAL preservation.
3. **14-Point Advanced Features Verification (`scripts/verify_advanced_features.py`)**:
   - Executes real, non-destructive network operations against live Cisco IOS routers: dynamic node discovery, live interface shutdown/recovery, baseline snapshot diffs, automated remediation approval, upstream link disconnect, and impact graph generation.
4. **15-Point Core Features Verification (`scripts/verify_features.py`)**:
   - Tests all 15 NOC capabilities: interface monitoring, multi-source link failure detection, RCA, OSPF routing table parsing, UDP 514 syslog reception, UDP 162 SNMP trap reception, CPU/memory telemetry, error counters, bandwidth utilization, VLAN and STP parsing, duplex mismatch detection, and real-time dashboard API updates.

---

## 2. Running the Test Suites (Exact Windows Commands)

### Suite 1: Full Pytest Suite (56 Tests)
```powershell
pytest tests/test_system.py -v
```
*Expected Result:* `56 passed in ~24s` (100% PASS).

### Suite 2: Bug Fixes & Stabilization Suite (6 Scenarios)
```powershell
python scripts/verify_bug_fixes_and_stabilization.py
```
*Expected Result:*
```
[VERIFIED] Scenario A: Device Identity & Mapping
[VERIFIED] Scenario B: Real Ping & Honest Status
[VERIFIED] Scenario C: Config Backup & Security
[VERIFIED] Scenario D: Recovery Verification & Audit
[VERIFIED] Scenario E: Network Impact & Subnets
[VERIFIED] Scenario F: Database & Schema Integrity
ALL SCENARIOS VERIFIED SUCCESSFULLY. ZERO DEFECTS FOUND.
```

### Suite 3: 14-Point Advanced Features Live Suite
```powershell
python scripts/verify_advanced_features.py
```
*Expected Result:* `VERIFICATION COMPLETE: 14 PASSED, 0 SKIPPED, 0 FAILED out of 14 tests.`

### Suite 4: 15-Point Core Features Live Suite
```powershell
python scripts/verify_features.py
```
*Expected Result:* `VERIFICATION COMPLETE: 15 / 15 TESTS PASSED (100.0%)`

---

## 3. Safe Reversibility of Tests

All live verification tests implement strict reversibility safeguards:
- **Baseline Preservation**: Captures running configurations prior to modification.
- **`finally:` Block Restoration**: Restores original interface descriptions and administrative states even if an intermediate assertion fails.
- **Node Cleanup**: Any temporary nodes created during discovery tests are deleted via the GNS3 REST API at the conclusion of the test.
- **Audit Logging**: Every test operation records an entry in the SQLite audit log.
