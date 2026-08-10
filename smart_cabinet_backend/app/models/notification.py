"""Notification model for the in-app notification center.

Phase B / Step 1.

A notification is a short, user-targeted message produced by an alert
rule (see ``app.services.notifications.AlertRule``). It is distinct
from an ``AuditLog`` because:

* It targets a *specific user* (or role) rather than being immutable
  compliance evidence, so we keep it in its own table with a
  ``read_at`` lifecycle.
* It can be dismissed / acknowledged by the user.
* It can optionally carry a deep-link ``action_url`` and
  ``severity`` for UI styling.

Design notes
------------
* ``id`` and ``event_id`` are both UUID4 hex strings - ``event_id``
  is the same value the audit-log helper uses so an admin can pivot
  from a notification to the underlying audit row.
* ``user_id`` is nullable so role-targeted broadcasts work; the
  in-app UI keys on ``user_id IS NULL OR user_id = self``.
* ``expires_at`` is optional so a UI can hide extremely old rows
  after a TTL.
* ``severity`` mirrors the audit-log severity scale (info /
  warning / error / critical) so the two can share CSS classes.
"""

from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class NotificationSeverity(str, Enum):
    """UI severity bucket for a notification."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class NotificationCategory(str, Enum):
    """Stable buckets the UI uses to colour / icon / route a notification.

    Adding a category here is a deliberate act: the UI groups dropdown
    entries by it and the alert rules are typed against it, so any
    new rule needs a matching category.
    """

    LOW_STOCK = "low_stock"
    EXPIRING = "expiring"
    DISPENSE = "dispense"
    DEVICE_OFFLINE = "device_offline"
    OVERRIDE = "override"
    SECURITY = "security"
    SYSTEM = "system"


class Notification(Base):
    """A user-targeted message produced by an alert rule."""

    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, index=True)
    event_id = Column(String(36), unique=True, index=True)

    # Target. If ``user_id`` is null the notification is treated as a
    # broadcast (everyone sees it) - the predicate the API uses is
    # ``user_id IS NULL OR user_id = :uid``.
    user_id = Column(String(36), ForeignKey("users.id"), index=True, nullable=True)
    target_role = Column(String(50), nullable=True, index=True)

    category = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), nullable=False, default=NotificationSeverity.INFO)

    title = Column(String(200), nullable=False)
    message = Column(String(1000), nullable=False)

    # Free-form structured detail (e.g. ``{"medication_id": "...",
    # "current_quantity": 5, "minimum_quantity": 50}``).
    details = Column(JSON, default=dict)

    # Optional deep-link in the admin dashboard. The notification
    # dropdown uses this for the "Open" CTA.
    action_url = Column(String(500), nullable=True)

    # Linked resource - typically a medication / device / order id.
    # Storing it makes it easy to de-duplicate so we don't push 50
    # "SC-F3-001 offline" rows for the same device.
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(36), nullable=True)

    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime, nullable=True)

    is_dismissed = Column(Boolean, default=False, nullable=False)
    dismissed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=True)

    # Optional back-reference to the user. Defined lazily so the
    # ``User.audit_logs`` relationship doesn't need a reciprocal
    # notification field.
    user = relationship("User", foreign_keys=[user_id])

    # Composite index that lets the unread-count query hit an index
    # without scanning the whole table.
    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
        Index("ix_notifications_category_resource", "category", "resource_type", "resource_id"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<Notification {self.category}/{self.severity}: {self.title!r}>"

    def mark_read(self) -> None:
        """Flip the read flag, idempotently."""
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.utcnow()

    def dismiss(self) -> None:
        """Mark as dismissed, idempotently."""
        if not self.is_dismissed:
            self.is_dismissed = True
            self.dismissed_at = datetime.utcnow()
