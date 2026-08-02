"""Order schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class OrderBase(BaseModel):
    order_number: str
    patient_id: str
    patient_name: str
    medication_code: str
    drug_name: str
    dosage: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    prescribed_by: Optional[str] = None
    bin_id: Optional[str] = None
    quantity_ordered: int
    controlled_level: str = "none"
    instructions: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    status: Optional[str] = None
    quantity_dispensed: Optional[int] = None
    instructions: Optional[str] = None


class OrderResponse(OrderBase):
    id: str
    quantity_dispensed: int = 0
    quantity_remaining: Optional[int] = None
    status: str = "pending"
    device_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    dispensed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class OrderSyncResponse(BaseModel):
    orders: list[OrderResponse]
    has_more: bool = False
    last_sync_time: datetime
