"""
Configuration Backup and Drift Detection Engine (Feature 2)
Backs up genuine running configurations from Cisco devices, computes cryptographic checksums,
detects configuration drift across interfaces, IP addresses, shutdown states, VLANs, and routing,
provides readable unified diffs, and supports safe user-confirmed rollbacks.
"""

import os
import re
import difflib
import hashlib
import logging
from datetime import datetime
from typing import Dict, Any

import database
from cli_manager import cli_manager
from device_capabilities import validate_device_capability

logger = logging.getLogger("config_drift")

BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)


def validate_safe_backup_path(file_path: str) -> str:
    """
    Validates that a backup file path resolves strictly within the authorized BACKUP_DIR.
    Prevents directory traversal attacks (e.g. ../../etc/passwd).
    """
    real_backup_dir = os.path.realpath(BACKUP_DIR)
    real_path = os.path.realpath(file_path)
    if not (real_path == real_backup_dir or real_path.startswith(real_backup_dir + os.sep)):
        raise ValueError(f"Security error: '{file_path}' attempts path traversal outside authorized backup directory.")
    return real_path


def clean_cisco_config(raw_config: str) -> str:
    """
    Cleans banner/echoed prompt and variable timestamps from Cisco configuration
    so cryptographic checksums and diff comparisons only reflect genuine configuration changes.
    """
    cleaned_lines = []
    skip = True
    for line in raw_config.splitlines():
        line_clean = line.strip()
        # Wait until configuration body begins
        if line_clean.startswith("version ") or line_clean.startswith("hostname ") or line_clean.startswith("Current configuration"):
            skip = False
        if skip:
            continue
        # Skip transient prompt lines or pagination artifacts
        if re.match(r"^[\w\.\-]+(?:\([^\)]+\))?[>#]", line_clean):
            continue
        if line_clean.startswith("Building configuration") or line_clean.startswith("Current configuration"):
            continue
        cleaned_lines.append(line.rstrip())

    result = "\n".join(cleaned_lines).strip()
    return result if result else raw_config.strip()


