"""Device schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class DeviceBase(BaseModel):
    device_name: str
    device_type: str = "smart_cabinet"
    firmware_version: Optional[str] = None
    hardware_version: Optional[str] = None
    location: Optional[str] = None
    department: Optional[str] = None
    capabilities: list[str] = []


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    device_name: Optional[str] = None
    location: Optional[str] = None
    department: Optional[str] = None
    capabilities: Optional[list[str]] = None


class DeviceRegistration(DeviceBase):
    device_id: str


class DeviceResponse(DeviceBase):
    id: str
    is_registered: bool
    is_online: bool
    last_heartbeat: Optional[datetime] = None
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class HealthCheck(BaseModel):
    device_id: str
    status: str
    uptime_seconds: int
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    temperature: Optional[float] = None
    active_sessions: int = 0
    pending_alerts: int = 0
    last_heartbeat: Optional[datetime] = None
