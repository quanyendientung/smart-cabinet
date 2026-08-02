"""Audit event schemas."""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


class AuditEventBase(BaseModel):
    event_type: str
    severity: str = "INFO"
    details: dict[str, Any] = {}


class AuditEventCreate(AuditEventBase):
    device_id: str
    user_id: Optional[str] = None
    ip_address: Optional[str] = None
    session_id: Optional[str] = None


class AuditEventResponse(AuditEventBase):
    id: str
    event_id: str
    device_id: str
    user_id: Optional[str] = None
    ip_address: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class AuditBatchCreate(BaseModel):
    events: list[AuditEventCreate]
