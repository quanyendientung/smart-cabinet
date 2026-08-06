"""Order schemas.

The underlying data model is two-table (`MedicationOrder` + `OrderItem`),
but the external API exposes a flattened single-line view because all
calls in this codebase currently deal with one order-item per order.
This module provides:

- `OrderCreate` / `OrderBase`: the inbound payload (flat).
- `OrderItemPayload`: optional explicit items array, for callers that
  want to attach multiple line items at create time.
- `OrderResponse`: the outbound payload (flat), projected from the
  header plus its first (or only) item.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class OrderBase(BaseModel):
    """Legacy-flat inbound payload (one line item embedded in the order)."""

    order_number: str
    patient_id: str
    patient_name: Optional[str] = None
    medication_code: Optional[str] = None  # Maps to OrderItem.medication_id when it matches an existing Medication.id
    drug_name: Optional[str] = None       # Captured in notes if OrderItem.instructions is unused
    dosage: Optional[str] = None          # OrderItem.dosage
    route: Optional[str] = None           # OrderItem.route
    frequency: Optional[str] = None       # OrderItem.frequency
    prescribed_by: Optional[str] = None   # Header.prescriber_name
    bin_id: Optional[str] = None          # Captured in notes
    quantity_ordered: int = 1             # OrderItem.quantity
    controlled_level: str = "none"        # Heuristic: non-default → header.two_person_required
    instructions: Optional[str] = None    # OrderItem.instructions
    start_time: Optional[datetime] = None # Header.start_date
    end_time: Optional[datetime] = None   # Header.end_date
    priority: Optional[str] = "routine"   # Header.priority
    diagnosis: Optional[str] = None       # Header.diagnosis


class OrderCreate(OrderBase):
    """Schema for creating an order. Items can be provided explicitly; if
    omitted, a single item is derived from the flat fields above.
    """

    items: Optional[list[dict]] = None


class OrderUpdate(BaseModel):
    """Schema for partial updates to an order."""

    status: Optional[str] = None
    quantity_dispensed: Optional[int] = None
    instructions: Optional[str] = None
    notes: Optional[str] = None


class OrderResponse(BaseModel):
    """Flattened single-line order view returned by the API.

    Header-level fields come straight from `MedicationOrder`. Line-level
    fields (`medication_code`, `drug_name`, `dosage`, `quantity_ordered`,
    `quantity_dispensed`, `quantity_remaining`, `instructions`, `route`,
    `frequency`, `bin_id`) come from the first/only `OrderItem`.
    """

    id: str
    order_number: str
    patient_id: str
    patient_name: Optional[str] = None

    # Header
    prescribed_by: Optional[str] = None
    notes: Optional[str] = None
    diagnosis: Optional[str] = None
    status: str = "pending"
    priority: str = "routine"
    two_person_required: bool = False
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    order_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    device_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    dispensed_at: Optional[datetime] = None

    # First/only item
    medication_code: Optional[str] = None
    drug_name: Optional[str] = None
    dosage: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    instructions: Optional[str] = None
    bin_id: Optional[str] = None
    quantity_ordered: int = 0
    quantity_dispensed: int = 0
    quantity_remaining: Optional[int] = None

    controlled_level: str = "none"

    class Config:
        from_attributes = True


class OrderSyncResponse(BaseModel):
    """Schema for the device-scoped sync endpoint."""

    orders: list[OrderResponse]
    lastSyncTime: datetime
    has_more: bool = False


# Project a (header, item) tuple into an OrderResponse.
def project_order(header, item=None) -> dict:
    """Build a response dict from a MedicationOrder header and (optionally)
    an OrderItem.

    Header fields come through unchanged; item-derived fields take from
    the first `OrderItem` if present. Returns a plain dict for FastAPI
    response serialization.
    """
    payload: dict = {
        "id": header.id,
        "order_number": header.order_number,
        "patient_id": header.patient_id,
        "patient_name": None,
        "prescribed_by": header.prescriber_name,
        "notes": header.notes,
        "diagnosis": header.diagnosis,
        "status": header.status.value if hasattr(header.status, "value") else header.status,
        "priority": header.priority.value if hasattr(header.priority, "value") else header.priority,
        "two_person_required": bool(getattr(header, "two_person_required", False)),
        "start_time": getattr(header, "start_date", None),
        "end_time": getattr(header, "end_date", None),
        "order_date": getattr(header, "order_date", None),
        "completed_at": getattr(header, "completed_at", None),
        "device_id": None,
        "created_at": getattr(header, "created_at", None),
        "updated_at": getattr(header, "updated_at", None),
        "dispensed_at": None,
        "medication_code": None,
        "drug_name": None,
        "dosage": None,
        "route": None,
        "frequency": None,
        "instructions": None,
        "bin_id": None,
        "quantity_ordered": 0,
        "quantity_dispensed": 0,
        "quantity_remaining": None,
        "controlled_level": "none",
    }

    if item is not None:
        payload["medication_code"] = item.medication_id
        payload["dosage"] = item.dosage
        payload["route"] = item.route
        payload["frequency"] = item.frequency
        payload["instructions"] = item.instructions
        payload["quantity_ordered"] = item.quantity
        payload["quantity_dispensed"] = item.quantity_dispensed
        payload["quantity_remaining"] = item.quantity - item.quantity_dispensed

    return payload
