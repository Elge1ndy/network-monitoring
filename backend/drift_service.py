"""
Config Drift Detection Service (drift_service.py)
Compares current device running configurations against Golden Config baselines
and detects unauthorized changes across interfaces, IPs, VLANs, routing, and security.
"""

import os
import hashlib
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from cli_manager import cli_manager
from config_drift import clean_cisco_config, analyze_config_differences

logger = logging.getLogger("drift_service")

GOLDEN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "golden_configs")
os.makedirs(GOLDEN_DIR, exist_ok=True)


class DriftService:
    """Manages Golden Config baselines and detects unauthorized configuration drift."""

    def _golden_path(self, device_id: int) -> str:
        return os.path.join(GOLDEN_DIR, f"device_{device_id}_golden.cfg")

    def set_golden_config(self, device_id: int, config_text: Optional[str] = None) -> Dict[str, Any]:
        """
        Save a Golden Config baseline for a device.
        If config_text is not provided, fetches live 'show running-config' or uses latest saved backup.
        """
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"success": False, "error": f"Device #{device_id} not found."}

        if not config_text:
            res = cli_manager.execute_command(device_id, "show running-config")
            if res.get("success") and res.get("output"):
                config_text = clean_cisco_config(res["output"])
            else:
                backups = database.get_config_backups(device_id=device_id, limit=1)
                if backups:
                    b = backups[0]
                    config_text = b.get("config_text") or ""
                    if not config_text and b.get("file_path") and os.path.exists(b["file_path"]):
                        with open(b["file_path"], "r", encoding="utf-8", errors="replace") as f:
                            config_text = f.read()

        if not config_text or not config_text.strip():
            return {"success": False, "error": f"No live or saved configuration available for {dev['name']}."}

        cleaned = clean_cisco_config(config_text)
        checksum = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
        path = self._golden_path(device_id)
        with open(path, "w", encoding="utf-8") as f:
            f.write(cleaned)

        return {
            "success": True,
            "device_id": device_id,
            "device_name": dev["name"],
            "golden_path": path,
            "checksum": checksum,
            "size_bytes": len(cleaned.encode("utf-8")),
            "saved_at": datetime.now().isoformat()
        }

    def get_golden_config(self, device_id: int) -> Optional[str]:
        path = self._golden_path(device_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        # Fallback to oldest/baseline backup in DB if no explicit golden file saved
        backups = database.get_config_backups(device_id=device_id, limit=50)
        if backups:
            baseline = backups[-1]
            txt = baseline.get("config_text") or ""
            if not txt and baseline.get("file_path") and os.path.exists(baseline["file_path"]):
                with open(baseline["file_path"], "r", encoding="utf-8", errors="replace") as f:
                    txt = f.read()
            return txt or None
        return None

    def check_drift(self, device_id: int, live_config: Optional[str] = None) -> Dict[str, Any]:
        """Compare current device configuration against Golden Config baseline."""
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"success": False, "error": f"Device #{device_id} not found."}

        golden = self.get_golden_config(device_id)
        if not golden:
            return {
                "success": True,
                "device_id": device_id,
                "device_name": dev["name"],
                "has_golden": False,
                "has_drift": False,
                "summary": "No Golden Config baseline set yet. Save a Golden Config first."
            }

        current = live_config
        source = "provided"
        if not current:
            res = cli_manager.execute_command(device_id, "show running-config")
            if res.get("success") and res.get("output"):
                current = clean_cisco_config(res["output"])
                source = "live_cli"
            else:
                backups = database.get_config_backups(device_id=device_id, limit=1)
                if backups:
                    b = backups[0]
                    current = b.get("config_text") or ""
                    if not current and b.get("file_path") and os.path.exists(b["file_path"]):
                        with open(b["file_path"], "r", encoding="utf-8", errors="replace") as f:
                            current = f.read()
                    source = "latest_backup"

        if not current:
            return {
                "success": False,
                "device_id": device_id,
                "device_name": dev["name"],
                "error": "Could not retrieve current configuration (device offline and no backup found)."
            }

        diff = analyze_config_differences(
            golden,
            clean_cisco_config(current),
            label_a=f"Golden Config ({dev['name']})",
            label_b=f"Current Config ({source})"
        )

        return {
            "success": True,
            "device_id": device_id,
            "device_name": dev["name"],
            "has_golden": True,
            "source": source,
            "has_drift": diff["has_drift"],
            "categories": diff["categories"],
            "total_lines_changed": diff["total_lines_changed"],
            "summary": diff["summary"],
            "diff_text": diff["diff_text"],
            "checked_at": datetime.now().isoformat()
        }

    def check_all_devices_drift(self) -> Dict[str, Any]:
        """Run Golden Config drift check across all Cisco routers and switches."""
        devices = database.get_all_devices()
        reports = []
        drifted = 0
        for d in devices:
            dtype = (d.get("device_type") or "").lower()
            if "pc" in dtype:
                continue
            rep = self.check_drift(d["id"])
            if rep.get("has_drift"):
                drifted += 1
            reports.append(rep)

        return {
            "total_checked": len(reports),
            "drifted_devices": drifted,
            "reports": reports,
            "timestamp": datetime.now().isoformat()
        }


drift_service = DriftService()
