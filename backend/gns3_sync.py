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
