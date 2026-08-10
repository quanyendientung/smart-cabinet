"""Dispense event API endpoints.

Phase A / Step 5 changes
------------------------
* ``/upload`` and ``/batch`` now require a device-scoped JWT (decoded
  sub must match the ``device_id`` on the event(s)). Audit 1 CRIT #5:
  previously these endpoints were completely unauthenticated, which
  let any caller inject fabricated dispense events into the audit
  trail. Each successful upload now emits a ``dispense.uploaded``
  audit event.
* ``/`` (list) is now restricted to pharmacist-or-admin because
  dispense events reference patient + medication intake and could be
  abused to exfiltrate that information set.
"""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.api.v1.devices import require_device_jwt
from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.permissions import require_pharmacist_or_admin
from app.core.security import get_current_user_id
from app.models.device import Device
from app.models.dispense_event import DispenseEvent
from app.models.user import User
from app.schemas.dispense import DispenseEventCreate, DispenseEventResponse, DispenseBatchCreate
from app.services.audit import record_audit_event

router = APIRouter(prefix="/dispense-events", tags=["Dispense Events"])


def _client_ip(request: Request) -> Optional[str]:
    """Best-effort client IP - prefer the X-Forwarded-For header."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def _check_device_match(device: Device, event_device_id: str) -> None:
    """Reject 403 if the JWT's device and the event's device_id differ."""
    if event_device_id and device.id != event_device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="device_id cannot differ from token subject",
        )


@router.post("/upload")
async def upload_dispense_event(
    event: DispenseEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    device: Device = Depends(require_device_jwt),
):
    """Upload a single dispense event from a device.

    Requires a device-scoped JWT issued by ``/auth/device``. The
    ``device_id`` on the inbound event must match the JWT ``sub`` -
    a device cannot post events on behalf of any other cabinet.
    """
    _check_device_match(device, event.device_id)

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
    db.flush()
    record_audit_event(
        db,
        event_type="dispense.uploaded",
        device_id=device.id,
        severity="INFO" if event.success else "WARNING",
        details={
            "event_id": event.event_id,
            "order_id": event.order_id,
            "medication_code": event.medication_code,
            "quantity": event.quantity,
            "success": event.success,
        },
        ip_address=_client_ip(request),
    )

    # Phase B / Step 1: surface dispense failures and multi-unit
    # dispenses to the pharmacist bell.
    try:
        from app.services.alert_rules import emit_dispense_completed
        emit_dispense_completed(
            db,
            dispense_event_id=dispense_event.id,
            device_id=event.device_id,
            user_id=event.user_id,
            medication_code=event.medication_code,
            quantity=event.quantity,
            success=event.success,
        )
    except Exception as _alert_exc:  # pragma: no cover - best effort
        import logging as _logging
        _logging.getLogger(__name__).warning(
            "dispense alert failed: %s", _alert_exc
        )

    db.commit()

    return {"status": "created", "id": dispense_event.id}


@router.post("/batch")
async def upload_dispense_events_batch(
    batch: DispenseBatchCreate,
    request: Request,
    db: Session = Depends(get_db),
    device: Device = Depends(require_device_jwt),
):
    """Upload multiple dispense events from a device.

    All events in the batch must reference the same ``device_id`` as
    the JWT subject. The batch is rejected as a whole if any event
    violates this rule - we don't want to partially-accept a batch.
    """
    for event in batch.events:
        _check_device_match(device, event.device_id)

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

    record_audit_event(
        db,
        event_type="dispense.batch_uploaded",
        device_id=device.id,
        severity="INFO",
        details={"count": len(created_ids)},
        ip_address=_client_ip(request),
    )
    db.commit()

    return {"status": "created", "count": len(created_ids), "ids": created_ids}


@router.get("/", response_model=list[DispenseEventResponse])
async def list_dispense_events(
    page: Pagination = Depends(pagination_params),
    device_id: Optional[str] = None,
    user_id: Optional[str] = None,
    order_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_pharmacist_or_admin),
):
    """List dispense events with filtering.

    Restricted to pharmacist-or-admin because the payload reveals
    which patients received which controlled medications.

    Phase A / Step 6: server-side cap is 200 rows per response.
    """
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

    events = (
        query.order_by(DispenseEvent.timestamp.desc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )
    return events
