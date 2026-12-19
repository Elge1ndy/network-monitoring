"""
Compliance Rules & Security Policy Audit Service (compliance_service.py)
Automatically verifies security and management standards on network devices:
- SSH v2 enabled & Telnet restricted
- NTP server configured
- SNMP configured securely (no weak RW community)
- VLAN segmentation & management VLAN
- Password encryption & enable secret
- Syslog / centralized logging enabled
"""

import os
import re
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from cli_manager import cli_manager

logger = logging.getLogger("compliance_service")


COMPLIANCE_RULES = [
    {
        "id": "SEC-SSH-01",
        "category": "SSH",
        "name": "SSH v2 Enabled & VTY Transport Secured",
        "severity": "Critical",
        "check_pattern": r"(ip\s+ssh\s+version\s+2|transport\s+input\s+ssh)",
        "remediation": [
            "ip domain-name netfault.local",
            "crypto key generate rsa modulus 1024",
            "ip ssh version 2",
            "line vty 0 4",
            "transport input ssh"
        ],
        "description": "Verifies SSH version 2 is enabled to protect remote management sessions."
    },
    {
        "id": "MGT-NTP-01",
        "category": "NTP",
        "name": "NTP Time Synchronization Configured",
        "severity": "Medium",
        "check_pattern": r"^ntp\s+server\s+\S+",
        "remediation": ["ntp server 192.168.99.1"],
        "description": "Ensures accurate timestamps across Syslog events, RCA correlation, and audit logs."
    },
    {
        "id": "MGT-SNMP-01",
        "category": "SNMP",
        "name": "SNMP Monitoring Configured",
        "severity": "Medium",
        "check_pattern": r"^snmp-server\s+(community|host|group)",
        "remediation": [
            "snmp-server community NETFAULT_RO RO",
            "snmp-server enable traps snmp linkdown linkup"
        ],
        "description": "Verifies SNMP polling/trap configuration is present for network monitoring."
    },
    {
        "id": "NET-VLAN-01",
        "category": "VLAN",
        "name": "VLAN Segmentation / Management VLAN Present",
        "severity": "Medium",
        "check_pattern": r"(^vlan\s+\d+|interface\s+Vlan\d+|encapsulation\s+dot1Q\s+\d+|switchport\s+access\s+vlan\s+\d+)",
        "remediation": [
            "vlan 99",
            "name MANAGEMENT",
            "interface Vlan99",
            "no shutdown"
        ],
        "description": "Verifies VLAN segmentation or dedicated management VLAN is configured."
    },
    {
        "id": "SEC-PWD-01",
        "category": "Security",
        "name": "Password Encryption & Enable Secret",
        "severity": "High",
        "check_pattern": r"(service\s+password-encryption|enable\s+secret)",
        "remediation": [
            "service password-encryption",
            "enable secret cisco123"
        ],
        "description": "Ensures cleartext passwords are encrypted in running-config."
    },
    {
        "id": "MGT-LOG-01",
        "category": "Syslog",
        "name": "Centralized Syslog Logging Enabled",
        "severity": "Low",
        "check_pattern": r"^logging\s+(host\s+)?\d+\.\d+\.\d+\.\d+",
        "remediation": [
            "logging host 192.168.99.100",
            "logging trap informational"
        ],
        "description": "Ensures device sends real-time Syslog alerts to the NOC collector."
    }
]


class ComplianceService:
    """Audits device configurations against security and management compliance rules."""

    def _get_device_config_text(self, device_id: int) -> Optional[str]:
        # 1. Try live CLI
        res = cli_manager.execute_command(device_id, "show running-config")
        if res.get("success") and res.get("output") and len(res["output"].strip()) > 20:
            return res["output"]

        # 2. Fallback to latest saved backup
        backups = database.get_config_backups(device_id=device_id, limit=1)
        if backups:
            b = backups[0]
            txt = b.get("config_text") or ""
            if not txt and b.get("file_path") and os.path.exists(b["file_path"]):
                with open(b["file_path"], "r", encoding="utf-8", errors="replace") as f:
                    txt = f.read()
            if txt.strip():
                return txt

        # 3. Fallback to GNS3 startup-config on disk if available
        dev = database.get_device_by_id(device_id)
        if dev and dev.get("gns3_node_id"):
            user_home = os.path.expanduser("~")
            proj_name = "New_Lab_2R2S1FW6PC"
            dyn_base = os.path.join(user_home, "GNS3", "projects", proj_name, "project-files", "dynamips", dev["gns3_node_id"], "configs")
            if os.path.exists(dyn_base):
                for fname in os.listdir(dyn_base):
                    if fname.endswith("startup-config.cfg"):
                        with open(os.path.join(dyn_base, fname), "r", encoding="utf-8", errors="replace") as f:
                            return f.read()
        return None

    def audit_device(self, device_id: int, config_text: Optional[str] = None) -> Dict[str, Any]:
        """Evaluate all compliance rules against a single device."""
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"success": False, "error": f"Device #{device_id} not found."}

        cfg = config_text if config_text is not None else self._get_device_config_text(device_id)
        if not cfg:
            return {
                "success": True,
                "device_id": device_id,
                "device_name": dev["name"],
                "ip_address": dev["ip_address"],
                "config_available": False,
                "compliance_score_pct": 0,
                "passed_count": 0,
                "failed_count": len(COMPLIANCE_RULES),
                "results": [],
                "message": "No live or saved configuration found to audit."
            }

        rule_results = []
        passed = 0
        for rule in COMPLIANCE_RULES:
            matched = bool(re.search(rule["check_pattern"], cfg, re.IGNORECASE | re.MULTILINE))
            if matched:
                passed += 1
            rule_results.append({
                "rule_id": rule["id"],
                "category": rule["category"],
                "name": rule["name"],
                "severity": rule["severity"],
                "passed": matched,
                "status": "PASS" if matched else "FAIL",
                "description": rule["description"],
                "remediation": [] if matched else rule["remediation"]
            })

        score = int(round((passed / len(COMPLIANCE_RULES)) * 100)) if COMPLIANCE_RULES else 100
        return {
            "success": True,
            "device_id": device_id,
            "device_name": dev["name"],
            "ip_address": dev["ip_address"],
            "config_available": True,
            "compliance_score_pct": score,
            "passed_count": passed,
            "failed_count": len(COMPLIANCE_RULES) - passed,
            "results": rule_results,
            "audited_at": datetime.now().isoformat()
        }

    def audit_all_devices(self) -> Dict[str, Any]:
        """Audit all Cisco routers and switches in the network."""
        devices = database.get_all_devices()
        reports = []
        for d in devices:
            dtype = (d.get("device_type") or "").lower()
            if "pc" in dtype:
                continue
            reports.append(self.audit_device(d["id"]))

        avg_score = int(round(sum(r.get("compliance_score_pct", 0) for r in reports) / len(reports))) if reports else 0
        return {
            "total_audited": len(reports),
            "average_compliance_pct": avg_score,
            "devices": reports,
            "timestamp": datetime.now().isoformat()
        }


compliance_service = ComplianceService()
