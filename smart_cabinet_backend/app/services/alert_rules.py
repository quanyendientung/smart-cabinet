"""Alert-rule engine.

Phase B / Step 1.

Each rule is a small function that takes the event payload and emits
zero or more notifications through ``app.services.notification``. The
intent is that *callers* (e.g. inventory / device / dispense endpoints)
fire the rule right after they have committed their primary change,
so the notification row is created in the same DB transaction.

Why per-rule functions rather than a generic dispatcher
------------------------------------------------------
* Each rule has a different signature (low-stock needs a medication
  id, device-offline needs a device id, override needs a user id).
* They are individually unit-testable.
* Adding a new rule is a one-function PR rather than touching a
  dispatcher table.

Throttling
----------
The :func:`throttle` helper prevents the same rule from spamming the
table. We rely on the in-table de-duplication in
``notification.create_notification`` to handle most cases (one bell
row per resource), but if the same rule fires rapidly without a
matching resource_id we still want to back off.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationSeverity,
)
from app.services.notification import create_notification

logger = logging.getLogger(__name__)


# In-memory throttle map. Per-process; survives only as long as the
# worker does, which is acceptable because most events also carry
# resource_id de-dup and we are not running multiple workers in
# dev. For production we'd back this with Redis.
_THROTTLE_KEYS: dict[str, datetime] = {}


def throttle(key: str, *, window_seconds: int = 60) -> bool:
    """Return ``True`` if the rule is allowed to fire now.

    Side effect: registers the fire time so the next call within
    ``window_seconds`` returns ``False``.
    """
    now = datetime.utcnow()
    last = _THROTTLE_KEYS.get(key)
    if last is not None and (now - last) < timedelta(seconds=window_seconds):
        return False
    _THROTTLE_KEYS[key] = now
    return True


def _shortage_msg(
    medication_name: Optional[str], current: int, minimum: int
) -> str:
    name = medication_name or "Medication"
    return f"{name} is below par ({current} units remaining, minimum {minimum})"


# ── Low stock ────────────────────────────────────────────────────────────────


def emit_low_stock(
    db: Session,
    *,
    medication_id: str,
    medication_name: Optional[str],
    current_quantity: int,
    minimum_quantity: int,
    device_id: Optional[str] = None,
    device_name: Optional[str] = None,
) -> Optional[Notification]:
    """Emit a low-stock notification when an item falls below its minimum.

    Severity scales with the gap:
      * 0 quantity      -> ``critical`` (out of stock)
      * <= 50% minimum  -> ``error``
      * otherwise       -> ``warning``
    """
    if current_quantity > minimum_quantity:
        return None
    if not throttle(
        f"low_stock:{medication_id}:{device_id or 'global'}",
        window_seconds=60,
    ):
        return None

    if current_quantity <= 0:
        severity = NotificationSeverity.CRITICAL
        title = "Out of stock"
        prefix = "is out of stock"
    elif current_quantity <= minimum_quantity * 0.5:
        severity = NotificationSeverity.ERROR
        title = "Stock critically low"
        prefix = "is critically low"
    else:
        severity = NotificationSeverity.WARNING
        title = "Stock below minimum"
        prefix = "is below minimum"

    name = medication_name or "Medication"
    location = f" on {device_name}" if device_name else ""
    message = f"{name} {prefix} ({current_quantity}/{minimum_quantity} units{location})"

    details = {
        "medication_id": medication_id,
        "current_quantity": current_quantity,
        "minimum_quantity": minimum_quantity,
        "device_id": device_id,
        "device_name": device_name,
    }

    return create_notification(
        db,
        category=NotificationCategory.LOW_STOCK,
        severity=severity,
        title=title,
        message=message,
        details=details,
        action_url=f"/inventory?medication_id={medication_id}",
        resource_type="medication",
        resource_id=medication_id,
        target_role="pharmacist",
    )


# ── Expiring ─────────────────────────────────────────────────────────────────


def emit_expiring(
    db: Session,
    *,
    medication_id: str,
    medication_name: Optional[str],
    lot_number: Optional[str],
    current_quantity: int,
    days_until_expiry: int,
    device_name: Optional[str] = None,
) -> Optional[Notification]:
    """Emit an expiring-soon notification.

    Fires once per (medication, lot) within a 6-hour window. Severity
    rises with how close the expiry is.
    """
    if days_until_expiry is None or days_until_expiry > 30:
        return None

    if not throttle(
        f"expiring:{medication_id}:{lot_number or 'no-lot'}",
        window_seconds=6 * 3600,
    ):
        return None

    if days_until_expiry <= 7:
        severity = NotificationSeverity.CRITICAL
        title = "Medication expiring within a week"
    elif days_until_expiry <= 14:
        severity = NotificationSeverity.ERROR
        title = "Medication expiring soon"
    else:
        severity = NotificationSeverity.WARNING
        title = "Medication approaching expiry"

    name = medication_name or "Medication"
    location = f" on {device_name}" if device_name else ""
    lot = f" (lot {lot_number})" if lot_number else ""
    message = f"{name}{lot}{location} expires in {days_until_expiry} day(s); {current_quantity} units remaining."

    details = {
        "medication_id": medication_id,
        "lot_number": lot_number,
        "current_quantity": current_quantity,
        "days_until_expiry": days_until_expiry,
    }

    return create_notification(
        db,
        category=NotificationCategory.EXPIRING,
        severity=severity,
        title=title,
        message=message,
        details=details,
        action_url=f"/inventory?medication_id={medication_id}",
        resource_type="medication",
        resource_id=medication_id,
        target_role="pharmacist",
    )


# ── Device offline ───────────────────────────────────────────────────────────


def emit_device_offline(
    db: Session,
    *,
    device_id: str,
    device_name: str,
    last_heartbeat: Optional[datetime] = None,
) -> Optional[Notification]:
    """Push a "device offline" notification for biomed / admin roles."""
    if not throttle(f"device_offline:{device_id}", window_seconds=120):
        return None

    if last_heartbeat is None:
        msg = f"{device_name} has gone offline"
    else:
        minutes = max(int((datetime.utcnow() - last_heartbeat).total_seconds() // 60), 0)
        msg = f"{device_name} has been offline for {minutes} minute(s)"

    return create_notification(
        db,
        category=NotificationCategory.DEVICE_OFFLINE,
        severity=NotificationSeverity.ERROR,
        title="Smart Cabinet offline",
        message=msg,
        details={"device_id": device_id, "last_heartbeat": last_heartbeat.isoformat() if last_heartbeat else None},
        action_url=f"/devices/{device_id}",
        resource_type="device",
        resource_id=device_id,
        target_role="biomedical_engineer",
    )


# ── Dispense events ─────────────────────────────────────────────────────────


def emit_dispense_completed(
    db: Session,
    *,
    dispense_event_id: str,
    device_id: str,
    user_id: Optional[str],
    medication_code: Optional[str],
    quantity: int,
    success: bool,
) -> Optional[Notification]:
    """Surface dispense completions for pharmacist oversight.

    Failed dispenses always fire; successful ones only fire when the
    resource_id de-duplication is reset (handled in the service).
    """
    if not success:
        severity = NotificationSeverity.WARNING
        title = "Dispense failed"
        msg = f"Dispense attempt on {device_id} failed (qty {quantity})"
        if not throttle(f"dispense_failed:{device_id}", window_seconds=30):
            return None
    else:
        # Only notify on large or controlled dispenses.
        if quantity <= 1:
            return None
        severity = NotificationSeverity.INFO
        title = "Multi-unit dispense"
        med = f" ({medication_code})" if medication_code else ""
        msg = f"{quantity} units dispensed{med} on {device_id}"
        if not throttle(f"dispense_multi:{device_id}", window_seconds=10):
            return None

    return create_notification(
        db,
        category=NotificationCategory.DISPENSE,
        severity=severity,
        title=title,
        message=msg,
        details={
            "dispense_event_id": dispense_event_id,
            "device_id": device_id,
            "user_id": user_id,
            "medication_code": medication_code,
            "quantity": quantity,
            "success": success,
        },
        action_url=f"/devices/{device_id}",
        resource_type="dispense",
        resource_id=dispense_event_id,
        target_role="pharmacist",
    )


# ── Emergency override ───────────────────────────────────────────────────────


def emit_emergency_override(
    db: Session,
    *,
    override_id: str,
    device_id: str,
    user_id: str,
    reason: str,
    opened_bins: list[str],
) -> Optional[Notification]:
    """Alert admins that an emergency override just fired."""
    details: dict[str, Any] = {
        "override_id": override_id,
        "device_id": device_id,
        "user_id": user_id,
        "reason": reason,
        "opened_bins": opened_bins,
    }
    return create_notification(
        db,
        category=NotificationCategory.OVERRIDE,
        severity=NotificationSeverity.CRITICAL,
        title="Emergency override triggered",
        message=f"User {user_id} opened {len(opened_bins)} bin(s) via emergency override on {device_id}",
        details=details,
        action_url=f"/devices/{device_id}",
        resource_type="override",
        resource_id=override_id,
        target_role="administrator",
    )


# ── Security events ─────────────────────────────────────────────────────────


def emit_security_event(
    db: Session,
    *,
    event_id: str,
    title: str,
    message: str,
    severity: NotificationSeverity = NotificationSeverity.WARNING,
    details: Optional[dict[str, Any]] = None,
    target_role: str = "administrator",
) -> Optional[Notification]:
    """Surface security-relevant events to admins."""
    return create_notification(
        db,
        category=NotificationCategory.SECURITY,
        severity=severity,
        title=title,
        message=message,
        details=details or {"audit_event_id": event_id},
        action_url=f"/audit?event_id={event_id}",
        resource_type="security_event",
        resource_id=event_id,
        target_role=target_role,
    )
