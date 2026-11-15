import httpx
from typing import Dict, Any, List, Optional
import urllib.parse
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
        except Exception as e:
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
            with httpx.Client(timeout=6.0) as client:
                res = client.post(endpoint, headers=self._get_headers())
                return res.status_code in [200, 201]
        except Exception as e:
            log.warning(f"Failed to open GNS3 project {project_id}: {e}")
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
            for n in nodes:
                node_type = str(n.get("node_type", "")).lower()
                name = n.get("name", "Node")
                
                # Determine recommended device type for our monitoring dashboard
                suggested_type = "PC"
                if "switch" in node_type or "switch" in name.lower() or "sw" in name.lower():
                    suggested_type = "Switch"
                elif "router" in node_type or "c37" in node_type or "c72" in node_type or "dynamips" in node_type or "r" in name.lower():
                    suggested_type = "Router"
                elif "server" in name.lower() or "srv" in name.lower():
                    suggested_type = "Server"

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
                    "suggested_type": suggested_type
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
        """Suspend a node if supported by its virtualization engine."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/suspend"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            return res.status_code in [200, 204]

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
        """Create a new node in GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        # Open project if not open
        self.open_project(project_id)

        node_type = "vpcs"
        symbol = ":/symbols/computer.svg"
        if device_type.lower() == "switch":
            node_type = "ethernet_switch"
            symbol = ":/symbols/ethernet_switch.svg"
        elif device_type.lower() == "router":
            node_type = "vpcs"
            symbol = ":/symbols/router.svg"
        elif device_type.lower() == "server":
            node_type = "vpcs"
            symbol = ":/symbols/server.svg"

        payload = {
            "name": name,
            "node_type": node_type,
            "compute_id": compute_id,
            "symbol": symbol,
            "x": x,
            "y": y
        }

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json=payload, headers=self._get_headers())
            if res.status_code in [200, 201]:
                return res.json()
            raise RuntimeError(f"GNS3 failed to create node: {res.text}")

    def delete_node(self, project_id: str, node_id: str) -> bool:
        """Delete a node from GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()

        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}"
        with httpx.Client(timeout=8.0) as client:
            res = client.delete(endpoint, headers=self._get_headers())
            return res.status_code in [200, 204]

    def start_node(self, project_id: str, node_id: str) -> bool:
        """Start a node in GNS3."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/start"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            return res.status_code in [200, 204]

    def stop_node(self, project_id: str, node_id: str) -> bool:
        """Stop a node in GNS3."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/{node_id}/stop"
        with httpx.Client(timeout=8.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            return res.status_code in [200, 204]

    def start_all_nodes(self, project_id: str) -> bool:
        """Start all nodes in GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/start"
        with httpx.Client(timeout=10.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
            return res.status_code in [200, 204]

    def stop_all_nodes(self, project_id: str) -> bool:
        """Stop all nodes in GNS3 project."""
        if self.api_version == "v3" and not self.token:
            self.authenticate_v3()
        self.open_project(project_id)
        endpoint = f"{self.base_url}/{self.api_version}/projects/{project_id}/nodes/stop"
        with httpx.Client(timeout=10.0) as client:
            res = client.post(endpoint, json={}, headers=self._get_headers())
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
                return []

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
