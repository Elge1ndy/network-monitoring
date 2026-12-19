from pydantic import BaseModel, Field, field_validator
import ipaddress
from typing import Optional, Literal, List, Dict, Any

def validate_ipv4(v: Optional[str]) -> Optional[str]:
    if not v or not v.strip() or v.strip().lower() in ("unknown", "none", "not available", "-"):
        return None
    cleaned = v.strip()
    try:
        ipaddress.IPv4Address(cleaned)
    except ValueError:
        raise ValueError(f"'{v}' is not a valid IPv4 address (e.g. 192.168.1.1)")
    return cleaned

class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Device hostname or label")
    ip_address: Optional[str] = Field(default=None, description="IPv4 Address to monitor (or None if unassigned)")
    device_type: Literal["Router", "Switch", "PC", "Server"] = Field(..., description="Device classification")
    description: Optional[str] = Field(default="", max_length=255)
    is_monitored: Optional[int] = Field(default=1, ge=0, le=1)
    sync_to_gns3: Optional[bool] = Field(default=True, description="Automatically create matching node in GNS3")

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: Optional[str]) -> Optional[str]:
        return validate_ipv4(v)

class DeviceUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    ip_address: Optional[str] = Field(default=None)
    device_type: Literal["Router", "Switch", "PC", "Server"] = Field(...)
    description: Optional[str] = Field(default="", max_length=255)
    is_monitored: Optional[int] = Field(default=1, ge=0, le=1)

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: Optional[str]) -> Optional[str]:
        return validate_ipv4(v)

class DevicePowerRequest(BaseModel):
    action: Literal["start", "stop"]

class PowerAllRequest(BaseModel):
    action: Literal["start", "stop"]

class SettingsUpdate(BaseModel):
    ping_interval_seconds: Optional[int] = Field(None, ge=5, le=3600)
    failure_threshold: Optional[int] = Field(None, ge=1, le=10)
    ping_timeout_ms: Optional[int] = Field(None, ge=100, le=10000)
    high_latency_threshold_ms: Optional[int] = Field(None, ge=10, le=5000)
    gns3_url: Optional[str] = None
    gns3_username: Optional[str] = None
    gns3_password: Optional[str] = None
    gns3_selected_project_id: Optional[str] = None
    gns3_auto_sync: Optional[bool] = None
    monitoring_enabled: Optional[bool] = None
    background_cli_polling: Optional[bool] = None

class TopologyLinkCreate(BaseModel):
    source_device_id: int
    target_device_id: int
    label: Optional[str] = Field(default="", max_length=100)
    link_type: Optional[str] = Field(default="manual")
    sync_to_gns3: Optional[bool] = Field(default=True)
    source_port_label: Optional[str] = Field(default=None, max_length=50)
    target_port_label: Optional[str] = Field(default=None, max_length=50)

class GNS3TestRequest(BaseModel):
    gns3_url: str
    username: Optional[str] = "admin"
    password: Optional[str] = "admin"

class GNS3ImportRequest(BaseModel):
    node_name: str
    ip_address: str
    device_type: Literal["Router", "Switch", "PC", "Server"]
    description: Optional[str] = ""

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4(v)

class GNS3BatchImportItem(BaseModel):
    node_name: str
    ip_address: str
    device_type: Literal["Router", "Switch", "PC", "Server"]
    description: Optional[str] = ""

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4(v)

class GNS3BatchImportRequest(BaseModel):
    devices: Optional[List[GNS3BatchImportItem]] = None
    import_links: bool = True

class DeviceLifecycleControlRequest(BaseModel):
    action: Literal["start", "stop", "restart", "suspend", "refresh"]

class DeviceConnectionUpdate(BaseModel):
    connection_type: Literal["console", "ssh", "none"]
    platform: Literal["cisco_ios", "vpcs", "generic"]
    host: Optional[str] = "127.0.0.1"
    port: Optional[int] = 5000
    username: Optional[str] = ""
    password: Optional[str] = None
    enable_password: Optional[str] = None
    timeout_seconds: Optional[int] = Field(default=8, ge=1, le=60)

class CLICommandRequest(BaseModel):
    command: str = Field(..., min_length=1, max_length=5000)

class InterfaceControlRequest(BaseModel):
    interface_name: str = Field(..., min_length=1, max_length=100)
    action: Literal["shutdown", "no_shutdown"]

