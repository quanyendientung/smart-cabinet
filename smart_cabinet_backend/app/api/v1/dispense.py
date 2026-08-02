"""Dispense event API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.dispense_event import DispenseEvent
from app.schemas.dispense import DispenseEventCreate, DispenseEventResponse, DispenseBatchCreate

router = APIRouter(prefix="/dispense-events", tags=["Dispense Events"])


@router.post("/upload")
async def upload_dispense_event(
    event: DispenseEventCreate,
    db: Session = Depends(get_db),
):
    """Upload a single dispense event from a device."""
    dispense_event = DispenseEvent(
        id=str(uuid.uuid4()),
        event_id=event.event_id,
        device_id=event.device_id,
        user_id=event.user_id,
        secondary_user_id=event.secondary_user_id,
        order_id=event.order_id,
        bin_id=event.bin_id,
        medication_code=event.medication_code,
        quantity=event.quantity,
        success=event.success,
        failure_reason=event.failure_reason,
        face_verified=event.face_verified,
        rfid_verified=True,  # Assumed verified if uploaded
        two_person_verified=event.two_person_verified,
        rfid_tags=event.rfid_tags,
        timestamp=datetime.utcnow(),
        synced_at=datetime.utcnow(),
    )
    
    db.add(dispense_event)
    db.commit()
    
    return {"status": "created", "id": dispense_event.id}


@router.post("/batch")
async def upload_dispense_events_batch(
    batch: DispenseBatchCreate,
    db: Session = Depends(get_db),
):
    """Upload multiple dispense events from a device."""
    created_ids = []
    
    for event in batch.events:
        dispense_event = DispenseEvent(
            id=str(uuid.uuid4()),
            event_id=event.event_id,
            device_id=event.device_id,
            user_id=event.user_id,
            secondary_user_id=event.secondary_user_id,
            order_id=event.order_id,
            bin_id=event.bin_id,
            medication_code=event.medication_code,
            quantity=event.quantity,
            success=event.success,
            failure_reason=event.failure_reason,
            face_verified=event.face_verified,
            rfid_verified=True,
            two_person_verified=event.two_person_verified,
            rfid_tags=event.rfid_tags,
            timestamp=datetime.utcnow(),
            synced_at=datetime.utcnow(),
        )
        db.add(dispense_event)
        created_ids.append(dispense_event.id)
    
    db.commit()
    
    return {"status": "created", "count": len(created_ids), "ids": created_ids}


@router.get("/", response_model=list[DispenseEventResponse])
async def list_dispense_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    device_id: Optional[str] = None,
    user_id: Optional[str] = None,
    order_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List dispense events with filtering."""
    query = db.query(DispenseEvent)
    
    if device_id:
        query = query.filter(DispenseEvent.device_id == device_id)
    if user_id:
        query = query.filter(DispenseEvent.user_id == user_id)
    if order_id:
        query = query.filter(DispenseEvent.order_id == order_id)
    if start_date:
        query = query.filter(DispenseEvent.timestamp >= start_date)
    if end_date:
        query = query.filter(DispenseEvent.timestamp <= end_date)
    
    events = query.order_by(DispenseEvent.timestamp.desc()).offset(skip).limit(limit).all()
    return events
