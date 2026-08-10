"""Audit event API endpoints.

Phase A / Step 5 changes
------------------------
* ``/events/upload`` and ``/events/batch`` now require either a
  device-scoped JWT (device-id must match event) OR an admin user
  token. Audit 1 CRIT #5: previously these endpoints were completely
  unauthenticated, which allowed fabricated audit-trail entries to
  be inserted at will.
* ``/events`` (list) is now admin-only because audit logs are tamper-
  sensitive and contain PHI-adjacent metadata.
* Each successful upload emits a ``audit.uploaded`` event for
  end-to-end traceability.
"""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.api.v1.devices import require_device_jwt
from app.core.database import get_db
from app.core.pagination import Pagination, pagination_params
from app.core.permissions import require_admin
from app.core.security import decode_token, get_current_user_id, oauth2_scheme
from app.models.audit import AuditLog
from app.models.device import Device
from app.models.user import User
from app.schemas.audit import AuditEventCreate, AuditEventResponse, AuditBatchCreate
from app.services.audit import record_audit_event

router = APIRouter(prefix="/audit", tags=["Audit"])


def _client_ip(request: Request) -> Optional[str]:
    """Best-effort client IP - prefer the X-Forwarded-For header."""
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


class _AuditUploader:
    """Lightweight resolver: caller is either a registered Device or an Admin.

    Returns a tuple ``(kind, identifier)`` where ``kind`` is ``"device"``
    or ``"admin"`` and ``identifier`` is the device id or admin user id
    respectively. Raises 401 if neither.
    """

    def __init__(
        self,
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db),
    ):
        self.db = db
        payload = decode_token(token)
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        kind = payload.get("type")
        sub = payload.get("sub")
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token missing subject",
            )
        if kind == "device":
            device = (
                db.query(Device).filter(Device.id == sub).first()
            )
            if device is None or not device.is_registered:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Device not registered",
                )
            if device.status not in ("online", "active"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Device is not activated",
                )
            self.kind = "device"
            self.identifier = device.id
            self.device = device
        else:
            from app.models.user import EntityStatus

            user = db.query(User).filter(User.id == sub).first()
            if user is None or user.status != EntityStatus.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is not active",
                )
            # Only admins may upload audit events from a user token.
            role_value = (
                user.role.value if hasattr(user.role, "value") else str(user.role)
            )
            if role_value != "administrator":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only administrators or devices may upload audit events",
                )
            self.kind = "admin"
            self.identifier = user.id
            self.user = user


def _check_device_match(device: Device, event_device_id: str) -> None:
    """Reject 403 if the JWT's device and the event's device_id differ.

    Only invoked when *uploader* is a device.
    """
    if event_device_id and device.id != event_device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="device_id cannot differ from token subject",
        )


@router.post("/events/upload")
async def upload_audit_event(
    event: AuditEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    uploader: _AuditUploader = Depends(),
):
    """Upload a single audit event.

    The caller must be either a device (via ``/auth/device`` JWT) or an
    administrator. Device callers may only upload events for their own
    ``device_id``.
    """
    if uploader.kind == "device":
        _check_device_match(uploader.device, event.device_id)

    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        event_id=str(uuid.uuid4()),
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
    db.flush()
    record_audit_event(
        db,
        event_type="audit.uploaded",
        device_id=event.device_id,
        user_id=uploader.identifier if uploader.kind == "admin" else None,
        severity="INFO",
        details={
            "uploaded_event_type": event.event_type,
            "uploaded_event_id": audit_log.event_id,
            "uploader": uploader.kind,
        },
        ip_address=_client_ip(request),
    )
    db.commit()

    return {"status": "created", "id": audit_log.id}


@router.post("/events/batch")
async def upload_audit_events_batch(
    batch: AuditBatchCreate,
    request: Request,
    db: Session = Depends(get_db),
    uploader: _AuditUploader = Depends(),
):
    """Upload multiple audit events.

    Same authentication contract as the single-upload endpoint. If a
    device is uploading, every event in the batch must reference the
    same ``device_id`` as the JWT subject; the batch is rejected as a
    whole otherwise.
    """
    if uploader.kind == "device":
        for event in batch.events:
            _check_device_match(uploader.device, event.device_id)

    created_ids = []
    for event in batch.events:
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            event_id=str(uuid.uuid4()),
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

    record_audit_event(
        db,
        event_type="audit.batch_uploaded",
        device_id=None,
        user_id=uploader.identifier if uploader.kind == "admin" else None,
        severity="INFO",
        details={
            "count": len(created_ids),
            "uploader": uploader.kind,
        },
        ip_address=_client_ip(request),
    )
    db.commit()

    return {"status": "created", "count": len(created_ids), "ids": created_ids}


@router.get("/events", response_model=list[AuditEventResponse])
async def list_audit_events(
    page: Pagination = Depends(pagination_params),
    device_id: Optional[str] = None,
    user_id: Optional[str] = None,
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_admin),
):
    """List audit events. Admin-only.

    Audit logs are tamper-sensitive and contain PHI-adjacent metadata
    (who did what to which patient via which device). Restricting read
    to administrators ensures we don't accidentally hand them to a
    nurse or a maintenance account.

    Phase A / Step 6: server-side cap is 200 rows per response to
    keep bulk-export within a reviewable size.
    """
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

    events = (
        query.order_by(AuditLog.timestamp.desc())
        .offset(page.skip)
        .limit(page.limit)
        .all()
    )
    return events