class InterfaceConfigureRequest(BaseModel):
    interface_name: str = Field(..., min_length=1, max_length=100)
    action: Literal[
        "shutdown", "no_shutdown", "set_description", "set_ip", "set_vlan",
        "set_trunk", "set_speed_duplex", "set_port_security", "set_portfast",
        "set_etherchannel", "set_dhcp_client"
    ]
    description: Optional[str] = Field(default=None, max_length=200)
    ip_address: Optional[str] = Field(default=None)
    subnet_mask: Optional[str] = Field(default="255.255.255.0")
    vlan_id: Optional[int] = Field(default=None, ge=1, le=4094)
    switchport_mode: Optional[Literal["access", "trunk"]] = Field(default=None)
    speed: Optional[Literal["10", "100", "auto"]] = Field(default=None)
    duplex: Optional[Literal["half", "full", "auto"]] = Field(default=None)
    max_mac: Optional[int] = Field(default=1, ge=1, le=100)
    violation: Optional[Literal["protect", "restrict", "shutdown"]] = Field(default="shutdown")
    bpduguard: Optional[bool] = Field(default=False)
    channel_group: Optional[int] = Field(default=None, ge=1, le=6)
    channel_mode: Optional[Literal["on", "active", "passive", "desirable", "auto"]] = Field(default="on")
    confirmed: Optional[bool] = Field(default=False)

class VLANCreateRequest(BaseModel):
    vlan_id: int = Field(..., ge=2, le=4094, description="Cisco VLAN ID (2 - 4094)")
    name: Optional[str] = Field(default=None, max_length=50, description="Optional VLAN Name")

class VLANRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="New VLAN Name")

class VLANAssignRequest(BaseModel):
    interface_name: str = Field(..., min_length=1, max_length=100, description="Switchport Interface (e.g. FastEthernet1/1)")
    vlan_id: int = Field(..., ge=1, le=4094, description="Target VLAN ID to assign")

class RouterOSPFRequest(BaseModel):
    process_id: int = Field(default=1, ge=1, le=65535, description="OSPF Process ID")
    router_id: Optional[str] = Field(default=None, description="Optional 32-bit Router ID (e.g. 1.1.1.1)")
    networks: Optional[List[Dict[str, Any]]] = Field(default=None, description="List of networks with network, wildcard, area")

class RouterDHCPServerRequest(BaseModel):
    pool_name: str = Field(..., min_length=1, max_length=50, description="DHCP Pool Name")
    network: str = Field(..., description="Network IP (e.g. 192.168.10.0)")
    subnet_mask: str = Field(default="255.255.255.0", description="Subnet Mask")
    default_router: Optional[str] = Field(default=None, description="Default Gateway IP")
    dns_server: Optional[str] = Field(default=None, description="DNS Server IP")
    excluded_low: Optional[str] = Field(default=None, description="Excluded Start IP")
    excluded_high: Optional[str] = Field(default=None, description="Excluded End IP")

class SwitchSTPConfigRequest(BaseModel):
    vlan_id: int = Field(default=1, ge=1, le=4094, description="VLAN ID for Spanning Tree")
    priority: int = Field(default=32768, description="Bridge Priority (increment of 4096: 0, 4096, ... 61440)")

class VPCSIPConfigRequest(BaseModel):
    ip_address: str = Field(..., description="IPv4 Address to configure on VPCS")
    gateway: Optional[str] = Field(default=None, description="Optional default gateway")

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4(v)

class ConfigBackupRequest(BaseModel):
    device_id: int

class ConfigCompareRequest(BaseModel):
    backup_id_1: int
    backup_id_2: int

class TroubleshootPingRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=150, description="Target IP or hostname")
    count: Optional[int] = Field(default=3, ge=1, le=10)
    timeout_ms: Optional[int] = Field(default=1000, ge=100, le=10000)

class TroubleshootTracerouteRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=150, description="Target IP or hostname")
    max_hops: Optional[int] = Field(default=15, ge=1, le=30)

class TroubleshootTCPPortRequest(BaseModel):
    host: str = Field(..., min_length=1, max_length=150, description="Target hostname or IP")
    port: int = Field(..., ge=1, le=65535, description="TCP Port number")
    timeout_seconds: Optional[float] = Field(default=3.0, ge=0.5, le=15.0)

class TroubleshootDNSRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=255, description="Hostname to resolve or IP for reverse lookup")

class TroubleshootDeviceCheckRequest(BaseModel):
    device_id: int

class DevicePingRequest(BaseModel):
    target_ip: str = Field(..., min_length=1, max_length=100, description="Destination IPv4 address to ping from device")
    count: Optional[int] = Field(default=5, ge=1, le=20)
