"""Notification service.

Phase B / Step 1.

The single source of truth for "produce a user-visible notification".
Every alert rule (low-stock, expiring, device-offline, dispense,
override, security) goes through :func:`create_notification` so the
table is populated consistently and the WebSocket fan-out is in one
place.

Design notes
------------
* The service is **best-effort** like the audit-log helper - a
  transient DB failure must not break the caller's primary action.
  The same trade-off applies (audit log docstring has the rationale).
* De-duplication: when ``resource_type`` and ``resource_id`` are both
  set, a pre-existing *unread* row for the same target is marked as
  read and dismissed, then a fresh row is created. This is the "the
  shelf is still empty" behaviour: the bell should show *one* row,
  bumped with the new timestamp and current quantity.
* Severity thresholding: rows below the user's ``min_severity`` for
  the matching subscription are silently dropped. The bell's
  unread-count therefore may not equal the raw count of rows.
* The service writes audit-log evidence for every row it creates, so
  admins can correlate notifications to compliance events.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationSeverity,
)
from app.models.notification_subscription import NotificationSubscription
from app.models.user import UserRole
from app.services.audit import record_audit_event

logger = logging.getLogger(__name__)


# Severity ordering. Higher index = louder.
_SEVERITY_RANK = {
    NotificationSeverity.INFO.value: 0,
    NotificationSeverity.WARNING.value: 1,
    NotificationSeverity.ERROR.value: 2,
    NotificationSeverity.CRITICAL.value: 3,
}


# Default TTL for a notification row. Older rows are eligible for
# client-side hiding but remain in the table for audit.
DEFAULT_TTL = timedelta(days=30)


def _user_role_value(user_role: Any) -> str:
    """Return the user role as a stable string."""
    if hasattr(user_role, "value"):
        return user_role.value
    return str(user_role)


def _normalise_severity(value: Any) -> str:
    """Coerce arbitrary input to a NotificationSeverity.value."""
    if isinstance(value, NotificationSeverity):
        return value.value
    raw = str(value).lower() if value is not None else "info"
    if raw in _SEVERITY_RANK:
        return raw
    logger.warning("Unknown notification severity %r, falling back to 'info'", value)
    return NotificationSeverity.INFO.value


def _normalise_category(value: Any) -> str:
    """Coerce arbitrary input to a NotificationCategory.value."""
    if isinstance(value, NotificationCategory):
        return value.value
    raw = str(value).lower() if value is not None else "system"
    allowed = {c.value for c in NotificationCategory}
    if raw in allowed:
        return raw
    logger.warning("Unknown notification category %r, falling back to 'system'", value)
    return NotificationCategory.SYSTEM.value


def _resolve_target_users(
    db: Session, *, user_id: Optional[str], target_role: Optional[str]
) -> list[str]:
    """Return the list of user ids this notification should be visible to.

    * ``user_id`` is set  -> that user only.
    * ``target_role`` is set -> all ACTIVE users with that role.
    * both empty -> all ACTIVE users (broadcast).
    """
    if user_id:
        return [user_id]

    query = db.query(UserRole)  # placeholder, replaced below
    from app.models.user import User, EntityStatus

    q = db.query(User.id).filter(User.status == EntityStatus.ACTIVE)
    if target_role:
        q = q.filter(User.role == target_role)
    return [row[0] for row in q.all()]


def _eligible(
    db: Session, *, user_id: str, category: str, severity: str
) -> bool:
    """Apply the user's subscription preference, if any.

    A user with no row for this category is implicitly subscribed at
    ``in_app = True`` and ``min_severity = 'info'``. Once they create
    a row we honour it.
    """
    sub = (
        db.query(NotificationSubscription)
        .filter(
            NotificationSubscription.user_id == user_id,
            NotificationSubscription.category == category,
        )
        .first()
    )
    if sub is None:
        return True
    channels = sub.channels or {}
    if not channels.get("in_app", True):
        return False
    threshold = sub.min_severity or "info"
    if _SEVERITY_RANK.get(severity, 0) < _SEVERITY_RANK.get(threshold, 0):
        return False
    return True


def _resolve_subscriptions(db: Session, *, user_id: str) -> dict[str, NotificationSubscription]:
    """Bulk-load all subscriptions for a user, indexed by category."""
    rows = (
        db.query(NotificationSubscription)
        .filter(NotificationSubscription.user_id == user_id)
        .all()
    )
    return {row.category: row for row in rows}


def get_user_unread_count(
    db: Session, *, user_id: str
) -> int:
    """Return the unread visible count for a single user.

    Honors per-user subscriptions; rows that are below the user's
    ``min_severity`` or that have ``in_app`` disabled are not counted.
    """
    # Base filter: broadcast or targeted to user, not dismissed, not expired.
    now = datetime.utcnow()
    base = (
        db.query(Notification)
        .filter(Notification.is_dismissed.is_(False))
        .filter(
            (Notification.user_id.is_(None)) | (Notification.user_id == user_id)
        )
        .filter(
            (Notification.expires_at.is_(None)) | (Notification.expires_at > now)
        )
    )
    # Unread only.
    rows = base.filter(Notification.is_read.is_(False)).all()

    subs = _resolve_subscriptions(db, user_id=user_id)
    visible = 0
    for row in rows:
        sub = subs.get(row.category)
        if sub is None:
            visible += 1
            continue
        channels = sub.channels or {}
        if not channels.get("in_app", True):
            continue
        threshold = sub.min_severity or "info"
        if _SEVERITY_RANK.get(row.severity, 0) < _SEVERITY_RANK.get(threshold, 0):
            continue
        visible += 1
    return visible


def list_user_notifications(
    db: Session,
    *,
    user_id: str,
    skip: int = 0,
    limit: int = 50,
    unread_only: bool = False,
    include_dismissed: bool = False,
) -> tuple[list[Notification], int]:
    """Return (rows, total_visible) for the bell dropdown / page.

    The total is computed **before** subscription filtering so the UI
    can show a server-side cap hint; the rows themselves are filtered
    the same way ``get_user_unread_count`` filters them.
    """
    now = datetime.utcnow()
    base = (
        db.query(Notification)
        .filter(
            (Notification.user_id.is_(None)) | (Notification.user_id == user_id)
        )
        .filter(
            (Notification.expires_at.is_(None)) | (Notification.expires_at > now)
        )
    )

    if not include_dismissed:
        base = base.filter(Notification.is_dismissed.is_(False))

    if unread_only:
        base = base.filter(Notification.is_read.is_(False))

    rows = (
        base.order_by(Notification.created_at.desc())
        .offset(skip)
        .limit(limit * 2)  # over-fetch slightly to absorb sub filtering
        .all()
    )

    subs = _resolve_subscriptions(db, user_id=user_id)

    def _visible(row: Notification) -> bool:
        sub = subs.get(row.category)
        if sub is None:
            return True
        channels = sub.channels or {}
        if not channels.get("in_app", True):
            return False
        threshold = sub.min_severity or "info"
        return _SEVERITY_RANK.get(row.severity, 0) >= _SEVERITY_RANK.get(threshold, 0)

    visible_rows = [r for r in rows if _visible(r)][:limit]

    # Total = same predicates, no limit.
    total = (
        db.query(Notification)
        .filter(
            (Notification.user_id.is_(None)) | (Notification.user_id == user_id)
        )
        .filter(
            (Notification.expires_at.is_(None)) | (Notification.expires_at > now)
        )
        .filter(Notification.is_dismissed.is_(False))
        .filter(Notification.is_read.is_(False) if unread_only else True)
        .count()
    )

    return visible_rows, total


def _expire_old_duplicates(
    db: Session,
    *,
    user_id: Optional[str],
    target_role: Optional[str],
    category: str,
    resource_type: Optional[str],
    resource_id: Optional[str],
) -> int:
    """Dismiss prior unread rows for the same (target, category, resource).

    Returns the number of rows dismissed. This is how the bell avoids
    showing N copies of "SC-F3-001 offline".
    """
    if not (resource_type and resource_id):
        return 0
    query = (
        db.query(Notification)
        .filter(Notification.category == category)
        .filter(Notification.resource_type == resource_type)
        .filter(Notification.resource_id == resource_id)
        .filter(Notification.is_dismissed.is_(False))
    )
    if user_id is not None:
        query = query.filter(Notification.user_id == user_id)
    if target_role:
        query = query.filter(Notification.target_role == target_role)
    rows = query.all()
    dismissed = 0
    for row in rows:
        row.dismiss()
        dismissed += 1
    return dismissed


def create_notification(
    db: Session,
    *,
    category: Any,
    severity: Any = NotificationSeverity.INFO,
    title: str,
    message: str,
    details: Optional[dict[str, Any]] = None,
    action_url: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    user_id: Optional[str] = None,
    target_role: Optional[str] = None,
    expires_at: Optional[datetime] = None,
    actor_user_id: Optional[str] = None,
) -> Optional[Notification]:
    """Create a single notification row, deduping identical resources.

    Returns the persisted row, or ``None`` if the write failed.

    The actor (typically an admin or the system) is recorded in the
    audit log so the bell drop-down can be audited. The notification
    itself does not store the actor - notifications are user-facing
    artefacts, audit rows are compliance evidence.
    """
    try:
        category_str = _normalise_category(category)
        severity_str = _normalise_severity(severity)

        dismissed = _expire_old_duplicates(
            db,
            user_id=user_id,
            target_role=target_role,
            category=category_str,
            resource_type=resource_type,
            resource_id=resource_id,
        )

        row = Notification(
            id=str(uuid.uuid4()),
            event_id=str(uuid.uuid4()),
            category=category_str,
            severity=severity_str,
            title=title[:200],
            message=message[:1000],
            details=details or {},
            action_url=action_url[:500] if action_url else None,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            target_role=target_role,
            is_read=False,
            is_dismissed=False,
            created_at=datetime.utcnow(),
            expires_at=expires_at or (datetime.utcnow() + DEFAULT_TTL),
        )
        db.add(row)
        db.flush()

        record_audit_event(
            db,
            event_type="notification.created",
            severity="INFO",
            user_id=actor_user_id,
            details={
                "notification_id": row.id,
                "event_id": row.event_id,
                "category": row.category,
                "severity": row.severity,
                "title": row.title,
                "user_id": row.user_id,
                "target_role": row.target_role,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "dismissed_prior": dismissed,
            },
        )
        return row
    except Exception as exc:  # pragma: no cover - defensive
        logger.error(
            "Failed to create notification %s: %s", category, exc, exc_info=True
        )
        try:
            db.rollback()
        except Exception:  # pragma: no cover
            pass
        return None


def mark_read(
    db: Session, *, notification_id: str, user_id: str
) -> Optional[Notification]:
    """Mark a single notification as read for its owner / broadcast."""
    row = db.query(Notification).filter(Notification.id == notification_id).first()
    if row is None:
        return None
    # Ownership check: broadcast rows (user_id None) or rows owned by user.
    if row.user_id is not None and row.user_id != user_id:
        logger.warning(
            "User %s attempted to mark notification %s owned by %s",
            user_id,
            notification_id,
            row.user_id,
        )
        return None
    row.mark_read()
    db.flush()
    return row


def dismiss(
    db: Session, *, notification_id: str, user_id: str
) -> Optional[Notification]:
    """Dismiss a notification for its owner / broadcast."""
    row = db.query(Notification).filter(Notification.id == notification_id).first()
    if row is None:
        return None
    if row.user_id is not None and row.user_id != user_id:
        return None
    row.dismiss()
    db.flush()
    return row


def bulk_mark_read(
    db: Session, *, user_id: str, older_than: Optional[datetime] = None
) -> int:
    """Mark every visible notification for the user as read.

    ``older_than`` lets the bell only ack rows older than a given
    timestamp (used by the "Mark all as read" button after the bell
    is opened).
    """
    now = datetime.utcnow()
    query = (
        db.query(Notification)
        .filter(Notification.is_read.is_(False))
        .filter(Notification.is_dismissed.is_(False))
        .filter(
            (Notification.user_id.is_(None)) | (Notification.user_id == user_id)
        )
        .filter(
            (Notification.expires_at.is_(None)) | (Notification.expires_at > now)
        )
    )
    if older_than is not None:
        query = query.filter(Notification.created_at < older_than)

    rows = query.all()
    updated = 0
    for row in rows:
        row.mark_read()
        updated += 1
    if updated:
        db.flush()
    return updated
