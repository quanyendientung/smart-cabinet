"""Pydantic schemas for the notification API.

Phase B / Step 1.

The schemas intentionally mirror the model fields used by the admin
dashboard's notification bell so the wire format is the same
everywhere.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.notification import NotificationCategory, NotificationSeverity


class NotificationBase(BaseModel):
    category: NotificationCategory
    severity: NotificationSeverity = NotificationSeverity.INFO
    title: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=1000)
    details: dict[str, Any] = Field(default_factory=dict)
    action_url: Optional[str] = Field(default=None, max_length=500)
    resource_type: Optional[str] = Field(default=None, max_length=50)
    resource_id: Optional[str] = Field(default=None, max_length=36)
    user_id: Optional[str] = Field(default=None, max_length=36)
    target_role: Optional[str] = Field(default=None, max_length=50)
    expires_at: Optional[datetime] = None


class NotificationCreate(NotificationBase):
    """Payload for ``POST /notifications`` (admin / system only)."""

    pass


class NotificationRead(BaseModel):
    """Wire representation of a notification row.

    Includes the computed ``is_visible_to_user`` flag the UI uses to
    render the unread badge correctly: broadcast rows (no ``user_id``)
    are considered visible to everyone.
    """

    id: str
    event_id: str
    category: str
    severity: str
    title: str
    message: str
    details: dict[str, Any]
    action_url: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    user_id: Optional[str]
    target_role: Optional[str]
    is_read: bool
    read_at: Optional[datetime]
    is_dismissed: bool
    dismissed_at: Optional[datetime]
    created_at: datetime
    expires_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    """Paginated list envelope used by the bell's paged fetcher."""

    notifications: list[NotificationRead]
    total: int
    unread_count: int
    skip: int
    limit: int


class UnreadCountResponse(BaseModel):
    """Lightweight ``GET /notifications/unread-count`` response."""

    unread_count: int


class NotificationUpdate(BaseModel):
    """Partial update payload for ``PATCH /notifications/{id}``.

    The bell currently only flips ``is_read`` / ``is_dismissed``, but
    we expose the rest as no-op for future use.
    """

    is_read: Optional[bool] = None
    is_dismissed: Optional[bool] = None


class BulkMarkReadRequest(BaseModel):
    """Payload for ``POST /notifications/mark-all-read``."""

    older_than: Optional[datetime] = Field(
        default=None,
        description="If set, only mark as read notifications created strictly before this timestamp.",
    )


class BulkMarkReadResponse(BaseModel):
    """Response for ``POST /notifications/mark-all-read``."""

    updated: int


# ── Subscriptions ─────────────────────────────────────────────────────────────

class SubscriptionChannelSpec(BaseModel):
    """Per-channel on/off flag for a single subscription row."""

    in_app: bool = True
    email: bool = False
    sms: bool = False
    push: bool = False


class SubscriptionRead(BaseModel):
    """Wire representation of a subscription row."""

    id: str
    user_id: str
    category: str
    channels: dict[str, bool]
    min_severity: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubscriptionUpsert(BaseModel):
    """Payload for ``PUT /notifications/subscriptions/{category}``."""

    channels: dict[str, bool]
    min_severity: str = "info"


class SubscriptionListResponse(BaseModel):
    """List of subscriptions for the current user."""

    subscriptions: list[SubscriptionRead]
