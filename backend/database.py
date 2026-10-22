import sqlite3
import os
from datetime import datetime
from typing import Dict, Any, List, Optional

# Database file location (stored in the backend directory)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "network_monitoring.db")

def get_db_connection() -> sqlite3.Connection:
    """Create and return a configured SQLite connection with row access by column name."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn

def init_db():
    """Initialize database tables and default configuration."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. Devices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                ip_address TEXT NOT NULL UNIQUE,
                device_type TEXT NOT NULL,
                description TEXT DEFAULT '',
                is_monitored INTEGER DEFAULT 1,
                status TEXT DEFAULT 'unknown',
                last_check_time TEXT,
                last_response_time_ms REAL,
                consecutive_failures INTEGER DEFAULT 0,
                gns3_node_id TEXT,
                power_state TEXT DEFAULT 'stopped',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # 2. Monitoring Results table (individual ping probe history)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL,
                response_time_ms REAL,
                packet_loss_pct REAL DEFAULT 0.0,
                raw_output TEXT,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            );
        """)

        # 3. Fault Incidents table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fault_incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                device_name TEXT NOT NULL,
                ip_address TEXT NOT NULL,
                fault_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                start_time TEXT NOT NULL,
                recovery_time TEXT,
                duration_seconds REAL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            );
        """)

        # 4. Settings table (key-value)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # 5. Topology Links table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS topology_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_device_id INTEGER NOT NULL,
                target_device_id INTEGER NOT NULL,
                link_type TEXT DEFAULT 'manual',
                label TEXT DEFAULT '',
                gns3_link_id TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (source_device_id) REFERENCES devices(id) ON DELETE CASCADE,
                FOREIGN KEY (target_device_id) REFERENCES devices(id) ON DELETE CASCADE,
                UNIQUE(source_device_id, target_device_id)
            );
        """)

        # Migration: dynamically ensure new columns exist for live syncing
        cursor.execute("PRAGMA table_info(devices);")
        existing_dev_cols = [row["name"] for row in cursor.fetchall()]
        if "gns3_node_id" not in existing_dev_cols:
            cursor.execute("ALTER TABLE devices ADD COLUMN gns3_node_id TEXT;")
        if "power_state" not in existing_dev_cols:
            cursor.execute("ALTER TABLE devices ADD COLUMN power_state TEXT DEFAULT 'stopped';")

        cursor.execute("PRAGMA table_info(topology_links);")
        existing_link_cols = [row["name"] for row in cursor.fetchall()]
        if "gns3_link_id" not in existing_link_cols:
            cursor.execute("ALTER TABLE topology_links ADD COLUMN gns3_link_id TEXT;")

        # Insert default settings if not already present
        default_settings = {
            "ping_interval_seconds": "30",
            "failure_threshold": "2",
            "ping_timeout_ms": "1000",
            "high_latency_threshold_ms": "150",
            "gns3_url": "http://127.0.0.1:3080",
            "gns3_username": "admin",
            "gns3_password": "admin",
            "gns3_selected_project_id": "b5aefe51-b753-4e6b-afc7-d0507270e8b3",
            "gns3_auto_sync": "true",
            "monitoring_enabled": "true"
        }

        for key, value in default_settings.items():
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?);", (key, value))

        conn.commit()


# ==========================================
# SETTINGS HELPERS
# ==========================================

def get_all_settings() -> Dict[str, str]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM settings;")
        return {row["key"]: row["value"] for row in cursor.fetchall()}

def get_setting(key: str, default: str = "") -> str:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?;", (key,))
        row = cursor.fetchone()
        return row["value"] if row else default

def update_settings(settings_dict: Dict[str, str]):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        for key, value in settings_dict.items():
            cursor.execute("""
                INSERT INTO settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value;
            """, (key, str(value)))
        conn.commit()


# ==========================================
# DEVICE HELPERS
# ==========================================

def get_all_devices() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices ORDER BY name ASC;")
        return [dict(row) for row in cursor.fetchall()]

def get_device_by_id(device_id: int) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE id = ?;", (device_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_device_by_ip(ip_address: str) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE ip_address = ?;", (ip_address.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None

def create_device(name: str, ip_address: str, device_type: str, description: str = "", is_monitored: int = 1, gns3_node_id: Optional[str] = None, power_state: str = "stopped") -> int:
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO devices (name, ip_address, device_type, description, is_monitored, status, consecutive_failures, gns3_node_id, power_state, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'unknown', 0, ?, ?, ?, ?);
        """, (name.strip(), ip_address.strip(), device_type.strip(), description.strip(), is_monitored, gns3_node_id, power_state, now, now))
        conn.commit()
        return cursor.lastrowid

