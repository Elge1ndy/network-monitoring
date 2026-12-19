"""
Direct GNS3 Integration Service (gns3_service.py)
High-speed GNS3 integration with:
- Persistent httpx.AsyncClient Connection Pooling
- Parallel asyncio.gather topology & batch power operations
- In-memory TTL cache (<10ms repeated reads)
- AI-Driven Adaptive Polling powered by scikit-learn (ml_engine.py)
- Direct Cisco IOS / VPCS configuration push via Console
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

import httpx

import database
from gns3_client import GNS3Client
from cli_manager import cli_manager
from ml_engine import ml_engine

logger = logging.getLogger("gns3_service")


class GNS3Service:
    """High-speed GNS3 topology pull, lifecycle control, adaptive ML polling, and console config push."""

    def __init__(self, cache_ttl_seconds: float = 5.0):
        self.cache_ttl_seconds = cache_ttl_seconds
        self._topology_cache: Optional[Dict[str, Any]] = None
        self._topology_cache_ts: float = 0.0
        self._async_client: Optional[httpx.AsyncClient] = None
        self._last_polled_at: Dict[int, float] = {}

    def _get_settings(self) -> Dict[str, str]:
        settings = database.get_all_settings()
        return {
            "base_url": settings.get("gns3_url", "http://127.0.0.1:3080").rstrip("/"),
            "username": settings.get("gns3_username", "admin"),
            "password": settings.get("gns3_password", "admin"),
        }

    def _get_client(self) -> GNS3Client:
        cfg = self._get_settings()
        return GNS3Client(
            base_url=cfg["base_url"],
            username=cfg["username"],
            password=cfg["password"],
        )

    def _get_async_client(self) -> httpx.AsyncClient:
        cfg = self._get_settings()
        if self._async_client is None or self._async_client.is_closed:
            self._async_client = httpx.AsyncClient(
                base_url=cfg["base_url"],
                auth=(cfg["username"], cfg["password"]) if cfg["username"] else None,
                timeout=httpx.Timeout(6.0, connect=2.5),
                limits=httpx.Limits(max_connections=30, max_keepalive_connections=15),
            )
        return self._async_client

    def invalidate_cache(self) -> None:
        self._topology_cache = None
        self._topology_cache_ts = 0.0

    def _resolve_project_id(self, client: GNS3Client, project_id: Optional[str] = None) -> Optional[str]:
        if project_id:
            return project_id
        proj_id = database.get_setting("gns3_selected_project_id", "")
        if proj_id:
            return proj_id
        projects = client.get_projects()
        if projects:
            return projects[0].get("project_id")
        return None

    async def pull_topology_fast(self, project_id: Optional[str] = None, force_refresh: bool = False) -> Dict[str, Any]:
        """
        High-speed parallel topology pull using connection pooling + asyncio.gather + RAM TTL cache.
        Returns cached topology in <5ms when fresh; otherwise fetches nodes & links concurrently.
        """
        now = time.monotonic()
        if (
            not force_refresh
            and self._topology_cache is not None
            and (now - self._topology_cache_ts) < self.cache_ttl_seconds
            and (not project_id or self._topology_cache.get("project_id") == project_id)
        ):
            cached = dict(self._topology_cache)
            cached["cache_hit"] = True
            cached["cache_age_ms"] = round((now - self._topology_cache_ts) * 1000, 1)
            return cached

        t0 = time.perf_counter()
        proj_id = project_id or database.get_setting("gns3_selected_project_id", "")
        client = self._get_async_client()

        try:
            if not proj_id:
                proj_resp = await client.get("/v2/projects")
                proj_resp.raise_for_status()
                projects = proj_resp.json()
                if not projects:
                    return {"success": False, "connected": True, "error": "No GNS3 project found."}
                proj_id = projects[0].get("project_id")

            # Fetch nodes and links in parallel over pooled HTTP connections
            nodes_req = client.get(f"/v2/projects/{proj_id}/nodes")
            links_req = client.get(f"/v2/projects/{proj_id}/links")
            nodes_resp, links_resp = await asyncio.gather(nodes_req, links_req)
            nodes_resp.raise_for_status()
            links_resp.raise_for_status()

            nodes = nodes_resp.json()
            links = links_resp.json()
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

            result = {
                "success": True,
                "connected": True,
                "project_id": proj_id,
                "nodes_count": len(nodes),
                "links_count": len(links),
                "nodes": nodes,
                "links": links,
                "cache_hit": False,
                "fetch_ms": elapsed_ms,
                "timestamp": datetime.now().isoformat(),
            }
            self._topology_cache = result
            self._topology_cache_ts = time.monotonic()
            return result
        except Exception as exc:
            logger.warning("Fast GNS3 pull failed: %s", exc)
            return {
                "success": False,
                "connected": False,
                "error": str(exc),
                "fetch_ms": round((time.perf_counter() - t0) * 1000, 1),
            }

    def pull_topology(self, project_id: Optional[str] = None) -> Dict[str, Any]:
        """Synchronous topology pull (kept for backward compatibility)."""
        client = self._get_client()
        conn = client.test_connection()
        if not conn.get("connected"):
            return {"success": False, "connected": False, "error": conn.get("message", "GNS3 server unreachable")}

        proj_id = self._resolve_project_id(client, project_id)
        if not proj_id:
            return {"success": False, "connected": True, "error": "No GNS3 project found."}

        nodes = client.get_nodes(proj_id)
        links = client.get_links(proj_id)
        return {
            "success": True,
            "connected": True,
            "project_id": proj_id,
            "nodes_count": len(nodes),
            "links_count": len(links),
            "nodes": nodes,
            "links": links,
            "timestamp": datetime.now().isoformat(),
        }

    def compute_adaptive_polling_plan(self) -> Dict[str, Any]:
        """
        AI-Driven Adaptive Polling (Scikit-learn):
        Uses IsolationForest anomalies + RandomForest risk scores to assign each device
        an optimal polling interval, reducing GNS3 load on healthy devices while watching
        at-risk devices closely.
        """
        t0 = time.perf_counter()
        anomalies_res = ml_engine.detect_anomalies()
        risk_res = ml_engine.predict_device_risks()

        anomaly_map = {
            item["device_id"]: item for item in anomalies_res.get("devices", [])
        }
        now = time.monotonic()
        plan: List[Dict[str, Any]] = []

        for item in risk_res.get("devices", []):
            dev_id = item["device_id"]
            risk_score = item.get("risk_percent", item.get("risk_score", 0))
            risk_level = item.get("risk_level", "Low")
            is_anomaly = bool(anomaly_map.get(dev_id, {}).get("is_anomaly", False))

            if is_anomaly or risk_level == "Critical":
                interval_s = 3
                tier = "fast_watch"
                reason = "Anomaly detected or Critical risk"
            elif risk_level == "High":
                interval_s = 6
                tier = "elevated_watch"
                reason = f"High risk score ({risk_score}%)"
            elif risk_level == "Medium":
                interval_s = 12
                tier = "normal_watch"
                reason = f"Medium risk score ({risk_score}%)"
            else:
                interval_s = 25
                tier = "relaxed_watch"
                reason = "Healthy device — reduced GNS3 polling load"

            last_ts = self._last_polled_at.get(dev_id, 0.0)
            due_now = (now - last_ts) >= interval_s

            plan.append({
                "device_id": dev_id,
                "device_name": item.get("device_name"),
                "risk_score": risk_score,
                "risk_level": risk_level,
                "is_anomaly": is_anomaly,
                "poll_interval_seconds": interval_s,
                "tier": tier,
                "due_now": due_now,
                "reason": reason,
            })

        avg_interval = round(sum(p["poll_interval_seconds"] for p in plan) / len(plan), 1) if plan else 0.0
        load_reduction_pct = round(max(0.0, (1.0 - (5.0 / avg_interval)) * 100.0), 1) if avg_interval > 5.0 else 0.0

        return {
            "success": True,
            "engine": "scikit-learn (IsolationForest + RandomForest)",
            "devices_count": len(plan),
            "average_poll_interval_seconds": avg_interval,
            "estimated_gns3_load_reduction_pct": load_reduction_pct,
            "compute_ms": round((time.perf_counter() - t0) * 1000, 2),
            "plan": plan,
            "timestamp": datetime.now().isoformat(),
        }

    async def batch_device_power(self, device_ids: List[int], action: str) -> Dict[str, Any]:
        """Start or stop multiple GNS3 devices concurrently using asyncio.gather."""
        act = action.lower()
        if act not in ("start", "stop"):
            return {"success": False, "error": f"Unsupported action '{action}'."}

        proj_id = database.get_setting("gns3_selected_project_id", "")
        if not proj_id:
            return {"success": False, "error": "No GNS3 project selected."}

        client = self._get_async_client()
        t0 = time.perf_counter()

        async def _toggle_one(dev_id: int) -> Dict[str, Any]:
            dev = database.get_device_by_id(dev_id)
            if not dev or not dev.get("gns3_node_id"):
                return {"device_id": dev_id, "success": False, "error": "Not linked to GNS3"}
            try:
                resp = await client.post(f"/v2/projects/{proj_id}/nodes/{dev['gns3_node_id']}/{act}")
                ok = resp.status_code in (200, 201, 204)
                new_state = "started" if act == "start" else "stopped"
                if ok:
                    database.update_device_power_state(dev_id, new_state)
                return {
                    "device_id": dev_id,
                    "device_name": dev["name"],
                    "success": ok,
                    "power_state": new_state if ok else dev.get("power_state"),
                }
            except Exception as exc:
                return {"device_id": dev_id, "device_name": dev["name"], "success": False, "error": str(exc)}

        results = await asyncio.gather(*[_toggle_one(did) for did in device_ids])
        self.invalidate_cache()
        return {
            "success": all(r.get("success") for r in results) if results else False,
            "action": act,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
            "results": results,
            "timestamp": datetime.now().isoformat(),
        }

    def set_device_power(self, device_id: int, action: str) -> Dict[str, Any]:
        """Start or stop a GNS3 node by database device_id."""
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"success": False, "error": f"Device #{device_id} not found."}

        client = self._get_client()
        proj_id = self._resolve_project_id(client)
        gns3_id = dev.get("gns3_node_id")
        if not proj_id or not gns3_id:
            return {"success": False, "error": f"Device '{dev['name']}' is not linked to a GNS3 node."}

        act = action.lower()
        if act == "start":
            ok = client.start_node(proj_id, gns3_id)
            new_state = "started"
        elif act == "stop":
            ok = client.stop_node(proj_id, gns3_id)
            new_state = "stopped"
        else:
            return {"success": False, "error": f"Unsupported action '{action}'."}

        if ok:
            database.update_device_power_state(device_id, new_state)
            self.invalidate_cache()
        return {
            "success": bool(ok),
            "device_id": device_id,
            "device_name": dev["name"],
            "power_state": new_state if ok else dev.get("power_state"),
            "timestamp": datetime.now().isoformat(),
        }

    def push_config_via_console(self, device_id: int, commands: List[str]) -> Dict[str, Any]:
        """Push configuration commands directly to a device over its GNS3 Console."""
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"success": False, "error": f"Device #{device_id} not found."}

        clean_cmds = [c.strip() for c in commands if c and c.strip()]
        if not clean_cmds:
            return {"success": False, "error": "No commands provided."}

        conn = database.get_device_connection(device_id) or {}
        platform = (conn.get("platform") or "cisco_ios").lower()

        if "cisco" in platform and clean_cmds[0].lower() != "configure terminal":
            batch = "\n".join(["configure terminal"] + clean_cmds + ["end"])
        else:
            batch = "\n".join(clean_cmds)

        exec_res = cli_manager.execute_command(device_id, batch)
        database.record_recovery_audit(
            recovery_id=None,
            device_id=device_id,
            device_name=dev["name"],
            action="gns3_console_push",
            commands_executed=batch,
            execution_output=(exec_res.get("output") or exec_res.get("error") or "")[:500],
            verification_result="Pushed via console" if exec_res.get("success") else f"Failed: {exec_res.get('error')}",
            operator="admin",
        )
        return {
            "success": bool(exec_res.get("success")),
            "device_id": device_id,
            "device_name": dev["name"],
            "commands_pushed": clean_cmds,
            "output": exec_res.get("output", ""),
            "error": exec_res.get("error"),
            "timestamp": datetime.now().isoformat(),
        }


gns3_service = GNS3Service()
