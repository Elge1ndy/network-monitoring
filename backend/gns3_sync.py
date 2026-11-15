import os
import re
import time
import threading
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import database
from gns3_client import GNS3Client

log = logging.getLogger(__name__)

class GNS3SyncManager:
    """
    Manages continuous bidirectional synchronization between NetFault DB and GNS3.
    Detects changes made in GNS3 GUI and reflects them in the local DB and UI.
    """

    def __init__(self):
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self.sync_version = 1
        self.last_sync_time: Optional[str] = None
        self.recent_events: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self.is_connected = False
        self.current_project_id: Optional[str] = None
        self.current_project_name: str = "NetFault_Enterprise_Network"

    def _get_client(self) -> GNS3Client:
        url = database.get_setting("gns3_url", "http://127.0.0.1:3080")
        user = database.get_setting("gns3_username", "admin")
        pwd = database.get_setting("gns3_password", "admin")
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
            "recent_events": self.recent_events[:10]
        }

    def _read_vpcs_startup_ip(self, node_id: str) -> Optional[str]:
        """Read the IP address configured in the node's startup.vpc file."""
        if not node_id:
            return None
        user_home = os.path.expanduser("~")
        startup_file = os.path.join(user_home, "GNS3", "projects", self.current_project_name, "project-files", "vpcs", node_id, "startup.vpc")
        if not os.path.exists(startup_file):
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

    def push_ip_to_gns3(self, device_id: int, new_name: str, new_ip: str) -> Dict[str, Any]:
        """
        Synchronizes device name and IP address changes from DB/Web Program to GNS3:
        1. Updates startup.vpc file in the local user GNS3 project and the repo project.
        2. If node is running in GNS3, connects to its console socket and sends:
           'ip <new_ip>/24 <gateway>' followed by 'save'.
        3. Updates GNS3 server node name if changed.
        """
        device = database.get_device_by_id(device_id)
        if not device:
            return {"success": False, "message": "Device not found in DB"}

        gns3_node_id = device.get("gns3_node_id")
        client = self._get_client()
        proj_id = self.current_project_id or database.get_setting("gns3_selected_project_id", "")
        
        # Determine gateway
        prefix = new_ip.rsplit(".", 1)[0]
        gw = f"{prefix}.1"
        is_router = new_name.lower().startswith("r") or new_ip.endswith(".1") or device.get("device_type") == "Router"
        
        if is_router or new_ip == gw:
            vpc_script = f"set pcname {new_name}\nip {new_ip}/24\n"
            live_cmd = f"ip {new_ip}/24"
        else:
            vpc_script = f"set pcname {new_name}\nip {new_ip}/24 {gw}\n"
            live_cmd = f"ip {new_ip}/24 {gw}"

        # 1. Update startup.vpc files on disk (both user project dir and bundled repo dir)
        user_home = os.path.expanduser("~")
        target_dirs = [
            os.path.join(user_home, "GNS3", "projects", self.current_project_name, "project-files", "vpcs"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gns3_project", self.current_project_name, "project-files", "vpcs")
        ]

        file_updated = False
        if gns3_node_id:
            for td in target_dirs:
                node_vpcs_dir = os.path.join(td, gns3_node_id)
                if os.path.exists(node_vpcs_dir):
                    startup_path = os.path.join(node_vpcs_dir, "startup.vpc")
                    try:
                        with open(startup_path, "w", encoding="utf-8") as f:
                            f.write(vpc_script)
                        file_updated = True
                    except Exception as e:
                        log.warning(f"Failed to write startup.vpc at {startup_path}: {e}")

        # If not matched by gns3_node_id, search by matching name inside startup.vpc
        if not file_updated:
            for td in target_dirs:
                if not os.path.exists(td):
                    continue
                for sub in os.listdir(td):
                    sub_path = os.path.join(td, sub, "startup.vpc")
                    if os.path.exists(sub_path):
                        try:
                            with open(sub_path, "r", encoding="utf-8") as rf:
                                content = rf.read()
                            if f"set pcname {device['name']}" in content or f"set pcname {new_name}" in content:
                                with open(sub_path, "w", encoding="utf-8") as wf:
                                    wf.write(vpc_script)
                                file_updated = True
                        except Exception:
                            pass

        # 2. If node is running in GNS3, send live command to its console
        live_updated = False
        conn_cfg = database.get_device_connection(device_id)
        console_port = conn_cfg.get("port") if conn_cfg else None

        if (not console_port or console_port == 5000) and proj_id and gns3_node_id:
            try:
                node_data = client.get_node(proj_id, gns3_node_id)
                if node_data and node_data.get("console"):
                    console_port = node_data["console"]
            except Exception:
                pass

        if console_port:
            try:
                from cli_manager import cli_manager
                cli_manager.execute_command(device_id, live_cmd)
                cli_manager.execute_command(device_id, "save")
                live_updated = True
            except Exception as e:
                log.warning(f"Could not update live VPCS console for {new_name}: {e}")

        # 3. Update GNS3 node name via API if changed
        if proj_id and gns3_node_id and new_name != device["name"]:
            try:
                client.update_node(proj_id, gns3_node_id, name=new_name)
            except Exception:
                pass

        self.log_event("ip_sync", f"Synced '{new_name}' IP to {new_ip} in GNS3 (startup={file_updated}, live={live_updated})")
        return {
            "success": True,
            "startup_file_updated": file_updated,
            "live_console_updated": live_updated,
            "command": live_cmd
        }

    def start(self):
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._sync_loop, daemon=True, name="GNS3SyncWorker")
        self._thread.start()
        log.info("GNS3 Live Sync Service started.")

    def stop(self):
        self.running = False
        if self._thread:
            self._thread.join(timeout=3.0)
        log.info("GNS3 Live Sync Service stopped.")

    def _sync_loop(self):
        while self.running:
            try:
                auto_sync = database.get_setting("gns3_auto_sync", "true").lower() == "true"
                if auto_sync:
                    self.reconcile()
            except Exception as e:
                log.debug(f"Sync iteration error: {e}")
            time.sleep(2.5)

    def reconcile(self):
        client = self._get_client()
        # Find active project ID
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if not proj_id:
            projects = client.get_projects()
            if projects:
                proj_id = projects[0]["project_id"]
                database.update_settings({"gns3_selected_project_id": proj_id})

        if not proj_id:
            self.is_connected = False
            return

        self.current_project_id = proj_id

        # Fetch nodes and links from GNS3
        try:
            gns3_nodes = client.get_nodes(proj_id)
            gns3_links = client.get_links(proj_id)
            self.is_connected = True
        except Exception:
            self.is_connected = False
            return

        self.last_sync_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db_devices = database.get_all_devices()
        db_by_gns3_id = {d["gns3_node_id"]: d for d in db_devices if d.get("gns3_node_id")}
        db_by_name = {d["name"].lower(): d for d in db_devices}
        gns3_node_ids = set()

        # 1. Reconcile GNS3 Nodes -> DB Devices
        for idx, n in enumerate(gns3_nodes, start=1):
            n_id = n["node_id"]
            gns3_node_ids.add(n_id)
            n_name = n["name"]
            n_status = n.get("status", "stopped")
            sug_type = n.get("suggested_type", "PC")

            # Check if device already exists in DB
            dev = db_by_gns3_id.get(n_id) or db_by_name.get(n_name.lower())

            if dev:
                # Update gns3_node_id if not set
                if not dev.get("gns3_node_id"):
                    database.update_device_gns3_node_id(dev["id"], n_id)
                # Update power state if changed in GNS3 GUI
                if dev.get("power_state") != n_status:
                    database.update_device_power_state(dev["id"], n_status)
                    self.log_event("power", f"'{n_name}' power changed to {n_status} in GNS3")
                # Auto-sync console port for console connections
                if n.get("console"):
                    conn_cfg = database.get_device_connection(dev["id"])
                    if conn_cfg and conn_cfg.get("connection_type") == "console" and conn_cfg.get("port") != n["console"]:
                        database.upsert_device_connection(
                            device_id=dev["id"],
                            connection_type="console",
                            platform=conn_cfg.get("platform", "vpcs" if "vpcs" in sug_type.lower() or dev["device_type"] in ["PC", "Router"] else "cisco_ios"),
                            host="127.0.0.1",
                            port=n["console"],
                            username=conn_cfg.get("username", ""),
                            password=conn_cfg.get("password", ""),
                            enable_password=conn_cfg.get("enable_password", ""),
                            timeout_seconds=conn_cfg.get("timeout_seconds", 8)
                        )

                # Auto-sync IP address if updated inside GNS3 startup.vpc
                vpcs_ip = self._read_vpcs_startup_ip(n_id)
                if vpcs_ip and vpcs_ip != dev["ip_address"]:
                    ip_owner = database.get_device_by_ip(vpcs_ip)
                    if not ip_owner or ip_owner["id"] == dev["id"]:
                        database.update_device(
                            device_id=dev["id"],
                            name=dev["name"],
                            ip_address=vpcs_ip,
                            device_type=dev["device_type"],
                            description=dev.get("description", ""),
                            is_monitored=dev.get("is_monitored", 1)
                        )
                        self.log_event("ip_change", f"Detected IP update in GNS3 for '{dev['name']}': {dev['ip_address']} -> {vpcs_ip}")
            else:
                # Node was added in GNS3 GUI! Create it in our DB
                # Generate clean unique IP
                existing_ips = {d["ip_address"] for d in database.get_all_devices()}
                ip_suffix = 30 + idx
                ip_addr = f"192.168.10.{ip_suffix}"
                while ip_addr in existing_ips:
                    ip_suffix += 1
                    ip_addr = f"192.168.10.{ip_suffix}"

                new_id = database.create_device(
                    name=n_name,
                    ip_address=ip_addr,
                    device_type=sug_type,
                    description=f"Auto-synced from GNS3 ({n.get('node_type')})",
                    is_monitored=1,
                    gns3_node_id=n_id,
                    power_state=n_status
                )
                self.log_event("add", f"Added new device '{n_name}' ({ip_addr}) from GNS3 GUI")

        # 2. Check for nodes deleted in GNS3 GUI
        for dev in db_devices:
            dev_gns3_id = dev.get("gns3_node_id")
            if dev_gns3_id and dev_gns3_id not in gns3_node_ids:
                # Node deleted in GNS3! Delete it in DB
                database.delete_device(dev["id"])
                self.log_event("delete", f"Removed device '{dev['name']}' (deleted in GNS3 GUI)")

        # 3. Reconcile Links GNS3 -> DB
        all_updated_devices = database.get_all_devices()
        gns3_to_db_id = {d["gns3_node_id"]: d["id"] for d in all_updated_devices if d.get("gns3_node_id")}
        name_to_db_id = {d["name"].lower(): d["id"] for d in all_updated_devices}
        node_id_to_name = {n["node_id"]: n["name"] for n in gns3_nodes}

        existing_db_links = database.get_all_topology_links()
        existing_link_pairs = set()
        for el in existing_db_links:
            s, t = sorted([el["source_device_id"], el["target_device_id"]])
            existing_link_pairs.add((s, t))

        for l in gns3_links:
            s_node_id = l.get("source_node_id")
            t_node_id = l.get("target_node_id")
            link_id = l.get("link_id")

            d1_id = gns3_to_db_id.get(s_node_id) or name_to_db_id.get((node_id_to_name.get(s_node_id) or "").lower())
            d2_id = gns3_to_db_id.get(t_node_id) or name_to_db_id.get((node_id_to_name.get(t_node_id) or "").lower())

            if d1_id and d2_id and d1_id != d2_id:
                pair = tuple(sorted([d1_id, d2_id]))
                if pair not in existing_link_pairs:
                    database.create_topology_link(
                        source_id=d1_id,
                        target_id=d2_id,
                        link_type="gns3",
                        label="GNS3 Synced Link",
                        gns3_link_id=link_id
                    )
                    existing_link_pairs.add(pair)
                    self.log_event("link", f"Added topology link between device #{d1_id} and #{d2_id} from GNS3")

# Global singleton
sync_manager = GNS3SyncManager()
