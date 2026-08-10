"""Per-user notification subscription preferences.

Phase B / Step 1.

A subscription row tells the notification service *how* to deliver a
particular category for a particular user. The default for a new user
is "all on"; flipping a row off silences that category without losing
the read history.

The model is intentionally small and JSON-y - rather than 30 columns
of flags we store a single ``channels`` map (e.g.
``{"in_app": true, "email": false, "sms": false}``) so we can extend
to a new channel without a schema migration.
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, UniqueConstraint

from app.core.database import Base


class NotificationSubscription(Base):
    """Per-user, per-category delivery preference."""

    __tablename__ = "notification_subscriptions"

    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    category = Column(String(50), nullable=False)

    # Map of channel -> enabled. Default values are filled by the
    # service layer when a row is first created.
    channels = Column(JSON, default=dict, nullable=False)

    # Minimum severity the user wants to be told about.
    min_severity = Column(String(20), default="info", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "category", name="uq_notification_sub_user_category"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"<NotificationSubscription user={self.user_id} category={self.category}>"