def get_device_by_gns3_node_id(gns3_node_id: str) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE gns3_node_id = ?;", (gns3_node_id.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None

def update_device_power_state(device_id: int, power_state: str):
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE devices
            SET power_state = ?, updated_at = ?
            WHERE id = ?;
        """, (power_state, now, device_id))
        conn.commit()

def update_device_gns3_node_id(device_id: int, gns3_node_id: str):
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE devices
            SET gns3_node_id = ?, updated_at = ?
            WHERE id = ?;
        """, (gns3_node_id, now, device_id))
        conn.commit()

def delete_device_by_gns3_node_id(gns3_node_id: str):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM devices WHERE gns3_node_id = ?;", (gns3_node_id.strip(),))
        conn.commit()

def update_device(device_id: int, name: str, ip_address: str, device_type: str, description: str = "", is_monitored: int = 1):
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE devices
            SET name = ?, ip_address = ?, device_type = ?, description = ?, is_monitored = ?, updated_at = ?
            WHERE id = ?;
        """, (name.strip(), ip_address.strip(), device_type.strip(), description.strip(), is_monitored, now, device_id))
        conn.commit()

def update_device_status(device_id: int, status: str, last_check: str, response_time_ms: Optional[float], consecutive_failures: int):
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE devices
            SET status = ?, last_check_time = ?, last_response_time_ms = ?, consecutive_failures = ?, updated_at = ?
            WHERE id = ?;
        """, (status, last_check, response_time_ms, consecutive_failures, now, device_id))
        conn.commit()

def delete_device(device_id: int):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM devices WHERE id = ?;", (device_id,))
        conn.commit()


# ==========================================
# MONITORING RESULTS HELPERS
# ==========================================

def record_monitoring_result(device_id: int, status: str, response_time_ms: Optional[float], packet_loss_pct: float, raw_output: str):
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO monitoring_results (device_id, timestamp, status, response_time_ms, packet_loss_pct, raw_output)
            VALUES (?, ?, ?, ?, ?, ?);
        """, (device_id, now, status, response_time_ms, packet_loss_pct, raw_output))
        
        # Keep table trimmed to last 500 records per device to prevent unlimited disk growth
        cursor.execute("""
            DELETE FROM monitoring_results
            WHERE id NOT IN (
                SELECT id FROM monitoring_results WHERE device_id = ? ORDER BY id DESC LIMIT 500
            ) AND device_id = ?;
        """, (device_id, device_id))
        
        conn.commit()

def get_recent_results_for_device(device_id: int, limit: int = 15) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM monitoring_results
            WHERE device_id = ?
            ORDER BY id DESC
            LIMIT ?;
        """, (device_id, limit))
        return [dict(row) for row in cursor.fetchall()]

def get_recent_latencies_summary(limit_per_device: int = 10) -> List[Dict[str, Any]]:
    """Retrieve recent latency data for graphing."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT d.id AS device_id, d.name AS device_name, mr.timestamp, mr.response_time_ms, mr.status
            FROM monitoring_results mr
            JOIN devices d ON mr.device_id = d.id
            ORDER BY mr.id DESC
            LIMIT 100;
        """)
        return [dict(row) for row in cursor.fetchall()]


# ==========================================
# FAULT INCIDENT HELPERS
# ==========================================

