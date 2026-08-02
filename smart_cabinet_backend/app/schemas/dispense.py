"""Dispense event schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class DispenseEventBase(BaseModel):
    event_id: str
    order_id: str
    user_id: str
    bin_id: Optional[str] = None
    medication_code: Optional[str] = None
    quantity: int
    success: bool = True
    failure_reason: Optional[str] = None
    face_verified: bool = False
    two_person_verified: bool = False
    rfid_tags: list[str] = []


class DispenseEventCreate(DispenseEventBase):
    device_id: str
    secondary_user_id: Optional[str] = None


class DispenseEventResponse(DispenseEventBase):
    id: str
    device_id: str
    secondary_user_id: Optional[str] = None
    rfid_verified: bool = False
    two_person_timeout: bool = False
    timestamp: datetime
    synced_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DispenseBatchCreate(BaseModel):
    events: list[DispenseEventCreate]
