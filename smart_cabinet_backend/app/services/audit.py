"""Audit-event recording helper.

Phase A / Step 4.

All endpoints that mutate state (device register / unlock / heartbeat
failures, login, dispense events, etc.) call
``record_audit_event`` so a row is appended to ``audit_logs`` in the
same transaction. This is what Audit 1 HIGH #6 ("critical actions lack
audit logs") and Step 4's device-registration gap both call out.

Design notes
------------
* Failures in the audit write are **logged but do not break the caller's
  request** - audit is a best-effort appender; we never want a
  transient DB error on the audit table to fail a dispense or an unlock.
  That trade-off is documented and re-evaluated in Step 9.
* ``event_id`` is a UUID hex so each row is identifiable for SIEM
  forwarding.
* ``details`` is JSON so callers can attach whatever context they have
  without us growing the schema.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog

logger = logging.getLogger(__name__)


def record_audit_event(
    db: Session,
    *,
    event_type: str,
    device_id: Optional[str] = None,
    user_id: Optional[str] = None,
    severity: str = "INFO",
    details: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Optional[AuditLog]:
    """Append a row to ``audit_logs``.

    Returns the persisted row on success, ``None`` if the write failed
    (after logging the exception). The caller MUST NOT assume the row
    exists - audit is best-effort by design (see module docstring).
    """
    try:
        row = AuditLog(
            id=str(uuid.uuid4()),
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            severity=severity,
            device_id=device_id,
            user_id=user_id,
            ip_address=ip_address,
            session_id=session_id,
            details=details or {},
            timestamp=datetime.utcnow(),
        )
        db.add(row)
        db.flush()
        return row
    except Exception as exc:  # pragma: no cover - defensive
        logger.error(
            "Failed to write audit event %s for device=%s user=%s: %s",
            event_type,
            device_id,
            user_id,
            exc,
            exc_info=True,
        )
        # Roll back the audit-only insert without disturbing the caller.
        try:
            db.rollback()
        except Exception:  # pragma: no cover
            pass
        return None