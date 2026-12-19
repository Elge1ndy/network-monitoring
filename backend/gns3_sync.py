import os
import re
import threading
import logging
import ipaddress
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from gns3_client import GNS3Client

import json
from collections import defaultdict
from device_capabilities import determine_device_profile

log = logging.getLogger(__name__)

class GNS3SyncManager:
    """
    Manages continuous bidirectional synchronization between Network Monitoring DB and GNS3.
    Uses real GNS3 Node UUID as the authoritative external identifier.
    Detects renamed, added, deleted, and changed devices safely without deleting historical data.
    """

    def __init__(self):
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self.sync_version = 1
        self.last_sync_time: Optional[str] = None
        self.recent_events: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self._reconcile_lock = threading.Lock()
        self._stop_event = threading.Event()
        self.is_connected = False
        self.current_project_id: Optional[str] = None
        self.current_project_name: str = "NetFault_Enterprise_Network"
        self.current_project_path: Optional[str] = None
        self.last_sync_report: Dict[str, Any] = {
            "status": "idle",
            "added": [],
            "updated": [],
            "unchanged": [],
            "conflicts": [],
            "deleted_in_gns3": []
        }

    def _get_client(self) -> GNS3Client:
        url = os.environ.get("GNS3_URL") or database.get_setting("gns3_url", "http://127.0.0.1:3080")
        user = os.environ.get("GNS3_USERNAME") or database.get_setting("gns3_username", "admin")
        pwd = os.environ.get("GNS3_PASSWORD") or database.get_setting("gns3_password", "admin")
        return GNS3Client(base_url=url, username=user, password=pwd)

    def log_event(self, event_type: str, message: str):
        now = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            self.recent_events.insert(0, {
                "time": now,
                "type": event_type,
                "message": message
            })
            if len(self.recent_events) > 25:
                self.recent_events.pop()
            self.sync_version += 1

    def get_status(self) -> Dict[str, Any]:
        return {
            "active": self.running,
            "connected": self.is_connected,
            "sync_version": self.sync_version,
            "last_sync_time": self.last_sync_time,
            "project_id": self.current_project_id,
            "project_name": self.current_project_name,
            "recent_events": self.recent_events[:10],
            "sync_report": self.last_sync_report
        }

    def _read_vpcs_startup_ip(self, node_id: str) -> Optional[str]:
        """Read the IP address configured in the node's startup.vpc file."""
        if not node_id:
            return None
        user_home = os.path.expanduser("~")
        roots = []
        if self.current_project_path:
            roots.append(self.current_project_path)
        roots.append(os.path.join(user_home, "GNS3", "projects", self.current_project_name))
        startup_file = None
        for root in roots:
            candidate = os.path.join(root, "project-files", "vpcs", node_id, "startup.vpc")
            if os.path.exists(candidate):
                startup_file = candidate
                break
        if not startup_file:
            return None
        try:
            with open(startup_file, "r", encoding="utf-8") as f:
                content = f.read()
            m = re.search(r"ip\s+([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)", content)
            if m:
                return m.group(1)
        except Exception:
            pass
        return None

    def _vpcs_startup_file(self, node_id: str) -> Optional[str]:
        """Return this node's actual startup.vpc path in the selected GNS3 project."""
        if not node_id:
            return None
        roots = [self.current_project_path]
        roots.append(os.path.join(os.path.expanduser("~"), "GNS3", "projects", self.current_project_name))
        for root in roots:
            if not root:
                continue
            path = os.path.join(root, "project-files", "vpcs", node_id, "startup.vpc")
            if os.path.isfile(path) or os.path.isdir(os.path.dirname(path)):
                return path
        return None

    def _cisco_startup_configs(self, node_id: str) -> List[str]:
        """Find GNS3 Dynamips startup configs for one IOS node."""
        if not node_id:
            return []
        roots = [self.current_project_path]
        roots.append(os.path.join(os.path.expanduser("~"), "GNS3", "projects", self.current_project_name))
        paths: List[str] = []
        for root in roots:
            if not root:
                continue
            config_dir = os.path.join(root, "project-files", "dynamips", node_id, "configs")
            if os.path.isdir(config_dir):
                paths.extend(
                    os.path.join(config_dir, name)
                    for name in os.listdir(config_dir)
                    if "startup-config" in name.lower() and name.lower().endswith((".cfg", ".txt"))
                )
        return list(dict.fromkeys(paths))

    @staticmethod
    def _replace_vpcs_startup_config(path: str, name: str, ip_address: str) -> None:
        """Update only the VPCS name and IP lines, preserving other startup commands."""
        content = ""
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        lines = content.splitlines()
        ip_lines = [line for line in lines if re.match(r"^\s*ip\s+", line, re.IGNORECASE)]
        if len(ip_lines) > 1:
            raise RuntimeError("VPCS startup file contains multiple IP commands; refusing an ambiguous update.")
        gateway_match = re.match(r"^\s*ip\s+\S+(?:/\d+)?\s+(\d{1,3}(?:\.\d{1,3}){3})\s*$", ip_lines[0], re.IGNORECASE) if ip_lines else None
        gateway = gateway_match.group(1) if gateway_match else None
        ip_cmd = f"ip {ip_address}/24" + (f" {gateway}" if gateway else "")
        safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", name) or "VPCS"
        out: List[str] = []
        name_written = False
        ip_written = False
        for line in lines:
            if re.match(r"^\s*set\s+pcname\s+", line, re.IGNORECASE):
                if not name_written:
                    out.append(f"set pcname {safe_name}")
                    name_written = True
            elif re.match(r"^\s*ip\s+", line, re.IGNORECASE):
                if not ip_written:
                    out.append(ip_cmd)
                    ip_written = True
            else:
                out.append(line)
        if not name_written:
            out.insert(0, f"set pcname {safe_name}")
        if not ip_written:
            out.append(ip_cmd)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temp_path = path + ".netfault.tmp"
        with open(temp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out).rstrip() + "\n")
        os.replace(temp_path, path)

    @staticmethod
    def _cisco_interface_with_ip(config: str, ip_address: str) -> Optional[tuple]:
        """Find the unique IOS interface and mask currently owning an IP address."""
        current_interface = None
        matches = []
        for line in config.splitlines():
            interface_match = re.match(r"^\s*interface\s+(\S+)", line, re.IGNORECASE)
            if interface_match:
                current_interface = interface_match.group(1)
                continue
            address_match = re.match(r"^\s*ip\s+address\s+(\d{1,3}(?:\.\d{1,3}){3})\s+(\d{1,3}(?:\.\d{1,3}){3})\s*$", line, re.IGNORECASE)
            if current_interface and address_match and address_match.group(1) == ip_address:
                matches.append((current_interface, address_match.group(2)))
        if len(matches) > 1:
            raise RuntimeError(f"IP {ip_address} is configured on multiple IOS interfaces; choose an interface explicitly.")
        return matches[0] if matches else None

    @classmethod
    def _replace_cisco_startup_ip(cls, path: str, old_ip: str, new_ip: str) -> bool:
        """Replace an exact static IP in IOS startup configuration, retaining its mask."""
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        found = cls._cisco_interface_with_ip(content, old_ip)
        if not found:
            return False
        pattern = re.compile(
            r"(?im)^(\s*ip\s+address\s+)" + re.escape(old_ip) + r"(\s+\d{1,3}(?:\.\d{1,3}){3}\s*)$"
        )
        updated, count = pattern.subn(lambda m: f"{m.group(1)}{new_ip}{m.group(2)}", content, count=1)
        if count != 1:
            return False
        temp_path = path + ".netfault.tmp"
        with open(temp_path, "w", encoding="utf-8", newline="") as f:
            f.write(updated)
        os.replace(temp_path, path)
        return True

    @staticmethod
    def _cable_incident_description(link: Dict[str, Any]) -> str:
        src_name = link.get("source_name") or f"Device-{link['source_device_id']}"
        dst_name = link.get("target_name") or f"Device-{link['target_device_id']}"
        return (
            f"GNS3 cable was removed from link #{link['id']} between "
            f"{src_name} ({link.get('source_port_label') or 'port unknown'}) and "
            f"{dst_name} ({link.get('target_port_label') or 'port unknown'})."
        )

    def _set_gns3_cable_state(self, link: Dict[str, Any], is_connected: bool) -> None:
        """Persist removed/restored GNS3 cable state and its matching fault incident."""
        src_id = link["source_device_id"]
        dst_id = link["target_device_id"]
        src_name = link.get("source_name") or f"Device-{src_id}"
        dst_name = link.get("target_name") or f"Device-{dst_id}"
        src_port = link.get("source_port_label") or "Port"
        dst_port = link.get("target_port_label") or "Port"
        reason = "Link operating normally" if is_connected else self._cable_incident_description(link)
        database.upsert_link_status(
            topology_link_id=link["id"],
            source_device_id=src_id,
            source_interface=src_port,
            target_device_id=dst_id,
            target_interface=dst_port,
            status="active" if is_connected else "failed",
            failure_reason=reason,
        )

        matching_incident = next((
            incident for incident in database.get_active_faults()
            if incident.get("fault_type") == "Link Failure"
            and incident.get("description") == self._cable_incident_description(link)
        ), None)
        if not is_connected:
            if not matching_incident:
                source = database.get_device_by_id(src_id) or {}
                database.create_fault_incident(
                    device_id=src_id,
                    device_name=f"{src_name} <-> {dst_name}",
                    ip_address=source.get("ip_address") or "0.0.0.0",
                    fault_type="Link Failure",
                    severity="Critical",
                    description=reason,
                )
            return

        if matching_incident:
            database.resolve_fault_incident(
                matching_incident["id"],
                recovery_note="GNS3 cable was restored and confirmed by topology sync.",
            )

    def _read_cisco_startup_ip(self, node_id: str) -> Optional[str]:
        """Read the primary management or interface IP configured in the Cisco IOS startup-config."""
        if not node_id:
            return None
        user_home = os.path.expanduser("~")
        candidate_paths = []
        if self.current_project_path:
            candidate_paths.append(os.path.join(self.current_project_path, "project-files", "dynamips", node_id, "configs", "startup-config.cfg"))
            candidate_paths.append(os.path.join(self.current_project_path, "project-files", "dynamips", node_id, "configs", "i1_startup-config.cfg"))
        candidate_paths.extend([
            os.path.join(user_home, "GNS3", "projects", self.current_project_name, "project-files", "dynamips", node_id, "configs", "startup-config.cfg"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gns3_project", self.current_project_name, "project-files", "dynamips", node_id, "configs", "startup-config.cfg")
        ])
        for cfg_file in candidate_paths:
            if os.path.exists(cfg_file):
                try:
                    with open(cfg_file, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    # Prefer Vlan1 or Fa0/0 or any configured interface IP
                    vlan_m = re.search(r"interface\s+Vlan1[\s\S]*?ip\s+address\s+([0-9\.]+)\s+([0-9\.]+)", content, re.IGNORECASE)
                    if vlan_m:
                        return vlan_m.group(1)
                    fa_m = re.search(r"interface\s+FastEthernet0/0[\s\S]*?ip\s+address\s+([0-9\.]+)\s+([0-9\.]+)", content, re.IGNORECASE)
                    if fa_m:
                        return fa_m.group(1)
                    gen_m = re.search(r"ip\s+address\s+([0-9\.]+)\s+([0-9\.]+)", content, re.IGNORECASE)
                    if gen_m:
                        return gen_m.group(1)
                except Exception:
                    pass
        return None

    def push_ip_to_gns3(
        self,
        device_id: int,
        new_name: str,
        new_ip: str,
        old_ip: Optional[str] = None,
        old_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Apply an IP/name change to the actual GNS3 node and report its verification state."""
        device = database.get_device_by_id(device_id)
        if not device:
            return {"success": False, "message": "Device not found in the database."}
        node_id = device.get("gns3_node_id")
        if not node_id:
            return {"success": False, "message": "This device is not linked to a GNS3 node."}
        if device.get("identity_status") in {"unverified", "conflict", "deleted_in_gns3"}:
            return {"success": False, "message": f"GNS3 identity is not verified ({device.get('identity_status')}); refusing to change a possibly unrelated node."}
        if new_ip:
            try:
                ipaddress.IPv4Address(new_ip)
            except ValueError:
                return {"success": False, "message": f"Invalid IPv4 address: {new_ip}."}

        previous_ip = old_ip if old_ip is not None else device.get("ip_address")
        previous_name = old_name if old_name is not None else device.get("name")
        conn_cfg = database.get_device_connection(device_id) or {}
        platform = (conn_cfg.get("platform") or ("vpcs" if device.get("device_type") == "PC" else "cisco_ios")).lower()
        project_id = device.get("gns3_project_id") or self.current_project_id or database.get_setting("gns3_selected_project_id", "")
        client = self._get_client()

        try:
            for project in client.get_projects():
                if project.get("project_id") == project_id:
                    self.current_project_name = project.get("name") or self.current_project_name
                    self.current_project_path = project.get("path") or self.current_project_path
                    break
        except Exception as exc:
            log.warning("Could not resolve GNS3 project folder before IP update: %s", exc)

        result: Dict[str, Any] = {
            "success": False,
            "node_id": node_id,
            "ip_address": new_ip,
            "startup_file_updated": False,
            "live_console_updated": False,
            "verified": False,
            "ip_changed": bool(new_ip and new_ip != previous_ip),
        }

        if not new_ip or new_ip == previous_ip:
            if not new_ip and previous_ip:
                result["message"] = "A GNS3-linked device must keep a valid IPv4 address; enter the new address instead of clearing it."
                return result
            if new_name == previous_name:
                result.update(success=True, verified=True, message="No GNS3 IP or name change was needed.")
                return result
            if "vpcs" in platform and new_ip:
                startup_path = self._vpcs_startup_file(node_id)
                if startup_path:
                    self._replace_vpcs_startup_config(startup_path, new_name, new_ip)
                    result["startup_file_updated"] = True
            try:
                result["node_renamed"] = bool(client.update_node(project_id, node_id, name=new_name))
                result["success"] = result["node_renamed"]
                result["verified"] = result["node_renamed"]
                result["message"] = "GNS3 node name updated." if result["success"] else "GNS3 did not confirm the node rename."
            except Exception as exc:
                result["message"] = f"Could not rename the GNS3 node: {exc}"
            return result
        is_running = (device.get("power_state") or "").lower() == "started"

        if "vpcs" in platform:
            startup_path = self._vpcs_startup_file(node_id)
            if startup_path:
                self._replace_vpcs_startup_config(startup_path, new_name, new_ip)
                result["startup_file_updated"] = True

            if is_running:
                from cli_manager import cli_manager
                gateway = None
                current = cli_manager.execute_command(device_id, "show ip")
                current_gateway = re.search(
                    r"(?im)^\s*GATEWAY\s*:\s*(\d{1,3}(?:\.\d{1,3}){3})",
                    current.get("output") or "",
                ) if current.get("success") else None
                if current_gateway:
                    gateway = current_gateway.group(1)
                if startup_path and os.path.isfile(startup_path):
                    with open(startup_path, "r", encoding="utf-8", errors="replace") as f:
                        startup_text = f.read()
                    gateway_match = re.search(r"(?im)^\s*ip\s+\S+(?:/\d+)?\s+(\d{1,3}(?:\.\d{1,3}){3})\s*$", startup_text)
                    if not gateway and gateway_match:
                        gateway = gateway_match.group(1)
                live_cmd = f"ip {new_ip}/24" + (f" {gateway}" if gateway else "")
                applied = cli_manager.execute_command(device_id, live_cmd)
                if not applied.get("success"):
                    result["message"] = applied.get("error") or "GNS3 VPCS console rejected the IP configuration."
                    return result
                saved = cli_manager.execute_command(device_id, "save")
                verified = cli_manager.execute_command(device_id, "show ip")
                if not saved.get("success") or not verified.get("success") or new_ip not in (verified.get("output") or ""):
                    result["message"] = "VPCS command was sent, but the new IP could not be verified with 'show ip'."
                    return result
                result.update(live_console_updated=True, verified=True)
            elif result["startup_file_updated"]:
                result["verified"] = True
                result["message"] = "IP saved in the GNS3 VPCS startup file; it will take effect when the node starts."
            else:
                result["message"] = "The VPCS startup file was not found and the node is not running. Start the node or restore its GNS3 project files."
                return result

        elif "cisco" in platform or "ios" in platform:
            if is_running:
                from cli_manager import cli_manager
                before = cli_manager.execute_command(device_id, "show running-config")
                if not before.get("success"):
                    result["message"] = before.get("error") or "Could not read Cisco IOS running-config."
                    return result
                target = self._cisco_interface_with_ip(before.get("output") or "", previous_ip)
                if not target:
                    result["message"] = f"Could not identify a Cisco interface using the old IP {previous_ip}; no interface was changed."
                    return result
                interface_name, subnet_mask = target
                configured = cli_manager.configure_interface(
                    device_id,
                    interface_name,
                    "set_ip",
                    ip_address=new_ip,
                    subnet_mask=subnet_mask,
                )
                if not configured.get("success"):
                    result["message"] = configured.get("error") or "Cisco IOS rejected the IP configuration."
                    return result
                after = cli_manager.execute_command(device_id, "show running-config")
                verified_config = self._cisco_interface_with_ip(after.get("output") or "", new_ip) if after.get("success") else None
                if not verified_config or verified_config[0].lower() != interface_name.lower():
                    result["message"] = f"IP command was sent to {interface_name}, but show running-config did not confirm {new_ip}."
                    return result
                result.update(live_console_updated=True, verified=True, interface=interface_name)
            else:
                configs = self._cisco_startup_configs(node_id)
                updated_paths = [path for path in configs if self._replace_cisco_startup_ip(path, previous_ip, new_ip)]
                if not updated_paths:
                    result["message"] = f"No Cisco startup-config contained {previous_ip}; the IOS configuration was not changed. Start the node and configure its IP on the intended interface first."
                    return result
                result.update(startup_file_updated=True, verified=True, config_files_updated=len(updated_paths))
                result["message"] = "IP saved in the GNS3 Cisco startup-config; it will take effect when the node starts."
        else:
            result["message"] = f"Automatic IP configuration is not supported for GNS3 platform '{platform}'."
            return result

        if new_name != previous_name:
            try:
                renamed = client.update_node(project_id, node_id, name=new_name)
                result["node_renamed"] = bool(renamed)
                if not renamed:
                    result["warning"] = "The IP was applied, but GNS3 did not confirm the requested node rename."
            except Exception as exc:
                result["node_renamed"] = False
                result["warning"] = f"The IP was applied, but the GNS3 node could not be renamed: {exc}"

        result["success"] = bool(result["verified"])
        if result["success"]:
            self.log_event("ip_sync", f"Verified IP change for '{new_name}': {previous_ip} -> {new_ip} in GNS3")
        return result

    def start(self):
        if self.running:
            return
        self._stop_event.clear()
        self.running = True
        self._thread = threading.Thread(target=self._sync_loop, daemon=True, name="GNS3SyncWorker")
        self._thread.start()
        log.info("GNS3 Live Sync Service started.")

    def stop(self):
        self.running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=8.0)
        log.info("GNS3 Live Sync Service stopped.")

    def _sync_loop(self):
        while self.running and not self._stop_event.is_set():
            try:
                auto_sync = database.get_setting("gns3_auto_sync", "true").lower() == "true"
                if auto_sync:
                    self.reconcile()
            except Exception as e:
                log.debug(f"Sync iteration error: {e}")
            self._stop_event.wait(5.0)
        self.running = False

    def reconcile(self) -> Dict[str, Any]:
        if not self._reconcile_lock.acquire(blocking=False):
            return {"status": "busy", "message": "A GNS3 synchronization cycle is already running."}
        try:
            return self._reconcile_once()
        finally:
            self._reconcile_lock.release()

    def _reconcile_once(self) -> Dict[str, Any]:
        client = self._get_client()
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if not proj_id:
            try:
                projects = client.get_projects()
                if projects:
                    proj_id = projects[0]["project_id"]
                    database.update_settings({"gns3_selected_project_id": proj_id})
            except Exception:
                pass

        if not proj_id:
            self.is_connected = False
            return {"status": "error", "message": "No GNS3 project selected."}

        project_changed = self.current_project_id != proj_id
        self.current_project_id = proj_id

        # Track the real project folder so config/VPCS files can be located even
        # when GNS3 stores the project under a UUID or a renamed directory.
        if project_changed or not self.current_project_path:
            try:
                for project in client.get_projects():
                    if project.get("project_id") == proj_id:
                        self.current_project_name = project.get("name") or self.current_project_name
                        self.current_project_path = project.get("path") or self.current_project_path
                        break
            except Exception:
                pass

        # Fetch nodes and links from GNS3
        try:
            gns3_nodes = client.get_nodes(proj_id)
            gns3_links = client.get_links(proj_id)
            self.is_connected = True
        except Exception as e:
            self.is_connected = False
            return {"status": "error", "message": f"Connection to GNS3 failed: {e}"}

        self.last_sync_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        sync_report = {
            "status": "success",
            "project_id": proj_id,
            "timestamp": self.last_sync_time,
            "added": [],
            "updated": [],
            "unchanged": [],
            "conflicts": [],
            "deleted_in_gns3": []
        }

        db_devices = database.get_all_devices()
        # Group devices by GNS3 UUID
        db_by_gns3_id = defaultdict(list)
        for d in db_devices:
            gid = d.get("gns3_node_id")
            if gid:
                db_by_gns3_id[gid].append(d)

        gns3_node_ids = set()

        # 1. Authoritative UUID Reconciliation: GNS3 Nodes -> DB Devices
        for idx, n in enumerate(gns3_nodes, start=1):
            n_id = n["node_id"]
            gns3_node_ids.add(n_id)
            n_name = n["name"]
            n_status = n.get("status", "stopped")
            console_port = n.get("console")

            # Determine capabilities and device profile strictly from GNS3 node properties
            profile = determine_device_profile(n)
            auth_device_type = profile["device_type"]
            auth_platform = profile["platform"]
            auth_capabilities = json.dumps(profile["capabilities"])

            matching_devs = db_by_gns3_id.get(n_id, [])

            # Check for duplicate UUID mapping conflict
            if len(matching_devs) > 1:
                conflict_msg = f"UUID {n_id} mapped to multiple DB devices: {[d['name'] for d in matching_devs]}"
                sync_report["conflicts"].append({"node_id": n_id, "name": n_name, "error": conflict_msg})
                for d in matching_devs:
                    database.update_device_identity(d["id"], identity_status="conflict")
                continue

            if matching_devs:
                dev = matching_devs[0]
                dev_id = dev["id"]
                changes = []

                # Detect Renamed Device
                if dev["name"] != n_name:
                    database.update_device(
                        device_id=dev_id,
                        name=n_name,
                        ip_address=dev["ip_address"],
                        device_type=auth_device_type,
                        description=dev.get("description", ""),
                        is_monitored=dev.get("is_monitored", 1)
                    )
                    self.log_event("rename", f"Device renamed: '{dev['name']}' -> '{n_name}' (UUID: {n_id[:8]})")
                    changes.append(f"Name updated: {dev['name']} -> {n_name}")

                # Update Capabilities and Identity only if changed to avoid redundant DB writes
                if (
                    dev.get("identity_status") != "verified"
                    or dev.get("gns3_project_id") != proj_id
                    or dev.get("capabilities") != auth_capabilities
                    or dev.get("power_state") != n_status
                ):
                    database.update_device_identity(
                        device_id=dev_id,
                        identity_status="verified",
                        gns3_project_id=proj_id,
                        capabilities=auth_capabilities,
                        power_state=n_status
                    )

                # Detect Power State change
                if dev.get("power_state") != n_status:
                    self.log_event("power", f"'{n_name}' power changed to {n_status} in GNS3")
                    changes.append(f"Power: {dev.get('power_state')} -> {n_status}")

                # Sync Console Port
                if console_port:
                    conn_cfg = database.get_device_connection(dev_id)
                    if conn_cfg and conn_cfg.get("port") != console_port:
                        database.upsert_device_connection(
                            device_id=dev_id,
                            connection_type="none" if auth_platform == "unmanaged" else "console",
                            platform=auth_platform,
                            host="127.0.0.1",
                            port=console_port,
                            username=conn_cfg.get("username", ""),
                            password=conn_cfg.get("password", ""),
                            enable_password=conn_cfg.get("enable_password", ""),
                            timeout_seconds=conn_cfg.get("timeout_seconds", 8)
                        )
                        changes.append(f"Console port: {conn_cfg.get('port')} -> {console_port}")

                # Sync IP if updated in VPCS or Cisco startup configuration
                discovered_ip = None
                if auth_platform == "vpcs":
                    discovered_ip = self._read_vpcs_startup_ip(n_id)
                elif "cisco" in auth_platform or "ios" in auth_platform or "router" in auth_device_type.lower() or "switch" in auth_device_type.lower():
                    discovered_ip = self._read_cisco_startup_ip(n_id)

                if discovered_ip and discovered_ip != dev["ip_address"]:
                    ip_owner = database.get_device_by_ip(discovered_ip)
                    if not ip_owner or ip_owner["id"] == dev_id:
                        database.update_device(
                            device_id=dev_id,
                            name=n_name,
                            ip_address=discovered_ip,
                            device_type=auth_device_type,
                            description=dev.get("description", ""),
                            is_monitored=dev.get("is_monitored", 1)
                        )
                        self.log_event("ip_change", f"IP updated for '{n_name}': {dev['ip_address']} -> {discovered_ip}")
                        changes.append(f"IP: {dev['ip_address']} -> {discovered_ip}")

                if changes:
                    sync_report["updated"].append({"id": dev_id, "name": n_name, "changes": changes})
                else:
                    sync_report["unchanged"].append({"id": dev_id, "name": n_name, "node_id": n_id})

            else:
                # Node added in GNS3! Register in database safely
                discovered_ip = None
                if auth_platform == "vpcs":
                    discovered_ip = self._read_vpcs_startup_ip(n_id)
                elif "cisco" in auth_platform or "ios" in auth_platform or "router" in auth_device_type.lower() or "switch" in auth_device_type.lower():
                    discovered_ip = self._read_cisco_startup_ip(n_id)

                ip_addr = discovered_ip or f"Unassigned-{n_name}"

                new_id = database.create_device(
                    name=n_name,
                    ip_address=ip_addr,
                    device_type=auth_device_type,
                    description=profile.get("description", f"Auto-synced from GNS3 ({n.get('node_type')})"),
                    is_monitored=1,
                    gns3_node_id=n_id,
                    power_state=n_status,
                    gns3_project_id=proj_id,
                    capabilities=auth_capabilities,
                    identity_status="verified"
                )

                if console_port:
                    database.upsert_device_connection(
                        device_id=new_id,
                        connection_type="none" if auth_platform == "unmanaged" else "console",
                        platform=auth_platform,
                        host="127.0.0.1",
                        port=console_port,
                        username="",
                        password="",
                        enable_password="",
                        timeout_seconds=8
                    )

                self.log_event("add", f"Discovered new node '{n_name}' ({auth_device_type}, UUID: {n_id[:8]})")
                sync_report["added"].append({"id": new_id, "name": n_name, "node_id": n_id, "type": auth_device_type})

        # 2. Check for Nodes removed in GNS3 GUI (Safe Non-Destructive Handling)
        for dev in db_devices:
            dev_gns3_id = dev.get("gns3_node_id")
            if dev_gns3_id and dev_gns3_id not in gns3_node_ids:
                # Mark as removed in GNS3 WITHOUT deleting historical records
                if dev.get("identity_status") != "deleted_in_gns3":
                    database.update_device_identity(
                        device_id=dev["id"],
                        identity_status="deleted_in_gns3",
                        power_state="stopped"
                    )
                    database.update_device(
                        device_id=dev["id"],
                        name=dev["name"],
                        ip_address=dev["ip_address"],
                        device_type=dev.get("device_type", "Router"),
                        description=dev.get("description", ""),
                        is_monitored=0
                    )
                    database.update_device_status(
                        device_id=dev["id"],
                        status="offline",
                        last_check=datetime.now().isoformat(),
                        response_time_ms=None,
                        consecutive_failures=dev.get("consecutive_failures", 0)
                    )
                    # Close alerts that belonged to a project no longer monitored.
                    for incident in database.get_active_faults():
                        if incident.get("device_id") == dev["id"]:
                            database.resolve_fault_incident(
                                incident["id"],
                                recovery_note="Device removed from the monitored GNS3 project"
                            )
                    self.log_event("remove", f"Device '{dev['name']}' removed in GNS3 (marked deleted_in_gns3; historical data preserved)")
                    sync_report["deleted_in_gns3"].append({"id": dev["id"], "name": dev["name"], "node_id": dev_gns3_id})

        # 3. Reconcile Links GNS3 -> DB
        all_updated_devices = database.get_all_devices()
        gns3_to_db_id = {d["gns3_node_id"]: d["id"] for d in all_updated_devices if d.get("gns3_node_id")}

        # 3. Synchronize links from GNS3 while preserving removed cables as visible faults.
        existing_db_links = database.get_all_topology_links()
        existing_by_pair: Dict[tuple, Dict[str, Any]] = {}
        for el in existing_db_links:
            pair = tuple(sorted([el["source_device_id"], el["target_device_id"]]))
            existing_by_pair[pair] = el

        gns3_active_pairs = set()
        link_status_by_pair = {
            (row.get("source_device_id"), row.get("target_device_id")): row
            for row in database.get_all_link_statuses()
        }

        for l in gns3_links:
            s_node_id = l.get("source_node_id")
            t_node_id = l.get("target_node_id")
            link_id = l.get("link_id")

            d1_id = gns3_to_db_id.get(s_node_id)
            d2_id = gns3_to_db_id.get(t_node_id)

            if d1_id and d2_id and d1_id != d2_id:
                pair = tuple(sorted([d1_id, d2_id]))
                gns3_active_pairs.add(pair)

                s_lbl = (l.get("source_label") or "").strip()
                t_lbl = (l.get("target_label") or "").strip()
                link_lbl = f"{s_lbl} <-> {t_lbl}".strip(" <->") or "GNS3 Synced Link"

                # Match create_topology_link's canonical endpoint ordering (min_id -> max_id)
                if d1_id < d2_id:
                    norm_s_lbl, norm_t_lbl = s_lbl, t_lbl
                else:
                    norm_s_lbl, norm_t_lbl = t_lbl, s_lbl

                existing = existing_by_pair.get(pair)
                needs_upsert = False
                if not existing:
                    needs_upsert = True
                else:
                    ex_s_lbl = (existing.get("source_port_label") or "").strip()
                    ex_t_lbl = (existing.get("target_port_label") or "").strip()
                    if (
                        existing.get("link_type") != "gns3"
                        or existing.get("is_manual", 1) != 0
                        or (link_id and existing.get("gns3_link_id") != link_id)
                        or (norm_s_lbl and ex_s_lbl != norm_s_lbl)
                        or (norm_t_lbl and ex_t_lbl != norm_t_lbl)
                    ):
                        needs_upsert = True

                if needs_upsert:
                    database.create_topology_link(
                        source_id=d1_id,
                        target_id=d2_id,
                        link_type="gns3",
                        label=link_lbl,
                        gns3_link_id=link_id,
                        source_port_label=s_lbl,
                        target_port_label=t_lbl,
                        is_manual=0
                    )
                    self.log_event("link", f"Synced link between #{d1_id} [{s_lbl}] and #{d2_id} [{t_lbl}]")

                active_link = existing_by_pair.get(pair)
                link_status = link_status_by_pair.get(pair)
                if active_link and (active_link.get("link_type") == "gns3" or active_link.get("gns3_link_id")) and link_status and str(link_status.get("failure_reason") or "").startswith("GNS3 cable was removed"):
                    self._set_gns3_cable_state(active_link, is_connected=True)
                    self.log_event("link_recovered", f"GNS3 cable restored between #{d1_id} and #{d2_id}")

        # Keep expected links that disappeared in GNS3 so the dashboard can show the
        # red failed cable and its incident. A missing node/project is not a cable fault.
        endpoint_ids = {
            db_by_gns3_id[node_id][0].get("id")
            for node_id in gns3_node_ids
            if db_by_gns3_id.get(node_id)
        }
        for el in existing_db_links:
            is_gns3_link = el.get("link_type") == "gns3" or bool(el.get("gns3_link_id")) or not el.get("is_manual")
            if not is_gns3_link:
                continue
            pair = tuple(sorted([el["source_device_id"], el["target_device_id"]]))
            if pair not in gns3_active_pairs and el["source_device_id"] in endpoint_ids and el["target_device_id"] in endpoint_ids:
                old_status = link_status_by_pair.get(pair) or {}
                if not str(old_status.get("failure_reason") or "").startswith("GNS3 cable was removed"):
                    self._set_gns3_cable_state(el, is_connected=False)
                    self.log_event("link_down", f"GNS3 cable removed between #{el['source_device_id']} and #{el['target_device_id']}")

        self.last_sync_report = sync_report
        return sync_report

# Global singleton
sync_manager = GNS3SyncManager()
