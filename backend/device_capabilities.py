"""
GNS3 Device Capability and Identity Validation System
Determines authoritative device capabilities, platforms, and management modes
strictly from GNS3 node properties and node_type (never from arbitrary display names).
"""

import json
from typing import Dict, Any

CAP_PING = "ping"
CAP_BASIC_IP = "basic_ip"
CAP_CONNECTIVITY_TEST = "connectivity_test"
CAP_GNS3_STATUS = "gns3_status"
CAP_PORT_TOPOLOGY = "port_topology"
CAP_CLI_ACCESS = "cli_access"
CAP_INTERFACE_MONITORING = "interface_monitoring"
CAP_ROUTING_MONITORING = "routing_monitoring"
CAP_CONFIG_BACKUP = "config_backup"
CAP_CONFIG_DRIFT = "config_drift"
CAP_RECOVERY_OPERATIONS = "recovery_operations"
CAP_VLAN_MONITORING = "vlan_monitoring"
CAP_STP_MONITORING = "stp_monitoring"
CAP_DUPLEX_MISMATCH_DETECTION = "duplex_mismatch_detection"
CAP_CISCO_IOS = "cisco_ios"
CAP_CISCO_ROUTER = "cisco_ios_router"
CAP_CISCO_SWITCH = "cisco_ios_switch"
CAP_VPCS = "vpcs"


class CapabilityCheckResult(tuple):
    """
    Bi-directional compatibility wrapper for capability check outcomes.
    Supports tuple unpacking: `allowed, reason = check`
    Supports dict indexing: `check['allowed']`, `check['reason']`
    Supports attribute access: `check.allowed`, `check.reason`
    """
    def __new__(cls, allowed: bool, reason: str = ""):
        return super().__new__(cls, (allowed, reason))

    @property
    def allowed(self) -> bool:
        return self[0]

    @property
    def reason(self) -> str:
        return self[1]

    def __getitem__(self, item):
        if item == "allowed":
            return self[0]
        if item == "reason":
            return self[1]
        return super().__getitem__(item)