def create_fault_incident(device_id: int, device_name: str, ip_address: str, fault_type: str, severity: str, description: str) -> int:
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO fault_incidents (device_id, device_name, ip_address, fault_type, severity, start_time, description, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'active');
        """, (device_id, device_name, ip_address, fault_type, severity, now, description))
        conn.commit()
        return cursor.lastrowid

def get_active_incident(device_id: int, fault_type: str) -> Optional[Dict[str, Any]]:
    """Find any open (unresolved) incident of this type for this device."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM fault_incidents
            WHERE device_id = ? AND fault_type = ? AND status = 'active'
            ORDER BY id DESC LIMIT 1;
        """, (device_id, fault_type))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_active_faults() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM fault_incidents
            WHERE status = 'active'
            ORDER BY id DESC;
        """)
        return [dict(row) for row in cursor.fetchall()]

def resolve_fault_incident(incident_id: int, recovery_note: str = ""):
    now_dt = datetime.now()
    now_iso = now_dt.isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT start_time FROM fault_incidents WHERE id = ?;", (incident_id,))
        row = cursor.fetchone()
        duration_sec = 0.0
        if row and row["start_time"]:
            try:
                start_dt = datetime.fromisoformat(row["start_time"])
                duration_sec = round((now_dt - start_dt).total_seconds(), 1)
            except Exception:
                duration_sec = 0.0

        cursor.execute("""
            UPDATE fault_incidents
            SET status = 'resolved', recovery_time = ?, duration_seconds = ?
            WHERE id = ?;
        """, (now_iso, duration_sec, incident_id))
        conn.commit()

def resolve_active_incidents_for_device(device_id: int, fault_type: Optional[str] = None):
    """Resolve all active incidents (or of specific type) for a device when it recovers."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if fault_type:
            cursor.execute("SELECT id FROM fault_incidents WHERE device_id = ? AND fault_type = ? AND status = 'active';", (device_id, fault_type))
        else:
            cursor.execute("SELECT id FROM fault_incidents WHERE device_id = ? AND status = 'active';", (device_id,))
        active_ids = [row["id"] for row in cursor.fetchall()]

    for incident_id in active_ids:
        resolve_fault_incident(incident_id)

def get_fault_history(device_id: Optional[int] = None, fault_type: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM fault_incidents WHERE 1=1"
        params: List[Any] = []

        if device_id:
            query += " AND device_id = ?"
            params.append(device_id)
        if fault_type and fault_type != "all":
            query += " AND fault_type = ?"
            params.append(fault_type)
        if status and status != "all":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY id DESC;"
        cursor.execute(query, tuple(params))
        return [dict(row) for row in cursor.fetchall()]


# ==========================================
# TOPOLOGY LINKS HELPERS
# ==========================================

def get_all_topology_links() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tl.id, tl.source_device_id, tl.target_device_id, tl.link_type, tl.label, tl.gns3_link_id, tl.created_at,
                   d1.name AS source_name, d1.ip_address AS source_ip, d1.status AS source_status, d1.power_state AS source_power,
                   d2.name AS target_name, d2.ip_address AS target_ip, d2.status AS target_status, d2.power_state AS target_power
            FROM topology_links tl
            JOIN devices d1 ON tl.source_device_id = d1.id
            JOIN devices d2 ON tl.target_device_id = d2.id
            ORDER BY tl.id ASC;
        """)
        return [dict(row) for row in cursor.fetchall()]

def create_topology_link(source_id: int, target_id: int, link_type: str = "manual", label: str = "", gns3_link_id: Optional[str] = None) -> int:
    if source_id == target_id:
        raise ValueError("Cannot link a device to itself.")
    # Standardize order to avoid duplicate undirected links (A-B and B-A)
    s_id, t_id = (source_id, target_id) if source_id < target_id else (target_id, source_id)
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO topology_links (source_device_id, target_device_id, link_type, label, gns3_link_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?);
        """, (s_id, t_id, link_type, label, gns3_link_id, now))
        conn.commit()
        return cursor.lastrowid

def delete_topology_link(link_id: int):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM topology_links WHERE id = ?;", (link_id,))
        conn.commit()

def delete_topology_link_by_gns3_id(gns3_link_id: str):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM topology_links WHERE gns3_link_id = ?;", (gns3_link_id.strip(),))
        conn.commit()
