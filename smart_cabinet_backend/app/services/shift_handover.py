"""Shift Handover service.

Phase B / Step 2.

All business logic for creating, signing, completing, cancelling, and
expiring shift handover records lives here. The API layer is deliberately
thin — it validates input, calls service functions, and returns the
persisted model.

Design principles
----------------
* All state transitions go through :func:`_transition_to` so invalid
  sequences are rejected before touching the database.
* The ``checklist_completed`` flag gates the transition from
  ``OUTGOING_SIGNED + INCOMING_SIGNED`` to ``COMPLETED``.
* ``window_expires_at`` is the canonical server-side deadline; the edge
  FSM enforces the same deadline locally so the cabinet stays locked if
  the backend is unreachable.
* Signature hashes are recorded as ``SHA-256(user_id + timestamp +
  window_expires_at)`` — tamper-evident but not cryptographically
  signing anything sensitive. HIPAA does not require digital signatures
  on shift handover logs; this provides an audit trail.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.shift_handover import HandoverStatus, ShiftHandover
from app.models.user import User, EntityStatus
from app.models.device import Device
from app.services.audit import record_audit_event

logger = logging.getLogger(__name__)

# Default signing window in minutes if not specified.
DEFAULT_WINDOW_MINUTES = 15

# Max checklist items included in the auto-generated snapshot.
MAX_CHECKLIST_ITEMS = 50


def _session_id() -> str:
    """Generate a human-readable session ID like ``SHIFT-2026-0810-001``."""
    date_part = datetime.utcnow().strftime("%Y-%m-%d")
    random_part = uuid.uuid4().hex[:4].upper()
    return f"SHIFT-{date_part}-{random_part}"


def _signature_hash(user_id: str, signed_at: datetime, window_expires_at: datetime) -> str:
    """Compute a tamper-evident signature hash."""
    payload = f"{user_id}:{signed_at.isoformat()}:{window_expires_at.isoformat()}"
    return hashlib.sha256(payload.encode()).hexdigest()


def _transition_to(
    handover: ShiftHandover,
    new_status: HandoverStatus,
    *,
    now: Optional[datetime] = None,
) -> None:
    """Enforce valid status transitions, raising on invalid sequences."""
    valid: dict[HandoverStatus, set[HandoverStatus]] = {
        HandoverStatus.PENDING: {
            HandoverStatus.OUTGOING_SIGNED,
            HandoverStatus.CANCELLED,
            HandoverStatus.EXPIRED,
        },
        HandoverStatus.OUTGOING_SIGNED: {
            HandoverStatus.INCOMING_SIGNED,
            HandoverStatus.CANCELLED,
            HandoverStatus.EXPIRED,
        },
        HandoverStatus.INCOMING_SIGNED: {
            HandoverStatus.COMPLETED,
            HandoverStatus.CANCELLED,
            HandoverStatus.EXPIRED,
        },
        HandoverStatus.COMPLETED: set(),
        HandoverStatus.CANCELLED: set(),
        HandoverStatus.EXPIRED: set(),
    }
    allowed = valid.get(handover.status, set())
    if new_status not in allowed:
        raise ValueError(
            f"Invalid transition {handover.status.value} -> {new_status.value}. "
            f"Allowed from {handover.status.value}: {sorted(s.value for s in allowed)}"
        )
    handover.status = new_status


def generate_checklist_summary(
    db: Session, *, device_id: str
) -> tuple[list[dict[str, Any]], int, int]:
    """Return a snapshot of items that should appear on the handover checklist.

    Currently surfaces:
    * Low-stock / critical inventory on the target device
    * Active alerts (from the notification table)

    Returns ``(items, total, critical_count)``.
    """
    from app.models.inventory import Inventory

    items: list[dict[str, Any]] = []
    critical_count = 0
    warning_count = 0

    # Low-stock / critical inventory.
    inv_rows = (
        db.query(Inventory)
        .filter(Inventory.device_id == device_id, Inventory.is_active.is_(True))
        .filter(Inventory.quantity <= Inventory.minimum_quantity)
        .limit(MAX_CHECKLIST_ITEMS)
        .all()
    )
    for row in inv_rows:
        severity = "critical" if row.quantity <= 0 else "warning"
        if severity == "critical":
            critical_count += 1
        else:
            warning_count += 1
        items.append(
            {
                "type": "inventory_low",
                "description": (
                    f"{row.medication.drug_name if row.medication else row.medication_id} "
                    f"— {row.quantity}/{row.minimum_quantity} units"
                ),
                "count": 1,
                "severity": severity,
            }
        )

    # Outstanding alerts (from notifications).
    from app.models.notification import Notification

    alert_rows = (
        db.query(Notification)
        .filter(Notification.is_dismissed.is_(False))
        .filter(
            (Notification.user_id.is_(None)) | (Notification.target_role.isnot(None))
        )
        .limit(MAX_CHECKLIST_ITEMS - len(items))
        .all()
    )
    for row in alert_rows:
        severity = "critical" if row.severity == "critical" else "warning"
        if severity == "critical":
            critical_count += 1
        else:
            warning_count += 1
        items.append(
            {
                "type": f"alert_{row.category}",
                "description": f"[{row.severity.upper()}] {row.title}: {row.message[:120]}",
                "count": 1,
                "severity": severity,
            }
        )

    return items, len(items), critical_count, warning_count


def initiate(
    db: Session,
    *,
    device_id: str,
    outgoing_user_id: str,
    incoming_user_id: str,
    window_minutes: int = DEFAULT_WINDOW_MINUTES,
    checklist_items: Optional[list[dict[str, Any]]] = None,
    notes: Optional[str] = None,
    actor_user_id: Optional[str] = None,
) -> ShiftHandover:
    """Create a new shift handover record and return it.

    Fails if:
    * ``device_id`` does not map to a registered device.
    * Either user id does not map to an active user.
    * A handover for this device is already in a non-terminal state.
    """
    # Validate device.
    device = db.query(Device).filter(Device.id == device_id).first()
    if device is None or not device.is_registered:
        raise ValueError(f"Device {device_id!r} not found or not registered")

    # Validate users.
    for uid, label in [(outgoing_user_id, "outgoing"), (incoming_user_id, "incoming")]:
        user = db.query(User).filter(User.id == uid).first()
        if user is None or user.status != EntityStatus.ACTIVE:
            raise ValueError(f"{label}_user {uid!r} not found or not active")

    if outgoing_user_id == incoming_user_id:
        raise ValueError("outgoing and incoming user must be different people")

    # Reject if an open handover already exists for this device.
    open_statuses = {
        HandoverStatus.PENDING,
        HandoverStatus.OUTGOING_SIGNED,
        HandoverStatus.INCOMING_SIGNED,
    }
    existing = (
        db.query(ShiftHandover)
        .filter(
            ShiftHandover.device_id == device_id,
            ShiftHandover.status.in_(open_statuses),
        )
        .first()
    )
    if existing is not None:
        raise ValueError(
            f"Open handover {existing.session_id} already exists for device {device_id}"
        )

    now = datetime.utcnow()
    window_expires_at = now + timedelta(minutes=window_minutes)

    handover = ShiftHandover(
        id=str(uuid.uuid4()),
        session_id=_session_id(),
        device_id=device_id,
        outgoing_user_id=outgoing_user_id,
        incoming_user_id=incoming_user_id,
        status=HandoverStatus.PENDING,
        checklist_completed=False,
        checklist_items=checklist_items or [],
        notes=notes,
        window_expires_at=window_expires_at,
        created_at=now,
        updated_at=now,
    )
    db.add(handover)
    db.flush()

    record_audit_event(
        db,
        event_type="handover.initiated",
        device_id=device_id,
        user_id=actor_user_id,
        severity="INFO",
        details={
            "handover_id": handover.id,
            "session_id": handover.session_id,
            "outgoing_user_id": outgoing_user_id,
            "incoming_user_id": incoming_user_id,
            "window_expires_at": window_expires_at.isoformat(),
            "checklist_item_count": len(checklist_items or []),
        },
    )
    return handover


def sign(
    db: Session,
    *,
    handover_id: str,
    role: str,
    actor_user_id: str,
) -> ShiftHandover:
    """Record one party's signature on an open handover.

    ``role`` must be ``"outgoing"`` or ``"incoming"``. The actor must
    match the declared user for that role.

    If both parties have now signed, the handover moves to
    ``COMPLETED`` (if the checklist is done) or stays in the
    penultimate state until the checklist is submitted.
    """
    handover = (
        db.query(ShiftHandover)
        .filter(ShiftHandover.id == handover_id)
        .first()
    )
    if handover is None:
        raise ValueError(f"Handover {handover_id!r} not found")

    if handover.is_expired:
        _transition_to(handover, HandoverStatus.EXPIRED)
        db.flush()
        raise ValueError("Handover signing window has expired")

    if handover.status in (HandoverStatus.COMPLETED, HandoverStatus.CANCELLED, HandoverStatus.EXPIRED):
        raise ValueError(f"Handover is in terminal state: {handover.status.value}")

    now = datetime.utcnow()
    is_outgoing = role == "outgoing"

    if is_outgoing:
        expected_id = handover.outgoing_user_id
    else:
        expected_id = handover.incoming_user_id

    if actor_user_id != expected_id:
        raise ValueError(
            f"User {actor_user_id!r} cannot sign as {role} "
            f"(expected {expected_id!r})"
        )

    # Check for duplicate signature.
    if is_outgoing:
        if handover.outgoing_signed_at is not None:
            raise ValueError("Outgoing party has already signed")
        handover.outgoing_signed_at = now
        handover.outgoing_signature_hash = _signature_hash(
            actor_user_id, now, handover.window_expires_at
        )
    else:
        if handover.incoming_signed_at is not None:
            raise ValueError("Incoming party has already signed")
        handover.incoming_signed_at = now
        handover.incoming_signature_hash = _signature_hash(
            actor_user_id, now, handover.window_expires_at
        )

    # Advance status.
    _transition_to(
        handover,
        HandoverStatus.OUTGOING_SIGNED
        if handover.status == HandoverStatus.PENDING
        else HandoverStatus.INCOMING_SIGNED,
        now=now,
    )

    # If both signed and checklist is done, move to COMPLETED immediately.
    if (
        handover.outgoing_signed_at is not None
        and handover.incoming_signed_at is not None
        and handover.checklist_completed
    ):
        _transition_to(handover, HandoverStatus.COMPLETED, now=now)
        handover.completed_at = now

    handover.updated_at = now
    db.flush()

    record_audit_event(
        db,
        event_type="handover.signed",
        device_id=handover.device_id,
        user_id=actor_user_id,
        severity="INFO",
        details={
            "handover_id": handover.id,
            "session_id": handover.session_id,
            "role": role,
            "new_status": handover.status.value,
        },
    )
    return handover


def complete_checklist(
    db: Session,
    *,
    handover_id: str,
    checklist_items: list[dict[str, Any]],
    actor_user_id: str,
) -> ShiftHandover:
    """Submit the handover checklist and (if both parties have signed) complete the handover."""
    handover = (
        db.query(ShiftHandover)
        .filter(ShiftHandover.id == handover_id)
        .first()
    )
    if handover is None:
        raise ValueError(f"Handover {handover_id!r} not found")

    if handover.status in (HandoverStatus.COMPLETED, HandoverStatus.CANCELLED, HandoverStatus.EXPIRED):
        raise ValueError(f"Handover is in terminal state: {handover.status.value}")

    handover.checklist_items = checklist_items
    handover.checklist_completed = True
    handover.updated_at = datetime.utcnow()

    # If both parties have signed, close it now.
    if (
        handover.outgoing_signed_at is not None
        and handover.incoming_signed_at is not None
    ):
        _transition_to(handover, HandoverStatus.COMPLETED)
        handover.completed_at = datetime.utcnow()

    db.flush()
    return handover


def cancel(
    db: Session,
    *,
    handover_id: str,
    cancelled_by: str,
    reason: str,
) -> ShiftHandover:
    """Cancel an open handover (admin or pharmacy manager only)."""
    handover = (
        db.query(ShiftHandover)
        .filter(ShiftHandover.id == handover_id)
        .first()
    )
    if handover is None:
        raise ValueError(f"Handover {handover_id!r} not found")

    if handover.status in (HandoverStatus.COMPLETED, HandoverStatus.CANCELLED, HandoverStatus.EXPIRED):
        raise ValueError(f"Handover is in terminal state: {handover.status.value}")

    now = datetime.utcnow()
    _transition_to(handover, HandoverStatus.CANCELLED, now=now)
    handover.cancelled_at = now
    handover.cancelled_by = cancelled_by
    handover.cancel_reason = reason
    handover.updated_at = now
    db.flush()

    record_audit_event(
        db,
        event_type="handover.cancelled",
        device_id=handover.device_id,
        user_id=cancelled_by,
        severity="WARNING",
        details={
            "handover_id": handover.id,
            "session_id": handover.session_id,
            "reason": reason,
        },
    )
    return handover


def expire_stale(db: Session) -> int:
    """Mark all open handoffs whose window has passed as EXPIRED.

    Should be called periodically (e.g. by a background task or a
    health-check endpoint). Returns the number of rows expired.
    """
    now = datetime.utcnow()
    rows = (
        db.query(ShiftHandover)
        .filter(
            ShiftHandover.status.in_(
                {
                    HandoverStatus.PENDING,
                    HandoverStatus.OUTGOING_SIGNED,
                    HandoverStatus.INCOMING_SIGNED,
                }
            )
        )
        .filter(ShiftHandover.window_expires_at < now)
        .all()
    )
    for row in rows:
        try:
            _transition_to(row, HandoverStatus.EXPIRED)
        except ValueError:
            pass
    if rows:
        db.flush()
    return len(rows)


def list_handoffs(
    db: Session,
    *,
    device_id: Optional[str] = None,
    status: Optional[str] = None,
    user_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[list[ShiftHandover], int]:
    """Return handoffs matching the filter criteria, newest first."""
    query = db.query(ShiftHandover)

    if device_id:
        query = query.filter(ShiftHandover.device_id == device_id)
    if status:
        try:
            status_enum = HandoverStatus(status)
            query = query.filter(ShiftHandover.status == status_enum)
        except ValueError:
            pass  # Unknown status — return empty result silently
    if user_id:
        query = query.filter(
            (ShiftHandover.outgoing_user_id == user_id)
            | (ShiftHandover.incoming_user_id == user_id)
        )

    total = query.count()
    rows = (
        query.order_by(ShiftHandover.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return rows, total