def sanitize_sensitive_config(config_text: str) -> str:
    """
    Preserves security by masking cleartext credentials and secret keys before storing/logging:
    - enable secret / enable password (including type 5, 8, 9, 7, 0)
    - username <user> [privilege <lvl>] [secret|password] [<type>] <secret>
    - line password [0|7] <val>
    - secret [0|5|7|8|9] <val>
    - snmp-server community <val> [RO|RW]
    - ip ospf message-digest-key <id> md5 <val>
    - ip ospf authentication-key <val>
    - standby [id] authentication [md5 key-string] <val>
    - crypto isakmp key <val> address ...
    - crypto ikev2 keyring ...
    - tacacs-server key [0|7] <val>
    - radius-server key [0|7] <val>
    - key-string [0|7] <val>
    - neighbor <ip> password <val>
    - ntp authentication-key <id> md5 <val>
    """
    if not config_text:
        return ""

    patterns = [
        # enable secret / enable password
        (r"(enable\s+secret(?:\s+\d+)?\s+)(\S+)", r"\g<1>********"),
        (r"(enable\s+password(?:\s+\d+)?\s+)(\S+)", r"\g<1>********"),
        # username <name> [privilege <num>] secret/password [<type>] <secret>
        (r"(username\s+\S+(?:\s+privilege\s+\d+)?\s+(?:secret|password)(?:\s+\d+)?\s+)(\S+)", r"\g<1>********"),
        # line / interface passwords
        (r"(\bpassword(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        (r"(\bsecret(?:\s+[0-9])?\s+)(\S+)", r"\g<1>********"),
        # SNMP community strings
        (r"(snmp-server\s+community\s+)(\S+)", r"\g<1>********"),
        # OSPF authentication keys
        (r"(ip\s+ospf\s+message-digest-key\s+\d+\s+md5(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        (r"(ip\s+ospf\s+authentication-key(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        # HSRP / VRRP authentication
        (r"(standby(?:\s+\d+)?\s+authentication(?:\s+md5\s+key-string(?:\s+[07])?)?\s+)(\S+)", r"\g<1>********"),
        # IPSec / ISAKMP pre-shared keys
        (r"(crypto\s+isakmp\s+key(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        (r"(crypto\s+ikev2\s+keyring\s+\S+\s+pre-shared-key\s+local(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        # TACACS / RADIUS keys
        (r"(tacacs-server\s+key(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        (r"(radius-server\s+key(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        # Key-chain key-string
        (r"(key-string(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        # BGP neighbor password
        (r"(neighbor\s+\S+\s+password(?:\s+[07])?\s+)(\S+)", r"\g<1>********"),
        # NTP authentication key
        (r"(ntp\s+authentication-key\s+\d+\s+md5\s+)(\S+)", r"\g<1>********"),
    ]

    masked = config_text
    for pattern, replacement in patterns:
        masked = re.sub(pattern, replacement, masked, flags=re.IGNORECASE)

    return masked


def analyze_config_differences(config_a: str, config_b: str, label_a: str = "Baseline", label_b: str = "Current") -> Dict[str, Any]:
    """
    Analyzes unified diff between two configurations and categorizes drift into:
    - interfaces (modified interface options)
    - ip_addresses (IP address changes)
    - shutdown_state (shutdown vs no shutdown transitions)
    - vlans (VLAN and switchport reassignments)
    - routing (OSPF, EIGRP, and static route changes)
    """
    lines_a = config_a.splitlines(keepends=True)
    lines_b = config_b.splitlines(keepends=True)

    diff_lines = list(difflib.unified_diff(
        lines_a, lines_b,
        fromfile=label_a,
        tofile=label_b,
        lineterm=""
    ))
    diff_text = "\n".join(diff_lines)
    has_drift = len(diff_lines) > 0

    categories = set()
    changes_summary = []

    current_section = "global"
    for line in diff_lines:
        raw_l = line[1:].strip() if len(line) > 1 else ""
        if raw_l.startswith("interface "):
            current_section = raw_l

        # Only inspect added (+) or removed (-) lines, ignoring header (+++, ---)
        if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---")):
            text = line[1:].strip()

            # 1. Shutdown / No Shutdown changes
            if "shutdown" in text:
                categories.add("shutdown_state")
                action = "Administrative shutdown added" if line.startswith("+") else "Interface un-shutdown (no shutdown)"
                changes_summary.append(f"{action} in {current_section}")

            # 2. Hostname changes
            elif text.startswith("hostname "):
                categories.add("hostname")
                changes_summary.append(f"Hostname changed to '{text[9:].strip()}'")

            # 3. IP Address changes
            elif text.startswith("ip address "):
                categories.add("ip_addresses")
                action = "IP configured" if line.startswith("+") else "IP removed"
                changes_summary.append(f"{action} '{text}' in {current_section}")

            # 4. VLAN / Switchport changes
            elif "vlan" in text or text.startswith("switchport "):
                categories.add("vlans")
                changes_summary.append(f"VLAN change '{text}' in {current_section}")

            # 5. Routing changes (OSPF, EIGRP, static routes, BGP, RIP)
            elif (text.startswith("router ospf") or text.startswith("router eigrp") or 
                  text.startswith("router bgp") or text.startswith("router rip") or
                  text.startswith("network ") or text.startswith("ip route")):
                categories.add("routing")
                changes_summary.append(f"Routing change '{text}'")

            # 6. Access Control Lists (ACLs)
            elif text.startswith("access-list") or text.startswith("ip access-list"):
                categories.add("acls")
                changes_summary.append(f"Access list change '{text}'")

            # 7. SSH and VTY security configuration
            elif text.startswith("ip ssh") or text.startswith("crypto key") or "transport input" in text or text.startswith("line vty"):
                categories.add("ssh")
                changes_summary.append(f"SSH/VTY management configuration '{text}'")

            # 8. General Interface configuration changes
            elif current_section.startswith("interface "):
                categories.add("interfaces")
                changes_summary.append(f"Interface setting '{text}' in {current_section}")

    summary_str = "; ".join(changes_summary[:5]) if changes_summary else ("No configuration drift detected." if not has_drift else "General configuration changes detected.")
    if len(changes_summary) > 5:
        summary_str += f" (+{len(changes_summary)-5} more changes)"

    return {
        "has_drift": has_drift,
        "diff_text": diff_text,
        "categories": sorted(list(categories)),
        "summary": summary_str,
        "total_lines_changed": len([l for l in diff_lines if (l.startswith("+") or l.startswith("-")) and not (l.startswith("+++") or l.startswith("---"))])
    }


class ConfigDriftEngine:
    """Manages configuration snapshots, drift detection, and confirmed rollbacks."""

    def backup_device_config(self, device_id: int) -> Dict[str, Any]:
        """
        Takes a genuine configuration backup of a Cisco device:
        1. Validates device identity and capabilities
        2. Executes 'show running-config' via cli_manager
        3. Sanitizes all sensitive credentials before saving
        4. Computes sha256 checksum and file size on sanitized content
        5. Saves sanitized configuration file to disk and SQLite config_backups
        6. Compares against the previous backup to detect drift automatically
        """
        device = database.get_device_by_id(device_id)
        if not device:
            return {"success": False, "error": f"Device #{device_id} not found"}

        dev_name = device["name"]

        # 1. Identity validation
        if device.get("identity_status") == "deleted_in_gns3":
            return {
                "success": False,
                "error": f"Device '{dev_name}' is deleted in GNS3. Configuration backup blocked."
            }

        # 2. Capability validation
        cap_check = validate_device_capability(device, "cisco_ios")
        if not cap_check["allowed"]:
            return {
                "success": False,
                "error": f"Configuration backup not supported on '{dev_name}': {cap_check['reason']}"
            }

        res = cli_manager.execute_command(device_id, "show running-config")
        if not res.get("success") or not res.get("output"):
            return {
                "success": False,
                "error": f"Failed to retrieve running configuration from {dev_name}: {res.get('error')}"
            }

        raw_config = res["output"]
        cleaned = clean_cisco_config(raw_config)
        sanitized = sanitize_sensitive_config(cleaned)

        # Checksum & File Path strictly on sanitized configuration
        checksum = hashlib.sha256(sanitized.encode("utf-8")).hexdigest()
        size_bytes = len(sanitized.encode("utf-8"))
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_dev_name = re.sub(r"[^A-Za-z0-9_\-]", "_", dev_name)
        filename = f"{safe_dev_name}_{timestamp_str}_{checksum[:8]}.cfg"
        file_path = os.path.join(BACKUP_DIR, filename)

        validate_safe_backup_path(file_path)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(sanitized)

        # Record in database strictly sanitized
        backup_id = database.record_config_backup(
            device_id=device_id,
            device_name=dev_name,
            config_source="cli_show_running_config",
            file_path=file_path,
            config_size=size_bytes,
            checksum=checksum,
            details=f"Secure sanitized backup completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            config_text=sanitized,
            result_status="success"
        )

        # Check for drift against the previous snapshot
        existing_backups = database.get_config_backups(device_id=device_id, limit=3)
        drift_info = {"has_drift": False, "summary": "Baseline configuration recorded."}
        if len(existing_backups) >= 2:
            prev_backup = existing_backups[1]  # The backup immediately preceding this one
            prev_config = prev_backup.get("config_text") or ""
            if not prev_config and prev_backup.get("file_path"):
                try:
                    v_prev_path = validate_safe_backup_path(prev_backup["file_path"])
                    if os.path.exists(v_prev_path):
                        with open(v_prev_path, "r", encoding="utf-8") as f:
                            prev_config = f.read()
                except Exception:
                    pass

            drift_res = analyze_config_differences(
                prev_config, sanitized,
                label_a=f"Backup #{prev_backup['id']} ({prev_backup['timestamp']})",
                label_b=f"Backup #{backup_id} ({datetime.now().isoformat()})"
            )

            # Record drift record in SQLite
            database.record_config_drift(
                device_id=device_id,
                device_name=dev_name,
                baseline_backup_id=prev_backup["id"],
                current_backup_id=backup_id,
                has_drift=drift_res["has_drift"],
                drift_categories=drift_res["categories"],
                diff_text=drift_res["diff_text"],
                summary=drift_res["summary"],
                status="detected" if drift_res["has_drift"] else "clean"
            )
            drift_info = drift_res

        return {
            "success": True,
            "backup_id": backup_id,
            "device_name": dev_name,
            "checksum": checksum,
            "size_bytes": size_bytes,
            "file_path": file_path,
            "drift_detected": drift_info.get("has_drift", False),
            "drift_summary": drift_info.get("summary", "")
        }

    def compare_snapshots(self, backup_id_1: int, backup_id_2: int) -> Dict[str, Any]:
        """Compares any two arbitrary configuration snapshots from the database."""
        b1 = database.get_config_backup_by_id(backup_id_1)
        b2 = database.get_config_backup_by_id(backup_id_2)

        if not b1 or not b2:
            return {"success": False, "error": "One or both backup snapshots were not found."}

        cfg1 = b1.get("config_text") or ""
        if not cfg1 and b1.get("file_path"):
            try:
                v_path1 = validate_safe_backup_path(b1["file_path"])
                if os.path.exists(v_path1):
                    with open(v_path1, "r", encoding="utf-8") as f:
                        cfg1 = f.read()
            except Exception as e:
                return {"success": False, "error": f"Invalid backup file path for snapshot #{b1['id']}: {e}"}

        cfg2 = b2.get("config_text") or ""
        if not cfg2 and b2.get("file_path"):
            try:
                v_path2 = validate_safe_backup_path(b2["file_path"])
                if os.path.exists(v_path2):
                    with open(v_path2, "r", encoding="utf-8") as f:
                        cfg2 = f.read()
            except Exception as e:
                return {"success": False, "error": f"Invalid backup file path for snapshot #{b2['id']}: {e}"}

        diff_res = analyze_config_differences(
            cfg1, cfg2,
            label_a=f"Snapshot #{b1['id']} ({b1['device_name']} @ {b1['timestamp']})",
            label_b=f"Snapshot #{b2['id']} ({b2['device_name']} @ {b2['timestamp']})"
        )

        return {
            "success": True,
            "snapshot_1": {
                "id": b1["id"],
                "device_name": b1["device_name"],
                "timestamp": b1["timestamp"],
                "checksum": b1["checksum"]
            },
            "snapshot_2": {
                "id": b2["id"],
                "device_name": b2["device_name"],
                "timestamp": b2["timestamp"],
                "checksum": b2["checksum"]
            },
            "has_drift": diff_res["has_drift"],
            "drift_categories": diff_res["categories"],
            "diff_text": diff_res["diff_text"],
            "summary": diff_res["summary"],
            "total_lines_changed": diff_res["total_lines_changed"]
        }

    def check_device_drift(self, device_id: int) -> Dict[str, Any]:
        """
        Polls device running-config and compares with the latest saved baseline backup.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            return {"success": False, "error": "Device not found"}

        backups = database.get_config_backups(device_id=device_id, limit=1)
        if not backups:
            # No baseline exists yet; take initial backup
            initial = self.backup_device_config(device_id)
            return {
                "success": True,
                "has_drift": False,
                "message": "Initial configuration baseline created.",
                "backup": initial
            }

        baseline = backups[0]
        base_cfg = baseline.get("config_text") or ""
        if not base_cfg and baseline.get("file_path"):
            try:
                v_path = validate_safe_backup_path(baseline["file_path"])
                if os.path.exists(v_path):
                    with open(v_path, "r", encoding="utf-8") as f:
                        base_cfg = f.read()
            except Exception:
                pass

        # Fetch current live running config
        res = cli_manager.execute_command(device_id, "show running-config")
        if not res.get("success"):
            err_msg = res.get("error", "Unknown error")
            return {
                "success": False,
                "is_unavailable": True,
                "device_id": device_id,
                "device_name": device["name"],
                "error": f"Device '{device['name']}' is currently unavailable or unreachable: {err_msg}",
                "message": "Device is offline/stopped. Configuration drift check cannot be performed on an unreachable device."
            }

        live_cleaned = clean_cisco_config(res.get("output", ""))
        live_sanitized = sanitize_sensitive_config(live_cleaned)
        drift_res = analyze_config_differences(
            base_cfg, live_sanitized,
            label_a=f"Baseline #{baseline['id']} ({baseline['timestamp']})",
            label_b="Live Running Configuration"
        )

        return {
            "success": True,
            "device_id": device_id,
            "device_name": device["name"],
            "baseline_id": baseline["id"],
            "has_drift": drift_res["has_drift"],
            "drift_categories": drift_res["categories"],
            "diff_text": drift_res["diff_text"],
            "summary": drift_res["summary"],
            "total_lines_changed": drift_res["total_lines_changed"]
        }

    def restore_configuration(self, device_id: int, backup_id: int, confirmed: bool = False) -> Dict[str, Any]:
        """
        Restores a previously saved configuration snapshot onto a Cisco device.
        STRICT SAFETY:
        - Requires confirmed=True to execute configuration commands!
        - Validates that backup belongs to the target device.
        - Validates device identity and Cisco IOS capability.
        """
        if not confirmed:
            return {
                "success": False,
                "confirmation_required": True,
                "message": "Explicit confirmation required before applying configuration rollback to live network device."
            }

        device = database.get_device_by_id(device_id)
        backup = database.get_config_backup_by_id(backup_id)

        if not device:
            return {"success": False, "error": f"Device #{device_id} not found."}
        if not backup:
            return {"success": False, "error": f"Configuration backup snapshot #{backup_id} not found."}

        # Device ownership validation
        if backup.get("device_id") != device_id:
            return {
                "success": False,
                "error": f"Security violation: Backup #{backup_id} belongs to device #{backup.get('device_id')} ('{backup.get('device_name')}'), not device #{device_id} ('{device['name']}'). Rollback aborted."
            }

        # Device identity & capability validation
        if device.get("identity_status") == "deleted_in_gns3":
            return {
                "success": False,
                "error": f"Device '{device['name']}' has been removed from GNS3. Configuration restore cannot be performed."
            }

        cap_check = validate_device_capability(device, "cisco_ios")
        if not cap_check["allowed"]:
            return {
                "success": False,
                "error": f"Configuration restore not supported on '{device['name']}': {cap_check['reason']}"
            }

        config_text = backup.get("config_text") or ""
        if not config_text and backup.get("file_path"):
            try:
                v_path = validate_safe_backup_path(backup["file_path"])
                if os.path.exists(v_path):
                    with open(v_path, "r", encoding="utf-8") as f:
                        config_text = f.read()
            except Exception as e:
                return {"success": False, "error": f"Invalid backup file path: {e}"}

        if not config_text:
            return {"success": False, "error": "Configuration snapshot content is empty."}

        # Format into clean Cisco CLI configuration commands
        commands = ["configure terminal"]
        for line in config_text.splitlines():
            l_str = line.strip()
            # Skip non-configurable lines
            if not l_str or l_str.startswith("!") or l_str.startswith("version ") or l_str.startswith("Current configuration") or l_str.startswith("Building configuration"):
                continue
            # Filter interface blocks and commands
            commands.append(l_str)
        commands.append("end")

        cli_batch = "\n".join(commands)
        exec_res = cli_manager.execute_command(device_id, cli_batch)

        success = exec_res.get("success", False)
        # Log recovery/audit record
        database.record_recovery_audit(
            recovery_id=None,
            device_id=device_id,
            device_name=device["name"],
            action="config_restore",
            commands_executed=f"Restored Snapshot #{backup_id} ({len(commands)} lines)",
            execution_output=exec_res.get("output", "")[:500],
            verification_result="Config applied via CLI" if success else f"Error: {exec_res.get('error')}",
            operator="admin"
        )

        return {
            "success": success,
            "device_name": device["name"],
            "backup_id": backup_id,
            "message": f"Successfully restored configuration from Snapshot #{backup_id} on {device['name']}" if success else f"Restore encountered error: {exec_res.get('error')}",
            "execution_output": exec_res.get("output", "")
        }

    def migrate_existing_backups_sanitization(self) -> Dict[str, Any]:
        """
        Scans all historical configuration backups in database and on disk.
        Sanitizes any unmasked secrets or community strings, updates SQLite records
        and file contents on disk, recalculating checksums.
        Preserves all historical records without data loss.
        """
        backups = database.get_config_backups(limit=1000)
        migrated_count = 0
        total_count = len(backups)

        for b in backups:
            cfg_text = b.get("config_text") or ""
            fpath = b.get("file_path") or ""

            if not cfg_text and fpath and os.path.exists(fpath):
                try:
                    v_path = validate_safe_backup_path(fpath)
                    with open(v_path, "r", encoding="utf-8") as f:
                        cfg_text = f.read()
                except Exception:
                    pass

            if not cfg_text:
                continue

            sanitized = sanitize_sensitive_config(cfg_text)
            if sanitized != cfg_text or not b.get("config_text"):
                new_checksum = hashlib.sha256(sanitized.encode("utf-8")).hexdigest()
                new_size = len(sanitized.encode("utf-8"))

                if fpath and os.path.exists(fpath):
                    try:
                        v_path = validate_safe_backup_path(fpath)
                        with open(v_path, "w", encoding="utf-8") as f:
                            f.write(sanitized)
                    except Exception as e:
                        logger.warning(f"Failed to update backup file {fpath}: {e}")

                conn = database.get_db_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE config_backups SET config_text = ?, checksum = ?, config_size = ? WHERE id = ?",
                        (sanitized, new_checksum, new_size, b["id"])
                    )
                    conn.commit()
                finally:
                    conn.close()
                migrated_count += 1

        logger.info(f"Configuration backup sanitization migration completed: {migrated_count}/{total_count} records sanitized.")
        return {
            "total_backups": total_count,
            "migrated_count": migrated_count,
            "status": "completed"
        }


# Global singleton
config_drift = ConfigDriftEngine()
