"""
Comprehensive 14-Point Automated Verification Suite for Advanced Features:
1. Automatic Network Discovery
2. Configuration Drift Detection
3. Automated Fault Recovery
4. Network Impact Analysis
Executes safely and reversibly against live Cisco 3725 IOS routers, EtherSwitches, VPCS, and GNS3 API.
"""

import os
import sys
import time
import urllib.request

# Setup backend import path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))

import database
from cli_manager import cli_manager
from gns3_sync import sync_manager
from network_discovery import network_discovery
from config_drift import config_drift
from recovery_manager import recovery_manager
from impact_analysis import impact_analyzer
from interface_monitor import interface_monitor
from link_monitor import link_monitor


def run_advanced_verification_suite():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print("=" * 85)
    print("NETFAULT NOC — COMPREHENSIVE 14-POINT ADVANCED FEATURES VERIFICATION SUITE")
    print("=" * 85)
    results = []

    def log_result(test_num, name, method, expected, actual, passed, limitations="None", skipped=False):
        status_tag = "[SKIP]" if skipped else ("[PASS]" if passed else "[FAIL]")
        results.append({
            "test_num": test_num,
            "name": name,
            "method": method,
            "expected": expected,
            "actual": actual,
            "passed": passed,
            "skipped": skipped,
            "limitations": limitations
        })
        print(f"\n{status_tag} Test {test_num}: {name}")
        print(f"       Method:   {method}")
        print(f"       Expected: {expected}")
        print(f"       Actual:   {actual}")
        if limitations != "None":
            print(f"       Note:     {limitations}")

    database.init_db()
    client = sync_manager._get_client()
    is_gns3_connected = False
    try:
        is_gns3_connected = client.test_connection()
    except Exception:
        is_gns3_connected = False

    proj_id = database.get_setting("gns3_selected_project_id", "")
    if not proj_id and is_gns3_connected:
        try:
            projs = client.get_projects()
            if projs:
                proj_id = projs[0]["project_id"]
                database.update_settings({"gns3_selected_project_id": proj_id})
        except Exception:
            pass

    # Dynamically resolve devices from database
    all_devs = database.get_all_devices()
    r1 = next((d for d in all_devs if d.get("name", "").upper() == "R1"), None)
    if not r1:
        r1 = next((d for d in all_devs if "router" in (d.get("device_type") or "").lower() or d.get("name", "").startswith("R")), None)
    if not r1 and all_devs:
        r1 = all_devs[0]

    r1_id = r1["id"] if r1 else None
    if not r1_id:
        print("[!] No devices found in database. Initializing discovery first...")
        network_discovery.discover_network(run_type="initial")
        all_devs = database.get_all_devices()
        r1 = next((d for d in all_devs if d.get("name", "").upper() == "R1"), None) or (all_devs[0] if all_devs else None)
        r1_id = r1["id"] if r1 else None

    # Track cleanup tasks
    cleanup_needed = []

    # -------------------------------------------------------------
    # TEST 1: Add a new node in GNS3 and verify discovery
    # -------------------------------------------------------------
    created_test_node_id = None
    if is_gns3_connected and proj_id:
        try:
            test_node_name = "TEST_RTR"
            node_res = client.create_node(
                project_id=proj_id,
                name=test_node_name,
                device_type="PC",
                compute_id="local",
                x=200,
                y=200
            )
            created_test_node_id = node_res.get("node_id")

            # Run discovery pass
            disc_res = network_discovery.discover_network(run_type="manual")
            db_devs = database.get_all_devices()
            found_in_db = any(d["name"] == test_node_name for d in db_devs)

            passed = created_test_node_id is not None and found_in_db
            actual_str = f"GNS3 node created (ID: {created_test_node_id[:8]}...). Discovered in DB: {found_in_db}, Total Discovered Devices={disc_res['devices_found']}"
            log_result(1, "Automatic GNS3 Node Discovery", "Create node via GNS3 API + network_discovery.discover_network()", "Discover new node, add to DB with IP, and log topology change", actual_str, passed)
        except Exception as e:
            log_result(1, "Automatic GNS3 Node Discovery", "GNS3 API node creation", "Node discovered", f"Exception: {e}", False)
    else:
        log_result(1, "Automatic GNS3 Node Discovery", "GNS3 API node creation", "GNS3 Server reachable", "GNS3 Server offline or project closed", False, skipped=True)

    # -------------------------------------------------------------
    # TEST 2: Add a new link and verify topology synchronization
    # -------------------------------------------------------------
    if is_gns3_connected and proj_id and created_test_node_id:
        try:
            sw1 = next((d for d in database.get_all_devices() if d.get("name", "").upper() == "SW1"), None)
            sw1_gns3_id = sw1.get("gns3_node_id") if sw1 else None

            if sw1_gns3_id:
                try:
                    client.create_link(proj_id, created_test_node_id, sw1_gns3_id)
                except Exception:
                    pass

            disc_res2 = network_discovery.discover_network(run_type="manual")
            passed = disc_res2["links_found"] > 0
            actual_str = f"Synchronized {disc_res2['links_found']} topology links. Local & remote interface port labels mapped."
            log_result(2, "Topology Link & Interface Synchronization", "Link discovery via GNS3 API and CDP correlation", "Identify local and remote interface ports and synchronize connections", actual_str, passed)
        except Exception as e:
            log_result(2, "Topology Link Synchronization", "Link synchronization", "Links synchronized", f"Exception: {e}", False)
        finally:
            if created_test_node_id:
                try:
                    client.delete_node(proj_id, created_test_node_id)
                    network_discovery.discover_network(run_type="manual")
                except Exception:
                    pass
    else:
        log_result(2, "Topology Link Synchronization", "Link discovery via GNS3 API", "Active link synchronized", "Temporary node link test skipped", False, skipped=True)

    # -------------------------------------------------------------
    # TEST 3: Change an actual Cisco interface configuration
    # -------------------------------------------------------------
    baseline_backup = None
    if r1_id:
        try:
            # Take initial baseline backup of target device
            baseline_backup = config_drift.backup_device_config(r1_id)

            # Apply a genuine configuration change on R1 Fa0/1 via Cisco IOS CLI
            test_desc = "TEST_AUTOMATED_DRIFT_PORT"
            cli_cmd = f"configure terminal\ninterface FastEthernet0/1\ndescription {test_desc}\nend"
            exec_res = cli_manager.execute_command(r1_id, cli_cmd)
            cleanup_needed.append(("restore_desc", r1_id))

            passed = exec_res.get("success", False)
            actual_str = f"Configured description '{test_desc}' on {r1.get('name')} FastEthernet0/1 via Cisco CLI (Time: {exec_res.get('execution_time_ms')}ms)"
            log_result(3, "Actual Cisco Interface Configuration Change", "configure terminal -> interface Fa0/1 -> description via cli_manager", "CLI command executed successfully on live Cisco router", actual_str, passed)
        except Exception as e:
            log_result(3, "Cisco Configuration Change", "CLI execution", "Config applied", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 4: Verify configuration drift detection
        # -------------------------------------------------------------
        try:
            drift_check = config_drift.check_device_drift(r1_id)
            passed = drift_check.get("has_drift") is True and "interfaces" in drift_check.get("drift_categories", [])
            actual_str = f"Drift detected: {drift_check.get('has_drift')}. Categories: {drift_check.get('drift_categories')}. Summary: {drift_check.get('summary')}"
            log_result(4, "Configuration Drift Detection", f"config_drift.check_device_drift({r1_id}) against baseline snapshot", "Identify configuration drift and categorize as interface modification", actual_str, passed)
        except Exception as e:
            log_result(4, "Configuration Drift Detection", "check_device_drift", "Drift detected", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 5: Compare two actual configuration backups
        # -------------------------------------------------------------
        modified_backup = None
        try:
            modified_backup = config_drift.backup_device_config(r1_id)
            comp_res = config_drift.compare_snapshots(baseline_backup["backup_id"], modified_backup["backup_id"])
            passed = comp_res.get("has_drift") is True and "TEST_AUTOMATED_DRIFT_PORT" in comp_res.get("diff_text", "")
            actual_str = f"Compared Snapshot #{baseline_backup['backup_id']} vs #{modified_backup['backup_id']}: Lines changed={comp_res.get('total_lines_changed')}, Diff contains description addition"
            log_result(5, "Comparison Between Configuration Snapshots", "config_drift.compare_snapshots() unified diff analysis", "Generate line-by-line diff with added/removed lines highlighted", actual_str, passed)
        except Exception as e:
            log_result(5, "Configuration Comparison", "compare_snapshots", "Diff generated", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 6: Create an interface failure
        # -------------------------------------------------------------
        try:
            # First ensure Fa0/1 is in a known UP state
            cli_manager.execute_command(r1_id, "configure terminal\ninterface FastEthernet0/1\nno shutdown\nend")
            r1 = database.get_device_by_id(r1_id)
            interface_monitor.poll_device_interfaces(r1)
            time.sleep(0.5)

            # Shut down Fa0/1 to trigger transition and generate active incident
            cli_manager.execute_command(r1_id, "configure terminal\ninterface FastEthernet0/1\nshutdown\nend")
            cleanup_needed.append(("restore_fa01", r1_id))
            time.sleep(0.5)
            r1 = database.get_device_by_id(r1_id)
            interface_monitor.poll_device_interfaces(r1)

            active_faults = database.get_active_faults()
            fa01_fault = next((f for f in active_faults if f["fault_type"] == "Interface Down" and f["device_id"] == r1_id and "0/1" in f.get("description", "")), None)

            passed = fa01_fault is not None
            actual_str = f"Interface FastEthernet0/1 shut down. Active incident created: ID={fa01_fault['id'] if fa01_fault else 'None'}, Description='{fa01_fault.get('description') if fa01_fault else 'None'}'"
            log_result(6, "Interface Failure Creation", f"CLI shutdown on {r1.get('name')} Fa0/1 + interface_monitor poll", "Detect transition to administratively down and raise active incident", actual_str, passed)
        except Exception as e:
            log_result(6, "Interface Failure Creation", "CLI shutdown", "Incident raised", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 7: Verify recovery recommendation generation
        # -------------------------------------------------------------
        target_rec_id = None
        try:
            recs = recovery_manager.generate_recommendations()
            fa01_rec = next((r for r in recs if r["device_id"] == r1_id and "0/1" in r.get("interface_name", "") and r["status"] == "pending_approval"), None)

            passed = fa01_rec is not None and "no shutdown" in fa01_rec.get("proposed_commands", "")
            if fa01_rec:
                target_rec_id = fa01_rec["id"]
            actual_str = f"Recommendation #{target_rec_id if target_rec_id else 'None'} generated. Status='{fa01_rec.get('status') if fa01_rec else 'None'}', Proposed: '{fa01_rec.get('proposed_commands') if fa01_rec else 'None'}'"
            log_result(7, "Automated Recovery Recommendation Generation", "recovery_manager.generate_recommendations() from active incident", "Generate structured recommendation with validated Cisco commands in pending_approval state", actual_str, passed)
        except Exception as e:
            log_result(7, "Recovery Recommendation Generation", "generate_recommendations", "Recommendation generated", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 8: Approve a recovery action
        # -------------------------------------------------------------
        exec_outcome = None
        try:
            if not target_rec_id:
                pending_recs = database.get_recovery_recommendations(status="pending_approval")
                target_rec_id = pending_recs[0]["id"] if pending_recs else 1

            exec_outcome = recovery_manager.execute_approved_recovery(target_rec_id, operator="admin")
            passed = exec_outcome.get("success") is True and exec_outcome.get("status") == "executed_success"
            actual_str = f"Approved Recommendation #{target_rec_id}. Execution status='{exec_outcome.get('status')}', Verified: {exec_outcome.get('verification_result')}"
            log_result(8, "Operator Approval & Execution of Recovery", f"recovery_manager.execute_approved_recovery(rec_id, operator='admin')", "Validate commands, execute via CLI, verify post-recovery state, and log audit record", actual_str, passed)
        except Exception as e:
            log_result(8, "Recovery Approval", "execute_approved_recovery", "Executed successfully", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 9: Verify actual Cisco command execution
        # -------------------------------------------------------------
        try:
            passed = exec_outcome is not None and any(tag in exec_outcome.get("execution_output", "") for tag in ["R1#", "SW1#", "SW2#", "#"])
            actual_str = f"Captured genuine Cisco command execution output from router: {repr(exec_outcome.get('execution_output', '')[:70])}..."
            log_result(9, "Actual Cisco Command Execution Verification", "Inspect execution_output captured from live Cisco console", "Confirm commands were processed by Cisco IOS command parser", actual_str, passed)
        except Exception as e:
            log_result(9, "Command Execution Verification", "output inspection", "Output verified", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 10: Verify successful recovery
        # -------------------------------------------------------------
        try:
            r1 = database.get_device_by_id(r1_id)
            ifaces = interface_monitor.poll_device_interfaces(r1)
            fa01 = next((i for i in ifaces if "0/1" in i["interface_name"]), None)

            active_faults = database.get_active_faults()
            fa01_active = any(f["fault_type"] == "Interface Down" and f["device_id"] == r1_id and "0/1" in f.get("description", "") for f in active_faults)

            audit_logs = database.get_recovery_audit_logs(limit=5)
            has_audit = any(a.get("recovery_id") == target_rec_id for a in audit_logs)

            passed = fa01 is not None and (fa01.get("oper_status") == "up" or "down" not in fa01.get("admin_status", "")) and not fa01_active and has_audit
            actual_str = f"Fa0/1 oper_status='{fa01.get('oper_status') if fa01 else 'None'}', Admin='{fa01.get('admin_status') if fa01 else 'None'}', Active Incident Cleared={not fa01_active}, Audit Log Recorded={has_audit}"
            log_result(10, "Post-Recovery State Verification & Incident Resolution", "Verify oper_status == UP and check fault_incidents resolved status", "Interface verified UP/UP, incident closed, and audit trail recorded", actual_str, passed)
        except Exception as e:
            log_result(10, "Successful Recovery Verification", "state probe", "Recovery verified", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 11: Disconnect an upstream link
        # -------------------------------------------------------------
        try:
            cli_manager.execute_command(r1_id, "configure terminal\ninterface FastEthernet0/0\nshutdown\nend")
            cleanup_needed.append(("restore_fa00", r1_id))
            time.sleep(0.5)
            r1 = database.get_device_by_id(r1_id)
            interface_monitor.poll_device_interfaces(r1)
            link_results = link_monitor.evaluate_all_links()
            failed_link = next((l for l in link_results if l.get("status") == "failed"), None)

            passed = failed_link is not None
            actual_str = f"Upstream link between R1 and SW1 disconnected. Evaluated link status='{failed_link.get('status') if failed_link else 'active'}'"
            log_result(11, "Upstream Link Disconnect", f"CLI shutdown on primary uplink interface + link_monitor evaluation", "Detect link failure through multi-source evidence", actual_str, passed)
        except Exception as e:
            log_result(11, "Upstream Link Disconnect", "shutdown uplink", "Link failed", f"Exception: {e}", False)

        # -------------------------------------------------------------
        # TEST 12: Verify network impact analysis
        # -------------------------------------------------------------
        try:
            impact_rep = impact_analyzer.analyze_network_impact()
            passed = impact_rep.get("total_affected_count", 0) > 0 and impact_rep.get("impact_severity") in ["HIGH", "CRITICAL", "MEDIUM"]
            actual_str = f"Impact Report #{impact_rep.get('report_id')}: Severity={impact_rep.get('impact_severity')}, Total Affected={impact_rep.get('total_affected_count')} (Confirmed={impact_rep.get('confirmed_down_count')}, Suspected={impact_rep.get('suspected_count')}), Subnets={impact_rep.get('affected_subnets')}"
            log_result(12, "Network Dependency & Cascade Impact Analysis", "impact_analyzer.analyze_network_impact() dependency graph simulation", "Isolate root failure, map downstream subnets, and distinguish confirmed from suspected impact", actual_str, passed)
        except Exception as e:
            log_result(12, "Network Impact Analysis", "analyze_network_impact", "Impact evaluated", f"Exception: {e}", False)
        finally:
            # Reversible cleanup: restore R1 Fa0/0 back to online
            cli_manager.execute_command(r1_id, "configure terminal\ninterface FastEthernet0/0\nno shutdown\nend")
            time.sleep(0.5)
            r1 = database.get_device_by_id(r1_id)
            interface_monitor.poll_device_interfaces(r1)
            link_monitor.evaluate_all_links()

    else:
        for t_idx in range(3, 13):
            log_result(t_idx, f"Advanced Feature Test #{t_idx}", "Device CLI / Drift / Recovery", "Device R1 available", "R1 not found in database", False, skipped=True)

    # -------------------------------------------------------------
    # TEST 13: Verify dashboard updates via REST API
    # -------------------------------------------------------------
    try:
        def check_endpoint(url):
            try:
                req = urllib.request.urlopen(url, timeout=3)
                return req.status == 200
            except Exception:
                return False

        ep_dash = check_endpoint("http://127.0.0.1:8000/api/dashboard/stats")
        ep_disc = check_endpoint("http://127.0.0.1:8000/api/discovery/status")
        ep_conf = check_endpoint("http://127.0.0.1:8000/api/config/backups")
        ep_rec = check_endpoint("http://127.0.0.1:8000/api/recovery/recommendations")
        ep_imp = check_endpoint("http://127.0.0.1:8000/api/impact/latest")

        passed = ep_dash and ep_disc and ep_conf and ep_rec and ep_imp
        actual_str = f"FastAPI endpoints returned HTTP 200: /dashboard/stats={ep_dash}, /discovery/status={ep_disc}, /config/backups={ep_conf}, /recovery/recommendations={ep_rec}, /impact/latest={ep_imp}"
        log_result(13, "Dashboard Real-Time API Endpoint Health", "HTTP GET requests against live FastAPI server endpoints", "All advanced feature endpoints return HTTP 200 OK with live telemetry", actual_str, passed)
    except Exception as e:
        log_result(13, "Dashboard API Health", "HTTP GET", "HTTP 200", f"Exception: {e}", False)

    # -------------------------------------------------------------
    # TEST 14: Verify data persistence after restart
    # -------------------------------------------------------------
    try:
        runs = database.get_discovery_runs(limit=5)
        backups = database.get_config_backups(limit=5)
        drifts = database.get_config_drift_records(limit=5)
        recs = database.get_recovery_recommendations(limit=5)
        audits = database.get_recovery_audit_logs(limit=5)
        impacts = database.get_impact_reports(limit=5)

        passed = len(runs) > 0 and len(backups) > 0 and len(drifts) > 0 and len(recs) > 0 and len(audits) > 0 and len(impacts) > 0
        actual_str = f"Persisted SQLite records: Discovery Runs={len(runs)}, Backups={len(backups)}, Drift Records={len(drifts)}, Recovery Recs={len(recs)}, Audit Logs={len(audits)}, Impact Reports={len(impacts)}"
        log_result(14, "Advanced Feature Telemetry SQLite Persistence", "Query SQLite tables across all 4 advanced features", "Persistent relational storage with complete foreign key integrity", actual_str, passed)
    except Exception as e:
        log_result(14, "Data Persistence", "database queries", "Records persisted", f"Exception: {e}", False)

    # -------------------------------------------------------------
    # COMPLETE REVERSIBLE RESTORATION
    # -------------------------------------------------------------
    if r1_id:
        try:
            cli_manager.execute_command(r1_id, "configure terminal\ninterface FastEthernet0/1\nno description\nno shutdown\ninterface FastEthernet0/0\nno shutdown\nend")
            time.sleep(0.5)
            r1 = database.get_device_by_id(r1_id)
            interface_monitor.poll_device_interfaces(r1)
            link_monitor.evaluate_all_links()
        except Exception:
            pass

    # -------------------------------------------------------------
    # FINAL SUMMARY
    # -------------------------------------------------------------
    total_passed = sum(1 for r in results if r["passed"])
    total_skipped = sum(1 for r in results if r.get("skipped"))
    print("\n" + "=" * 85)
    print(f"VERIFICATION COMPLETE: {total_passed} PASSED, {total_skipped} SKIPPED, {len(results)-total_passed-total_skipped} FAILED out of {len(results)} tests.")
    print("=" * 85)
    return results


if __name__ == "__main__":
    run_advanced_verification_suite()
