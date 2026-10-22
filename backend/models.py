from pydantic import BaseModel, Field, field_validator
import ipaddress
from typing import Optional, Literal, List

def validate_ipv4(v: str) -> str:
    cleaned = v.strip()
    try:
        ipaddress.IPv4Address(cleaned)
    except ValueError:
        raise ValueError(f"'{v}' is not a valid IPv4 address (e.g. 192.168.1.1)")
    return cleaned

class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Device hostname or label")
    ip_address: str = Field(..., description="IPv4 Address to monitor")
    device_type: Literal["Router", "Switch", "PC", "Server"] = Field(..., description="Device classification")
    description: Optional[str] = Field(default="", max_length=255)
    is_monitored: Optional[int] = Field(default=1, ge=0, le=1)
    sync_to_gns3: Optional[bool] = Field(default=True, description="Automatically create matching node in GNS3")

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
        return validate_ipv4(v)

class DeviceUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    ip_address: str = Field(...)
    device_type: Literal["Router", "Switch", "PC", "Server"] = Field(...)
    description: Optional[str] = Field(default="", max_length=255)
    is_monitored: Optional[int] = Field(default=1, ge=0, le=1)

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, v: str) -> str:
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

class TopologyLinkCreate(BaseModel):
    source_device_id: int
    target_device_id: int
    label: Optional[str] = Field(default="", max_length=100)
    link_type: Optional[str] = Field(default="manual")
    sync_to_gns3: Optional[bool] = Field(default=True)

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
