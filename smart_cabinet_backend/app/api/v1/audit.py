"""Audit event API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.audit import AuditLog
from app.schemas.audit import AuditEventCreate, AuditEventResponse, AuditBatchCreate

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.post("/events/upload")
async def upload_audit_event(
    event: AuditEventCreate,
    db: Session = Depends(get_db),
):
    """Upload a single audit event from a device."""
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        event_id=event.event_id or str(uuid.uuid4()),
        user_id=event.user_id,
        device_id=event.device_id,
        event_type=event.event_type,
        severity=event.severity,
        details=event.details,
        ip_address=event.ip_address,
        session_id=event.session_id,
        timestamp=datetime.utcnow(),
    )
    
    db.add(audit_log)
    db.commit()
    
    return {"status": "created", "id": audit_log.id}


@router.post("/events/batch")
async def upload_audit_events_batch(
    batch: AuditBatchCreate,
    db: Session = Depends(get_db),
):
    """Upload multiple audit events from a device."""
    created_ids = []
    
    for event in batch.events:
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            event_id=event.event_id or str(uuid.uuid4()),
            user_id=event.user_id,
            device_id=event.device_id,
            event_type=event.event_type,
            severity=event.severity,
            details=event.details,
            ip_address=event.ip_address,
            session_id=event.session_id,
            timestamp=datetime.utcnow(),
        )
        db.add(audit_log)
        created_ids.append(audit_log.id)
    
    db.commit()
    
    return {"status": "created", "count": len(created_ids), "ids": created_ids}


@router.get("/events", response_model=list[AuditEventResponse])
async def list_audit_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    device_id: Optional[str] = None,
    user_id: Optional[str] = None,
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    """List audit events with filtering."""
    query = db.query(AuditLog)
    
    if device_id:
        query = query.filter(AuditLog.device_id == device_id)
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if event_type:
        query = query.filter(AuditLog.event_type == event_type)
    if severity:
        query = query.filter(AuditLog.severity == severity)
    if start_date:
        query = query.filter(AuditLog.timestamp >= start_date)
    if end_date:
        query = query.filter(AuditLog.timestamp <= end_date)
    
    events = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    return events
