"""Order management API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.order import MedicationOrder, OrderStatus
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse, OrderSyncResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("/", response_model=list[OrderResponse])
async def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    device_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List orders with optional filtering."""
    query = db.query(MedicationOrder)
    
    if status:
        query = query.filter(MedicationOrder.status == status)
    if patient_id:
        query = query.filter(MedicationOrder.patient_id == patient_id)
    if device_id:
        query = query.filter(MedicationOrder.device_id == device_id)
    
    orders = query.order_by(MedicationOrder.created_at.desc()).offset(skip).limit(limit).all()
    return orders


@router.get("/device/{device_id}", response_model=dict)
async def get_orders_for_device(
    device_id: str,
    since: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get orders for a specific device."""
    query = db.query(MedicationOrder).filter(MedicationOrder.device_id == device_id)
    
    if since:
        since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
        query = query.filter(MedicationOrder.updated_at >= since_dt)
    
    orders = query.all()
    
    return {
        "orders": [
            {
                "orderId": o.id,
                "patientId": o.patient_id,
                "patientName": o.patient_name,
                "medicationCode": o.drug_code,
                "medicationName": o.drug_name,
                "dosage": o.dosage,
                "route": o.route,
                "frequency": o.frequency,
                "prescribedBy": o.prescribed_by,
                "binId": o.bin_id,
                "quantityOrdered": o.quantity_ordered,
                "quantityDispensed": o.quantity_dispensed,
                "controlledLevel": o.controlled_level,
                "status": o.status.value if hasattr(o.status, 'value') else o.status,
                "instructions": o.instructions,
                "startTime": o.start_time.isoformat() if o.start_time else None,
                "endTime": o.end_time.isoformat() if o.end_time else None,
            }
            for o in orders
        ],
        "lastSyncTime": datetime.utcnow().isoformat()
    }


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get a specific order."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Create a new medication order."""
    order = MedicationOrder(
        id=str(uuid.uuid4()),
        order_number=order_data.order_number,
        patient_id=order_data.patient_id,
        patient_name=order_data.patient_name,
        medication_id=None,
        drug_code=order_data.medication_code,
        drug_name=order_data.drug_name,
        dosage=order_data.dosage,
        route=order_data.route,
        frequency=order_data.frequency,
        prescribed_by=order_data.prescribed_by,
        bin_id=order_data.bin_id,
        quantity_ordered=order_data.quantity_ordered,
        quantity_remaining=order_data.quantity_ordered,
        controlled_level=order_data.controlled_level,
        instructions=order_data.instructions,
        start_time=order_data.start_time,
        end_time=order_data.end_time,
        status=OrderStatus.PENDING,
    )
    
    db.add(order)
    db.commit()
    db.refresh(order)
    
    return order


@router.patch("/{order_id}/dispense")
async def dispense_order(
    order_id: str,
    quantity: int,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Record dispensing from an order."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.quantity_dispensed + quantity > order.quantity_ordered:
        raise HTTPException(status_code=400, detail="Quantity exceeds order amount")
    
    order.quantity_dispensed += quantity
    order.quantity_remaining = order.quantity_ordered - order.quantity_dispensed
    
    if order.quantity_dispensed >= order.quantity_ordered:
        order.status = OrderStatus.COMPLETED
        order.dispensed_at = datetime.utcnow()
    else:
        order.status = OrderStatus.PARTIAL
    
    order.updated_at = datetime.utcnow()
    
    db.commit()
    
    return {"status": "ok", "quantityDispensed": order.quantity_dispensed}


@router.patch("/{order_id}/complete")
async def complete_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """Mark an order as completed."""
    order = db.query(MedicationOrder).filter(MedicationOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order.status = OrderStatus.COMPLETED
    order.dispensed_at = datetime.utcnow()
    order.updated_at = datetime.utcnow()
    
    db.commit()
    
    return {"status": "completed"}
