"""Order management API endpoints.

The data model is two-table (`MedicationOrder` + `OrderItem`), but the
public API surface stays flat — one line item per order, projected into
the response by `app.schemas.order.project_order`.
"""

from __future__ import annotations

from datetime import datetime
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.security import get_current_user_id
from app.models.order import MedicationOrder, OrderItem, OrderPriority, OrderStatus
from app.schemas.order import (
    OrderCreate,
    OrderResponse,
    OrderSyncResponse,
    OrderUpdate,
    project_order,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _priority_value(value: Optional[str]) -> OrderPriority:
    """Parse the inbound priority string into an OrderPriority enum, falling
    back to ROUTINE if the value is unknown."""
    if not value:
        return OrderPriority.ROUTINE
    try:
        return OrderPriority(value.lower())
    except ValueError:
        return OrderPriority.ROUTINE


def _status_value(value: Optional[str]) -> OrderStatus:
    """Same for status."""
    if not value:
        return OrderStatus.PENDING
    try:
        return OrderStatus(value.lower())
    except ValueError:
        return OrderStatus.PENDING


def _flatten(orders: list[MedicationOrder]) -> list[dict]:
    """Project a list of orders + their first item into flattened responses."""
    return [project_order(o, o.order_items[0] if o.order_items else None) for o in orders]


def _build_item_from_flat(order_data: OrderCreate) -> OrderItem:
    """Derive a single `OrderItem` from the inbound flat OrderCreate."""
    return OrderItem(
        id=str(uuid.uuid4()),
        medication_id=order_data.medication_code or "",
        dosage=order_data.dosage or "",
        quantity=max(order_data.quantity_ordered, 1),
        quantity_dispensed=0,
        frequency=order_data.frequency,
        route=order_data.route,
        instructions=order_data.instructions,
        is_active=True,
        is_dispensed=False,
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.get("/", response_model=list[OrderResponse])
async def list_orders(
    page: Pagination = Depends(pagination_params),
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """List orders with optional filtering.

    Phase A / Step 6: server-side cap is 200 rows per response.
    """
    query = db.query(MedicationOrder)

    if status:
        query = query.filter(MedicationOrder.status == _status_value(status))
    if patient_id:
        query = query.filter(MedicationOrder.patient_id == patient_id)

    orders = (
        query.order_by(MedicationOrder.created_at.desc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )
    return _flatten(orders)


@router.get("/device/{device_id}", response_model=OrderSyncResponse)
async def get_orders_for_device(
    device_id: str,
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get orders for a specific device, packaged for edge sync.

    The legacy response shape used camelCase keys (`orderId`, `medicationCode`,
    `quantityOrdered`, etc.) on a per-order dict inside `{orders: [...]}`. We
    keep that shape because the edge controller still pins to it.
    """
    from app.models.inventory import Inventory  # local import to avoid cycles

    inv_items = (
        db.query(Inventory)
        .filter(Inventory.device_id == device_id)
        .all()
    )
    item_by_med = {i.medication_id: i for i in inv_items}

    query = db.query(MedicationOrder)
    if since:
        try:
            since_dt = datetime.fromisoformat(since.replace("Z", "+00:00"))
            query = query.filter(MedicationOrder.updated_at >= since_dt)
        except ValueError:
            pass

    headers = query.all()
    orders_payload = []
    for header in headers:
        item = header.order_items[0] if header.order_items else None
        # Pick the bin location from the inventory record for this med
        bin_id = None
        if item is not None and item.medication_id in item_by_med:
            bin_id = item_by_med[item.medication_id].bin_location

        orders_payload.append(
            {
                "orderId": header.id,
                "patientId": header.patient_id,
                "patientName": None,
                "medicationCode": item.medication_id if item else None,
                "medicationName": None,
                "dosage": item.dosage if item else None,
                "route": item.route if item else None,
                "frequency": item.frequency if item else None,
                "prescribedBy": header.prescriber_name,
                "binId": bin_id,
                "quantityOrdered": item.quantity if item else 0,
                "quantityDispensed": item.quantity_dispensed if item else 0,
                "controlledLevel": "none",
                "status": header.status.value
                if hasattr(header.status, "value")
                else header.status,
                "instructions": item.instructions if item else None,
                "startTime": header.start_date.isoformat()
                if header.start_date
                else None,
                "endTime": header.end_date.isoformat() if header.end_date else None,
            }
        )

    return {
        "orders": orders_payload,
        "lastSyncTime": datetime.utcnow().isoformat(),
        "has_more": False,
    }


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get a specific order."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return project_order(order, order.order_items[0] if order.order_items else None)


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Create a new medication order with a single line item.

    Fields that don't map onto the two-table model cleanly (`patient_name`,
    `bin_id`, `drug_name`) are appended to `notes` so information isn't
    silently lost.
    """
    note_parts = []
    if order_data.patient_name:
        note_parts.append(f"patient_name={order_data.patient_name}")
    if order_data.drug_name:
        note_parts.append(f"drug_name={order_data.drug_name}")
    if order_data.bin_id:
        note_parts.append(f"bin_id={order_data.bin_id}")
    notes_value = " | ".join(note_parts) if note_parts else None

    two_person_required = order_data.controlled_level not in (None, "", "none")

    order = MedicationOrder(
        id=str(uuid.uuid4()),
        order_number=order_data.order_number,
        patient_id=order_data.patient_id,
        prescriber_name=order_data.prescribed_by,
        notes=notes_value,
        diagnosis=order_data.diagnosis,
        status=OrderStatus.PENDING,
        priority=_priority_value(order_data.priority),
        two_person_required=two_person_required,
        start_date=order_data.start_time,
        end_date=order_data.end_time,
    )

    db.add(order)
    db.flush()  # assigns order.id without committing yet

    if order_data.items:
        # Allow callers to pass explicit items; create one OrderItem per entry.
        for raw in order_data.items:
            db.add(OrderItem(order_id=order.id, **raw))
    else:
        db.add(
            OrderItem(
                id=str(uuid.uuid4()),
                order_id=order.id,
                medication_id=order_data.medication_code or "",
                dosage=order_data.dosage or "",
                quantity=max(order_data.quantity_ordered, 1),
                quantity_dispensed=0,
                frequency=order_data.frequency,
                route=order_data.route,
                instructions=order_data.instructions,
                is_active=True,
                is_dispensed=False,
            )
        )

    db.commit()
    db.refresh(order)

    return project_order(order, order.order_items[0] if order.order_items else None)


@router.patch("/{order_id}/dispense")
async def dispense_order(
    order_id: str,
    quantity: int,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Record dispensing from an order's first (and currently only) item."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not order.order_items:
        raise HTTPException(status_code=409, detail="Order has no line items")

    item = order.order_items[0]
    if item.quantity_dispensed + quantity > item.quantity:
        raise HTTPException(status_code=400, detail="Quantity exceeds order amount")

    item.quantity_dispensed += quantity
    item.is_dispensed = item.quantity_dispensed >= item.quantity
    item.updated_at = datetime.utcnow()

    if item.is_dispensed and len(order.order_items) == 1:
        order.status = OrderStatus.COMPLETED
        order.completed_at = datetime.utcnow()
    else:
        order.status = OrderStatus.PARTIALLY_DISPENSED

    order.updated_at = datetime.utcnow()
    db.commit()

    return {
        "status": "ok",
        "quantityDispensed": item.quantity_dispensed,
        "quantityRemaining": item.quantity - item.quantity_dispensed,
    }


@router.patch("/{order_id}/complete")
async def complete_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Mark an order and all its items as completed."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = OrderStatus.COMPLETED
    order.completed_at = datetime.utcnow()
    order.updated_at = datetime.utcnow()

    for item in order.order_items:
        item.quantity_dispensed = item.quantity
        item.is_dispensed = True
        item.updated_at = datetime.utcnow()

    db.commit()

    return {"status": "completed"}