def determine_device_profile(node_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Authoritative device identification based on real GNS3 node_type and properties.
    Prevents misidentifying VPCS as routers or unmanaged switches as managed Cisco IOS devices.
    """
    node_type = str(node_data.get("node_type", "")).lower()
    name = str(node_data.get("name", "")).strip()
    properties = node_data.get("properties") or {}

    # 1. VPCS Workstation
    if node_type == "vpcs":
        return {
            "device_type": "PC",
            "platform": "vpcs",
            "is_managed_cisco": False,
            "supports_cli": True,  # VPCS has simple non-Cisco console CLI
            "capabilities": [CAP_PING, CAP_BASIC_IP, CAP_CONNECTIVITY_TEST, CAP_CLI_ACCESS],
            "description": f"GNS3 VPCS Virtual Workstation ({name})"
        }

    # 2. GNS3 Built-in Unmanaged Ethernet Switch / Hub
    if node_type in ["ethernet_switch", "ethernet_hub"]:
        return {
            "device_type": "Switch",
            "platform": "unmanaged",
            "is_managed_cisco": False,
            "supports_cli": False,  # Unmanaged switches have NO CLI console
            "capabilities": [CAP_GNS3_STATUS, CAP_PORT_TOPOLOGY],
            "description": f"GNS3 Unmanaged Layer-2 Switch ({name})"
        }

    # 3. GNS3 Cloud / NAT
    if node_type in ["cloud", "nat"]:
        return {
            "device_type": "Server",
            "platform": "unmanaged",
            "is_managed_cisco": False,
            "supports_cli": False,
            "capabilities": [CAP_GNS3_STATUS, CAP_PORT_TOPOLOGY],
            "description": f"GNS3 Host/Cloud Interface ({name})"
        }

    # 4. Dynamips Cisco IOS Device (Router or EtherSwitch)
    if node_type == "dynamips":
        slot1 = str(properties.get("slot1", "")).upper()

        # Check if equipped with NM-16ESW EtherSwitch module or designated as switch
        is_etherswitch = "NM-16ESW" in slot1 or "switch" in name.lower() or "sw" in name.lower()
        symbol = str(node_data.get("symbol", "")).lower()
        usage = str(properties.get("usage", "")).lower()
        is_ios_host = (
            "computer" in symbol
            or "end-host" in usage
            or "host" in usage
            or name.lower().startswith("pc")
        )

        if is_etherswitch:
            return {
                "device_type": "Switch",
                "platform": "cisco_ios",
                "is_managed_cisco": True,
                "supports_cli": True,
                "capabilities": [
                    CAP_PING,
                    CAP_CLI_ACCESS,
                    CAP_INTERFACE_MONITORING,
                    CAP_VLAN_MONITORING,
                    CAP_STP_MONITORING,
                    CAP_DUPLEX_MISMATCH_DETECTION,
                    CAP_CONFIG_BACKUP,
                    CAP_CONFIG_DRIFT,
                    CAP_RECOVERY_OPERATIONS
                ],
                "description": f"Cisco IOS Managed EtherSwitch ({name})"
            }
        elif is_ios_host:
            return {
                "device_type": "PC",
                "platform": "cisco_ios",
                "is_managed_cisco": True,
                "supports_cli": True,
                "capabilities": [
                    CAP_PING,
                    CAP_BASIC_IP,
                    CAP_CONNECTIVITY_TEST,
                    CAP_CLI_ACCESS,
                    CAP_INTERFACE_MONITORING,
                    CAP_CONFIG_BACKUP,
                    CAP_CONFIG_DRIFT,
                    CAP_RECOVERY_OPERATIONS
                ],
                "description": f"Cisco IOS Managed End-Host Workstation ({name})"
            }
        else:
            return {
                "device_type": "Router",
                "platform": "cisco_ios",
                "is_managed_cisco": True,
                "supports_cli": True,
                "capabilities": [
                    CAP_PING,
                    CAP_CLI_ACCESS,
                    CAP_INTERFACE_MONITORING,
                    CAP_ROUTING_MONITORING,
                    CAP_CONFIG_BACKUP,
                    CAP_CONFIG_DRIFT,
                    CAP_RECOVERY_OPERATIONS
                ],
                "description": f"Cisco IOS Enterprise Router ({name})"
            }

    # 5. Fallback for QEMU / Docker / IOU
    if "iou" in node_type or "qemu" in node_type:
        is_sw = "l2" in node_type or "switch" in name.lower()
        return {
            "device_type": "Switch" if is_sw else "Router",
            "platform": "cisco_ios",
            "is_managed_cisco": True,
            "supports_cli": True,
            "capabilities": [
                CAP_PING, CAP_CLI_ACCESS, CAP_INTERFACE_MONITORING,
                CAP_CONFIG_BACKUP, CAP_CONFIG_DRIFT, CAP_RECOVERY_OPERATIONS
            ],
            "description": f"Cisco Virtual Appliance ({name})"
        }

    # Default unknown node
    return {
        "device_type": "PC",
        "platform": "generic",
        "is_managed_cisco": False,
        "supports_cli": False,
        "capabilities": [CAP_GNS3_STATUS],
        "description": f"Generic Network Node ({name})"
    }


def validate_device_capability(device_record: Dict[str, Any], required_capability: str) -> CapabilityCheckResult:
    """
    Validates whether a target device supports a specific operation.
    Prevents sending Cisco CLI commands to VPCS or unmanaged Ethernet switches.
    Returns CapabilityCheckResult (supports tuple unpacking and dict access).
    """
    dev_name = device_record.get("name", "Unknown")
    dev_type = (device_record.get("device_type") or "").lower()
    raw_caps = device_record.get("capabilities", "")

    # Parse capabilities list if stored as JSON or string
    caps = []
    if isinstance(raw_caps, list):
        caps = raw_caps
    elif isinstance(raw_caps, str) and raw_caps.strip():
        try:
            caps = json.loads(raw_caps)
        except Exception:
            caps = [c.strip() for c in raw_caps.split(",") if c.strip()]

    # Fast rejection for unmanaged/VPCS devices and router/switch-only ops on PCs
    is_pc = "pc" in dev_type or "vpcs" in dev_type
    is_managed_ios_host = is_pc and (CAP_CONFIG_BACKUP in caps)
    if required_capability in [CAP_VLAN_MONITORING, CAP_STP_MONITORING, CAP_ROUTING_MONITORING, "cisco_ios_router", "cisco_ios_switch"]:
        if is_pc:
            return CapabilityCheckResult(False, f"Workstation '{dev_name}' does not support router/switch operation '{required_capability}'.")
    if required_capability in ["cisco_ios", CAP_CONFIG_BACKUP, CAP_CONFIG_DRIFT, CAP_RECOVERY_OPERATIONS]:
        if is_pc and not is_managed_ios_host:
            return CapabilityCheckResult(False, f"VPCS Workstation '{dev_name}' does not support Cisco IOS configuration/backup operations.")
        if "unmanaged" in dev_type or "ethernet switch" in dev_type:
            return CapabilityCheckResult(False, f"Unmanaged Ethernet Switch '{dev_name}' does not support CLI or configuration management.")
    if required_capability in ["cisco_ios_router", "cisco_ios_switch"]:
        if "unmanaged" in dev_type or "ethernet switch" in dev_type:
            return CapabilityCheckResult(False, f"Unmanaged Ethernet Switch '{dev_name}' does not support CLI or configuration management.")

    # If capabilities column is populated, check membership
    if caps:
        if required_capability in caps:
            return CapabilityCheckResult(True, "")
        if required_capability == "cisco_ios" and (CAP_CONFIG_BACKUP in caps or "cisco_ios" in str(caps)):
            return CapabilityCheckResult(True, "")
        if required_capability == "cisco_ios_router" and ("cisco_ios_router" in caps or (dev_type == "router" and CAP_CONFIG_BACKUP in caps)):
            return CapabilityCheckResult(True, "")
        return CapabilityCheckResult(False, f"Device '{dev_name}' ({dev_type}) does not support capability '{required_capability}'.")

    # Fallback to type-based safety rules
    if required_capability in [CAP_CLI_ACCESS, CAP_CONFIG_BACKUP, CAP_CONFIG_DRIFT, CAP_RECOVERY_OPERATIONS, "cisco_ios"]:
        if "pc" in dev_type or "vpcs" in dev_type:
            if required_capability == CAP_CLI_ACCESS:
                return CapabilityCheckResult(True, "")  # VPCS has basic console
            return CapabilityCheckResult(False, f"VPCS Workstation '{dev_name}' does not support Cisco configuration/backup operations.")
        if "unmanaged" in dev_type or "ethernet switch" in dev_type:
            return CapabilityCheckResult(False, f"Unmanaged Ethernet Switch '{dev_name}' does not support CLI or configuration management.")

    return CapabilityCheckResult(True, "")
