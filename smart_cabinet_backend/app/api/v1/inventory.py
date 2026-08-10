"""Inventory management API endpoints."""

from datetime import date, datetime, timedelta
from typing import Optional, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.security import get_current_user_id
from app.models import Inventory, Medication, Device
from app.schemas.inventory import (
    InventoryCreate, InventoryUpdate, InventoryResponse,
    InventoryAdjustRequest, InventoryListResponse,
    LowStockAlert, ExpirationAlert
)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def _enrich_inventory(item: Inventory) -> dict:
    """Serialize an Inventory model row, enriching with joined names."""
    return {
        **{
            k: getattr(item, k)
            for k in [
                "id", "medication_id", "device_id", "quantity",
                "minimum_quantity", "maximum_quantity", "lot_number",
                "expiration_date", "bin_location", "unit_cost",
                "is_active", "is_reserved", "stock_status",
                "is_expiring_soon", "days_until_expiry",
                "created_at", "updated_at", "last_restocked_at",
            ]
        },
        "medication_name": item.medication.drug_name if item.medication else None,
        "device_name": item.device.device_name if item.device else None,
    }


@router.get("/", response_model=InventoryListResponse)
async def list_inventory(
    page: Pagination = Depends(pagination_params),
    device_id: Optional[str] = Query(None),
    medication_id: Optional[str] = Query(None),
    stock_status: Optional[str] = Query(None, description="Filter by stock status: normal, low, critical, out_of_stock"),
    drug_class: Optional[str] = Query(None),
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """List inventory with optional filtering.

    Phase A / Step 6: server-side cap is 200 rows per response.
    """
    query = db.query(Inventory).join(Medication)

    if device_id:
        query = query.filter(Inventory.device_id == device_id)
    if medication_id:
        query = query.filter(Inventory.medication_id == medication_id)
    if drug_class:
        query = query.filter(Medication.drug_class == drug_class)
    if not include_inactive:
        query = query.filter(Inventory.is_active == True)
    if stock_status:
        if stock_status == "out_of_stock":
            query = query.filter(Inventory.quantity <= 0)
        elif stock_status == "critical":
            query = query.filter(
                Inventory.quantity > 0,
                Inventory.quantity <= Inventory.minimum_quantity * 0.5
            )
        elif stock_status == "low":
            query = query.filter(
                Inventory.quantity > Inventory.minimum_quantity * 0.5,
                Inventory.quantity <= Inventory.minimum_quantity
            )
        elif stock_status == "normal":
            query = query.filter(Inventory.quantity > Inventory.minimum_quantity)

    total = query.count()
    inventory_items = query.offset(page.skip).limit(page.limit).all()

    # Calculate counts
    low_stock_count = db.query(Inventory).filter(
        Inventory.is_active == True,
        Inventory.quantity <= Inventory.minimum_quantity
    ).count()

    expiring_count = db.query(Inventory).filter(
        Inventory.is_active == True,
        Inventory.expiration_date.isnot(None),
        Inventory.expiration_date <= date.today() + timedelta(days=90),
        Inventory.expiration_date >= date.today()
    ).count() if True else 0

    return InventoryListResponse(
        inventory=[_enrich_inventory(item) for item in inventory_items],
        total=total,
        low_stock_count=low_stock_count,
        expiring_count=expiring_count
    )


@router.get("/alerts/low-stock", response_model=List[LowStockAlert])
async def get_low_stock_alerts(
    device_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get all items below minimum stock level."""
    query = db.query(Inventory).join(Medication).outerjoin(Device).filter(
        Inventory.is_active == True,
        Inventory.quantity <= Inventory.minimum_quantity
    )

    if device_id:
        query = query.filter(Inventory.device_id == device_id)

    items = query.all()

    alerts = []
    for item in items:
        alerts.append(LowStockAlert(
            medication_id=item.medication_id,
            medication_name=item.medication.drug_name if item.medication else "",
            current_quantity=item.quantity,
            minimum_quantity=item.minimum_quantity,
            shortage=item.minimum_quantity - item.quantity,
            reorder_quantity=(item.maximum_quantity or item.minimum_quantity * 2) - item.quantity,
            expiration_date=item.expiration_date,
            device_location=item.device.location if item.device else None
        ))

    return alerts


@router.get("/alerts/expiring", response_model=List[ExpirationAlert])
async def get_expiring_alerts(
    days: int = Query(90, ge=1, le=365),
    device_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get medications expiring within specified days."""
    cutoff = date.today() + timedelta(days=days)

    query = db.query(Inventory).join(Medication).outerjoin(Device).filter(
        Inventory.is_active == True,
        Inventory.expiration_date.isnot(None),
        Inventory.expiration_date <= cutoff,
        Inventory.expiration_date >= date.today()
    )

    if device_id:
        query = query.filter(Inventory.device_id == device_id)

    items = query.order_by(Inventory.expiration_date).all()

    alerts = []
    for item in items:
        alerts.append(ExpirationAlert(
            medication_id=item.medication_id,
            medication_name=item.medication.drug_name if item.medication else "",
            lot_number=item.lot_number,
            current_quantity=item.quantity,
            expiration_date=item.expiration_date,
            days_until_expiry=(item.expiration_date - date.today()).days,
            device_location=item.device.location if item.device else None
        ))

    return alerts


@router.get("/{inventory_id}", response_model=InventoryResponse)
async def get_inventory(
    inventory_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Get specific inventory item."""
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found"
        )

    return {
        **{
            k: getattr(item, k)
            for k in [
                "id", "medication_id", "device_id", "quantity",
                "minimum_quantity", "maximum_quantity", "lot_number",
                "expiration_date", "bin_location", "unit_cost",
                "is_active", "is_reserved", "stock_status",
                "is_expiring_soon", "days_until_expiry",
                "created_at", "updated_at", "last_restocked_at",
            ]
        },
        "medication_name": item.medication.drug_name if item.medication else None,
        "device_name": item.device.device_name if item.device else None,
    }


@router.post("/", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_inventory(
    inventory_data: InventoryCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Create a new inventory entry."""
    # Verify medication exists
    medication = db.query(Medication).filter(
        Medication.id == inventory_data.medication_id
    ).first()
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Medication not found"
        )

    # Verify device exists if provided
    if inventory_data.device_id:
        device = db.query(Device).filter(Device.id == inventory_data.device_id).first()
        if not device:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Device not found"
            )

    inventory = Inventory(
        id=str(uuid.uuid4()),
        medication_id=inventory_data.medication_id,
        device_id=inventory_data.device_id,
        quantity=inventory_data.quantity,
        minimum_quantity=inventory_data.minimum_quantity,
        maximum_quantity=inventory_data.maximum_quantity,
        lot_number=inventory_data.lot_number,
        expiration_date=inventory_data.expiration_date,
        bin_location=inventory_data.bin_location,
        unit_cost=inventory_data.unit_cost,
    )

    db.add(inventory)
    db.flush()

    # Phase B / Step 1: fire low-stock + expiring-soon alerts for
    # new rows that are already below par or close to expiry.
    try:
        from app.services.alert_rules import emit_low_stock, emit_expiring
        emit_low_stock(
            db,
            medication_id=medication.id,
            medication_name=medication.drug_name,
            current_quantity=inventory.quantity,
            minimum_quantity=inventory.minimum_quantity,
            device_id=inventory.device_id,
            device_name=device.device_name if device else None,
        )
        days_until = (
            (inventory.expiration_date - datetime.utcnow().date()).days
            if inventory.expiration_date
            else None
        )
        emit_expiring(
            db,
            medication_id=medication.id,
            medication_name=medication.drug_name,
            lot_number=inventory.lot_number,
            current_quantity=inventory.quantity,
            days_until_expiry=days_until,
            device_name=device.device_name if device else None,
        )
    except Exception as _alert_exc:  # pragma: no cover - best effort
        import logging as _logging
        _logging.getLogger(__name__).warning(
            "inventory create alert failed: %s", _alert_exc
        )

    db.commit()
    db.refresh(inventory)

    return _enrich_inventory(inventory)


@router.put("/{inventory_id}", response_model=InventoryResponse)
async def update_inventory(
    inventory_id: str,
    inventory_data: InventoryUpdate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Update an inventory item."""
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found"
        )

    update_data = inventory_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)

    db.commit()
    db.refresh(item)

    return _enrich_inventory(item)


@router.post("/{inventory_id}/adjust", response_model=InventoryResponse)
async def adjust_inventory(
    inventory_id: str,
    adjustment_data: InventoryAdjustRequest,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Adjust inventory quantity (restock, return, waste)."""
    from app.models.audit import AuditLog

    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found"
        )

    new_quantity = item.quantity + adjustment_data.adjustment

    if new_quantity < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adjustment would result in negative quantity"
        )

    old_quantity = item.quantity
    item.quantity = new_quantity

    # Update lot/expiration if restocking
    if adjustment_data.adjustment > 0:
        if adjustment_data.lot_number:
            item.lot_number = adjustment_data.lot_number
        if adjustment_data.expiration_date:
            item.expiration_date = adjustment_data.expiration_date
        item.last_restocked_at = datetime.utcnow()

    # Log the adjustment
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        event_id=str(uuid.uuid4()),
        user_id=current_user_id,
        event_type="INVENTORY_ADJUSTMENT",
        severity="INFO",
        details={
            "inventory_id": inventory_id,
            "medication_id": item.medication_id,
            "old_quantity": old_quantity,
            "adjustment": adjustment_data.adjustment,
            "new_quantity": new_quantity,
            "reason": adjustment_data.reason,
            "notes": adjustment_data.notes,
        }
    )
    db.add(audit_log)

    # Phase B / Step 1: surface low-stock alert in the bell when
    # the new quantity drops below the medication's minimum. The
    # rule itself deduplicates so re-firing the adjust endpoint
    # doesn't spam the bell.
    try:
        from app.services.alert_rules import emit_low_stock
        emit_low_stock(
            db,
            medication_id=item.medication_id,
            medication_name=item.medication.drug_name if item.medication else None,
            current_quantity=new_quantity,
            minimum_quantity=item.minimum_quantity,
            device_id=item.device_id,
            device_name=item.device.device_name if item.device else None,
        )
    except Exception as _alert_exc:  # pragma: no cover - best effort
        import logging as _logging
        _logging.getLogger(__name__).warning(
            "low-stock alert failed: %s", _alert_exc
        )

    db.commit()
    db.refresh(item)

    return _enrich_inventory(item)


@router.delete("/{inventory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inventory(
    inventory_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    """Soft delete an inventory item."""
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found"
        )

    item.is_active = False
    db.commit()

    return None
