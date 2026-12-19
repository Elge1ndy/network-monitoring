import os
import sys

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

import httpx
from typing import Dict, Any, List, Optional
import logging

log = logging.getLogger(__name__)

class GNS3Client:
    """Client for interacting with GNS3 REST API (supporting both v2 and v3 controllers)."""

    def __init__(self, base_url: str = "http://127.0.0.1:3080", username: str = "admin", password: str = "admin"):
        self.base_url = self._normalize_base_url(base_url)
        self.username = username
        self.password = password
        self.token: Optional[str] = None
        self.api_version: str = "v3"  # Will auto-detect 'v3' or 'v2'

    def _normalize_base_url(self, url: str) -> str:
        """Strip trailing slashes or subpaths like /v2 or /v3 to get clean host:port."""
        cleaned = url.strip().rstrip("/")
        if cleaned.endswith("/v2") or cleaned.endswith("/v3"):
            cleaned = cleaned[:-3]
        return cleaned

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def authenticate_v3(self) -> bool:
        """Attempt to obtain a JWT bearer token for GNS3 v3 controller."""
        if not self.username:
            return False
        login_url = f"{self.base_url}/v3/access/users/login"
        try:
            with httpx.Client(timeout=4.0) as client:
                res = client.post(
                    login_url,
                    data={"username": self.username, "password": self.password},
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                if res.status_code == 200:
                    data = res.json()
                    self.token = data.get("access_token")
                    return True
        except Exception:
            pass
        return False

    def test_connection(self) -> Dict[str, Any]:
        """Test connection to GNS3 server and identify controller version."""
        # 1. Try v3 first
        try:
            with httpx.Client(timeout=4.0) as client:
                res_v3 = client.get(f"{self.base_url}/v3/version")
                if res_v3.status_code == 200:
                    self.api_version = "v3"
                    v3_data = res_v3.json()
                    auth_ok = self.authenticate_v3()
                    return {
                        "connected": True,
                        "version": v3_data.get("version", "3.x"),
                        "controller_host": v3_data.get("controller_host", "127.0.0.1"),
                        "api_version": "v3",
                        "authenticated": auth_ok,
                        "message": f"Connected to GNS3 v{v3_data.get('version')} (API v3)"
                    }
        except httpx.ConnectError:
            return {
                "connected": False,
                "version": None,
                "message": f"Connection refused: GNS3 server is not responding at {self.base_url}. Ensure GNS3 is running."
            }
        except httpx.TimeoutException:
            return {
                "connected": False,
                "version": None,
                "message": f"Connection timed out while reaching GNS3 server at {self.base_url}."
            }
        except Exception:
            pass

        # 2. Try v2
        try:
            with httpx.Client(timeout=4.0) as client:
                auth = (self.username, self.password) if self.username else None
                res_v2 = client.get(f"{self.base_url}/v2/version", auth=auth)
                if res_v2.status_code == 200:
                    self.api_version = "v2"
                    v2_data = res_v2.json()
                    return {
                        "connected": True,
                        "version": v2_data.get("version", "2.x"),
                        "controller_host": v2_data.get("controller_host", "127.0.0.1"),
                        "api_version": "v2",
                        "authenticated": True,
                        "message": f"Connected to GNS3 v{v2_data.get('version')} (API v2)"
                    }
        except Exception as e:
            return {
                "connected": False,
                "version": None,
                "message": f"Failed to connect to GNS3 server: {str(e)}"
            }

        return {
            "connected": False,
            "version": None,
            "message": f"GNS3 server at {self.base_url} did not respond to /v3/version or /v2/version."
        }

    def open_project(self, project_id: str) -> bool:
        """Open a project on the GNS3 server so its nodes can be managed."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/open"
        try:
            with httpx.Client(timeout=8.0) as client:
                res = client.post(endpoint, headers=self._get_headers())
                if res.status_code in [200, 201]:
                    return True
                if "unable to create UDP NIO" in res.text or res.status_code == 409:
                    log.warning(f"UDP NIO socket collision detected while opening project {project_id}. Auto-clearing stale sockets...")
                    self.close_project(project_id)
                    try:
                        import subprocess
                        subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process ubridge -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
                    except Exception:
                        pass
                    import time
                    time.sleep(1.0)
                    retry_res = client.post(endpoint, headers=self._get_headers())
                    return retry_res.status_code in [200, 201]
                return False
        except Exception as e:
            log.warning(f"Failed to open GNS3 project {project_id}: {e}")
            return False

    def close_project(self, project_id: str) -> bool:
        """Close a project on the GNS3 server to release any stale hypervisor sockets."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/close"
        try:
            with httpx.Client(timeout=6.0) as client:
                res = client.post(endpoint, headers=self._get_headers())
                return res.status_code in [200, 201, 204]
        except Exception as e:
            log.warning(f"Failed to close GNS3 project {project_id}: {e}")
            return False

    def get_projects(self) -> List[Dict[str, Any]]:
        """Retrieve list of projects from GNS3 server."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        endpoint = f"{self.base_url}/{self.api_version}/projects"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None

        with httpx.Client(timeout=6.0) as client:
            res = client.get(endpoint, headers=self._get_headers(), auth=auth)
            if res.status_code == 401 and self.api_version == "v3":
                if self.authenticate_v3():
                    res = client.get(endpoint, headers=self._get_headers())

            if res.status_code != 200:
                raise RuntimeError(f"GNS3 returned status {res.status_code}: {res.text}")

            projects = res.json()
            results = []
            for p in projects:
                results.append({
                    "project_id": p.get("project_id"),
                    "name": p.get("name", "Unnamed Project"),
                    "status": p.get("status", "closed"),
                    "filename": p.get("filename", ""),
                    "path": p.get("path", "")
                })
            return results

    def get_templates(self) -> List[Dict[str, Any]]:
        """Retrieve installed GNS3 templates without creating or starting nodes."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        endpoint = f"{self.base_url}/{self.api_version}/templates"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None
        with httpx.Client(timeout=8.0) as client:
            res = client.get(endpoint, headers=self._get_headers(), auth=auth)
            if res.status_code == 401 and self.api_version == "v3" and self.authenticate_v3():
                res = client.get(endpoint, headers=self._get_headers())
            if res.status_code != 200:
                raise RuntimeError(f"GNS3 template query failed with HTTP {res.status_code}: {res.text}")
            templates = res.json()
            if not isinstance(templates, list):
                raise RuntimeError("GNS3 returned an invalid templates response.")
            return templates

    def get_nodes(self, project_id: str) -> List[Dict[str, Any]]:
        """Retrieve all nodes within a project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None

        with httpx.Client(timeout=6.0) as client:
            res = client.get(endpoint, headers=self._get_headers(), auth=auth)
            if res.status_code == 401 and self.api_version == "v3":
                if self.authenticate_v3():
                    res = client.get(endpoint, headers=self._get_headers())

            if res.status_code != 200:
                raise RuntimeError(f"GNS3 returned status {res.status_code}: {res.text}")

            nodes = res.json()
            results = []
            from device_capabilities import determine_device_profile

            for n in nodes:
                node_type = str(n.get("node_type", "")).lower()
                name = n.get("name", "Node")
                
                # Determine authoritative device profile based on GNS3 node_type and properties
                profile = determine_device_profile(n)
                suggested_type = profile["device_type"]
                platform = profile["platform"]
                capabilities = profile["capabilities"]

                results.append({
                    "node_id": n.get("node_id"),
                    "name": name,
                    "node_type": node_type,
                    "status": n.get("status", "stopped"),
                    "console": n.get("console"),
                    "console_type": n.get("console_type"),
                    "console_host": n.get("console_host", "127.0.0.1"),
                    "ports": n.get("ports", []),
                    "ports_count": len(n.get("ports", [])),
                    "compute_id": n.get("compute_id", "local"),
                    "project_id": project_id,
                    "x": n.get("x", 0),
                    "y": n.get("y", 0),
                    "suggested_type": suggested_type,
                    "platform": platform,
                    "capabilities": capabilities,
                    "is_managed_cisco": profile.get("is_managed_cisco", False)
                })
            return results

    def get_node(self, project_id: str, node_id: str) -> Dict[str, Any]:
        """Retrieve real detailed node information from GNS3 server."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None
        with httpx.Client(timeout=6.0) as client:
            res = client.get(endpoint, headers=self._get_headers(), auth=auth)
            if res.status_code == 401 and self.api_version == "v3":
                if self.authenticate_v3():
                    res = client.get(endpoint, headers=self._get_headers())
            if res.status_code != 200:
                raise RuntimeError(f"GNS3 node {node_id} query failed: {res.text}")
            return res.json()

    def update_node(self, project_id: str, node_id: str, **fields: Any) -> bool:
        """Update node metadata in GNS3 without opening or starting the project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        allowed_fields = {"name", "x", "y", "properties", "console_type", "compute_id"}
        payload = {key: value for key, value in fields.items() if key in allowed_fields}
        if not payload:
            raise ValueError("At least one supported GNS3 node field is required.")
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None
        with httpx.Client(timeout=8.0) as client:
            res = client.put(endpoint, json=payload, headers=self._get_headers(), auth=auth)
            if res.status_code == 401 and self.api_version == "v3" and self.authenticate_v3():
                res = client.put(endpoint, json=payload, headers=self._get_headers())
            if res.status_code not in (200, 201, 204):
                raise RuntimeError(f"GNS3 failed to update node {node_id}: HTTP {res.status_code}: {res.text}")
            return True

    def restart_node(self, project_id: str, node_id: str) -> bool:
        """Restart a node (stop, wait, start, verify)."""
        import time
        self.stop_node(project_id, node_id)
        time.sleep(0.8)
        self.start_node(project_id, node_id)
        time.sleep(0.5)
        node = self.get_node(project_id, node_id)
        return node.get("status") == "started"

    def suspend_node(self, project_id: str, node_id: str) -> bool:
        """Suspend a node if supported by its virtualization engine and verify status."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/suspend"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            if res.status_code not in [200, 204]:
                return False
        node = self.get_node(project_id, node_id)
        return node.get("status") == "suspended"

    def reset_node_console(self, project_id: str, node_id: str) -> bool:
        """Reset the console telnet proxy for a node."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/console/reset"
        with httpx.Client(timeout=6.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            return res.status_code in [200, 204]

    def create_node(self, project_id: str, name: str, device_type: str = "PC", compute_id: str = "local", x: int = 0, y: int = 0) -> Dict[str, Any]:
        """Create a real node from an installed GNS3 template (never an icon-only fake)."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        kind = device_type.strip().lower()
        templates = self.get_templates()
        if kind == "pc":
            candidates = [t for t in templates if str(t.get("template_type", "")).lower() == "vpcs"]
            missing_message = "No VPCS template is installed in GNS3."
        elif kind == "switch":
            candidates = [t for t in templates if str(t.get("template_type", "")).lower() == "ethernet_switch"]
            missing_message = "No Ethernet switch template is installed in GNS3."
        elif kind == "router":
            candidates = [
                t for t in templates
                if str(t.get("template_type", "")).lower() in {"dynamips", "iou"}
                or (
                    str(t.get("template_type", "")).lower() == "qemu"
                    and any(token in str(t.get("name", "")).lower() for token in ("cisco", "ios"))
                )
            ]
            missing_message = "No Cisco IOS router template is installed. Import a Cisco Dynamips, IOU, or IOSv template first."
        elif kind == "server":
            candidates = [
                t for t in templates
                if str(t.get("template_type", "")).lower() in {"docker", "qemu"}
                and any(token in str(t.get("name", "")).lower() for token in ("server", "linux", "ubuntu", "debian"))
            ]
            missing_message = "No Linux server template is installed in GNS3."
        else:
            raise ValueError(f"Unsupported GNS3 device type '{device_type}'.")
        if not candidates:
            raise RuntimeError(missing_message)

        # Prefer the built-in template for PC and Ethernet switch; for Cisco IOS,
        # prefer Dynamips/IOU over QEMU when multiple real templates are installed.
        if kind == "router":
            candidates.sort(key=lambda t: (str(t.get("template_type", "")).lower() == "qemu", str(t.get("name", "")).lower()))
        else:
            candidates.sort(key=lambda t: str(t.get("name", "")).lower())
        template = candidates[0]
        template_id = template.get("template_id")
        if not template_id:
            raise RuntimeError(f"Installed GNS3 template '{template.get('name', 'unknown')}' has no template ID.")

        project = next((p for p in self.get_projects() if p.get("project_id") == project_id), None)
        if not project:
            raise RuntimeError(f"GNS3 project {project_id} was not found.")
        if str(project.get("status", "closed")).lower() != "opened" and not self.open_project(project_id):
            raise RuntimeError(f"GNS3 could not open project '{project.get('name', project_id)}'.")

        payload: Dict[str, Any] = {"name": name, "x": x, "y": y}
        if compute_id:
            payload["compute_id"] = compute_id
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/templates/{template_id}"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json=payload, headers=self._get_headers())
            if res.status_code in [200, 201]:
                return res.json()
            raise RuntimeError(f"GNS3 failed to create '{device_type}' from template '{template.get('name')}': HTTP {res.status_code}: {res.text}")

    def delete_node(self, project_id: str, node_id: str) -> bool:
        """Delete a node from GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}"
        with httpx.Client(timeout=8.0) as client:
            res = client.delete(endpoint, headers=self._get_headers())
            return res.status_code in [200, 204]

    def start_node(self, project_id: str, node_id: str) -> bool:
        """Start a node in GNS3 and independently verify it reached 'started' state."""
        import time
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/start"
        with httpx.Client(timeout=15.0) as client:
            res = client.post(endpoint, content=b"", headers=self._get_headers())
            if res.status_code == 409 or "WinError 64" in res.text:
                log.warning(f"Dynamips hypervisor stale for node {node_id}, auto-resetting session...")
                self.close_project(project_id)
                time.sleep(0.5)
                self.open_project(project_id)
                res = client.post(endpoint, content=b"", headers=self._get_headers())
            if res.status_code not in [200, 204]:
                return False
        node = self.get_node(project_id, node_id)
        return node.get("status") == "started"

    def stop_node(self, project_id: str, node_id: str) -> bool:
        """Stop a node in GNS3 and independently verify it reached 'stopped' state."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/stop"
        with httpx.Client(timeout=10.0) as client:
            res = client.post(endpoint, content=b"", headers=self._get_headers())
            if res.status_code not in [200, 204]:
                return False
        node = self.get_node(project_id, node_id)
        return node.get("status") in ["stopped", "suspended"]

    def start_all_nodes(self, project_id: str) -> bool:
        """Start all nodes in GNS3 project."""
        import time
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/start"
        with httpx.Client(timeout=30.0) as client:
            res = client.post(endpoint, content=b"", headers=self._get_headers())
            if res.status_code == 409 or "WinError 64" in res.text:
                log.warning("Dynamips hypervisor stale, auto-reloading project...")
                self.close_project(project_id)
                time.sleep(0.5)
                self.open_project(project_id)
                res = client.post(endpoint, content=b"", headers=self._get_headers())
            return res.status_code in [200, 204]

    def stop_all_nodes(self, project_id: str) -> bool:
        """Stop all nodes in GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/stop"
        with httpx.Client(timeout=30.0) as client:
            res = client.post(endpoint, content=b"", headers=self._get_headers())
            return res.status_code in [200, 204]

    def get_links(self, project_id: str) -> List[Dict[str, Any]]:
        """Retrieve topology links within a project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/links"
        auth = (self.username, self.password) if (self.api_version == "v2" and self.username) else None

        with httpx.Client(timeout=6.0) as client:
            res = client.get(endpoint, headers=self._get_headers(), auth=auth)
            if res.status_code != 200:
                raise RuntimeError(f"GNS3 link query failed with HTTP {res.status_code}: {res.text}")

            links = res.json()
            results = []
            for l in links:
                nodes = l.get("nodes", [])
                if len(nodes) >= 2:
                    n0 = nodes[0]
                    n1 = nodes[1]
                    lbl0 = ""
                    lbl1 = ""
                    if isinstance(n0.get("label"), dict):
                        lbl0 = n0.get("label", {}).get("text", "")
                    elif isinstance(n0.get("label"), str):
                        lbl0 = n0.get("label", "")

                    if isinstance(n1.get("label"), dict):
                        lbl1 = n1.get("label", {}).get("text", "")
                    elif isinstance(n1.get("label"), str):
                        lbl1 = n1.get("label", "")

                    if not lbl0 and n0.get("port_number") is not None:
                        lbl0 = f"e{n0.get('port_number')}"
                    if not lbl1 and n1.get("port_number") is not None:
                        lbl1 = f"e{n1.get('port_number')}"

                    results.append({
                        "link_id": l.get("link_id"),
                        "source_node_id": n0.get("node_id"),
                        "source_adapter": n0.get("adapter_number", 0),
                        "source_port": n0.get("port_number", 0),
                        "source_label": lbl0,
                        "target_node_id": n1.get("node_id"),
                        "target_adapter": n1.get("adapter_number", 0),
                        "target_port": n1.get("port_number", 0),
                        "target_label": lbl1,
                    })
            return results

    def create_link(self, project_id: str, node1_id: str, node2_id: str) -> Dict[str, Any]:
        """Create a link between two nodes in GNS3, automatically picking the lowest free port."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)

        existing_links = self.get_links(project_id)
        # Find used ports on both nodes
        used_p1 = set()
        used_p2 = set()
        for l in existing_links:
            if l.get("source_node_id") == node1_id:
                used_p1.add(l.get("source_port", 0))
            if l.get("target_node_id") == node1_id:
                used_p1.add(l.get("target_port", 0))
            if l.get("source_node_id") == node2_id:
                used_p2.add(l.get("source_port", 0))
            if l.get("target_node_id") == node2_id:
                used_p2.add(l.get("target_port", 0))

        # Pick first free port (0 to 15)
        p1 = next((p for p in range(16) if p not in used_p1), 0)
        p2 = next((p for p in range(16) if p not in used_p2), 0)

        payload = {
            "nodes": [
                {"node_id": node1_id, "adapter_number": 0, "port_number": p1},
                {"node_id": node2_id, "adapter_number": 0, "port_number": p2}
            ]
        }

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/links"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json=payload, headers=self._get_headers())
            if res.status_code in [200, 201]:
                return res.json()
            raise RuntimeError(f"GNS3 failed to create link: {res.text}")

    def delete_link(self, project_id: str, link_id: str) -> bool:
        """Delete a link from GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/links/{link_id}"
        with httpx.Client(timeout=8.0) as client:
            res = client.delete(endpoint, headers=self._get_headers())
            return res.status_code in [200, 204]
