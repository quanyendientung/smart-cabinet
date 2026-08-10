"""Notification API endpoints.

Phase B / Step 1.

Surface:

* ``GET  /notifications``                    list visible notifications
* ``GET  /notifications/unread-count``        badge counter
* ``POST /notifications``                     admin-only create
* ``PATCH /notifications/{id}``               mark read / dismissed
* ``POST /notifications/{id}/dismiss``        explicit dismiss
* ``POST /notifications/mark-all-read``       bulk ack
* ``GET  /notifications/subscriptions``       current user's subs
* ``PUT  /notifications/subscriptions/{cat}``  upsert one sub
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin, require_clinical_or_admin
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.notification import (
    BulkMarkReadRequest,
    BulkMarkReadResponse,
    NotificationCreate,
    NotificationListResponse,
    NotificationRead,
    NotificationUpdate,
    SubscriptionListResponse,
    SubscriptionRead,
    SubscriptionUpsert,
    UnreadCountResponse,
)
from app.services.notification import (
    bulk_mark_read,
    create_notification,
    dismiss,
    get_user_unread_count,
    list_user_notifications,
    mark_read,
)
from app.models.notification import NotificationCategory
from app.models.notification_subscription import NotificationSubscription
import uuid as _uuid
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ── Read endpoints ────────────────────────────────────────────────────────────


@router.get("", response_model=NotificationListResponse)
async def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    unread_only: bool = Query(False),
    include_dismissed: bool = Query(False),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Return the current user's visible notifications, newest first."""
    rows, total = list_user_notifications(
        db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        unread_only=unread_only,
        include_dismissed=include_dismissed,
    )
    unread = get_user_unread_count(db, user_id=current_user.id)
    return NotificationListResponse(
        notifications=[NotificationRead.model_validate(r) for r in rows],
        total=total,
        unread_count=unread,
        skip=skip,
        limit=limit,
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
async def unread_count(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Lightweight endpoint polled by the bell for the unread badge."""
    return UnreadCountResponse(
        unread_count=get_user_unread_count(db, user_id=current_user.id)
    )


@router.post("/mark-all-read", response_model=BulkMarkReadResponse)
async def mark_all_read(
    payload: Optional[BulkMarkReadRequest] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Mark all visible notifications for the caller as read."""
    older_than = payload.older_than if payload else None
    updated = bulk_mark_read(
        db, user_id=current_user.id, older_than=older_than
    )
    db.commit()
    return BulkMarkReadResponse(updated=updated)


# ── Write endpoints ───────────────────────────────────────────────────────────


@router.post("", response_model=NotificationRead, status_code=status.HTTP_201_CREATED)
async def create_notification_endpoint(
    payload: NotificationCreate,
    current_user: User = Depends(require_clinical_or_admin),
    db: Session = Depends(get_db),
):
    """Create a notification (clinical / admin only).

    The "actor" (the user creating the row) is recorded in the
    audit log; the notification itself stays user-facing.
    """
    row = create_notification(
        db,
        category=payload.category,
        severity=payload.severity,
        title=payload.title,
        message=payload.message,
        details=payload.details,
        action_url=payload.action_url,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        user_id=payload.user_id,
        target_role=payload.target_role,
        expires_at=payload.expires_at,
        actor_user_id=current_user.id,
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create notification",
        )
    db.commit()
    db.refresh(row)
    return NotificationRead.model_validate(row)


@router.patch("/{notification_id}", response_model=NotificationRead)
async def update_notification(
    notification_id: str,
    payload: NotificationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Mark a single notification as read and/or dismissed."""
    from app.models.notification import Notification

    row = (
        db.query(Notification)
        .filter(Notification.id == notification_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    if row.user_id is not None and row.user_id != current_user.id:
        # Broadcast rows are visible to everyone; targeted rows are
        # only owned by their target user.
        raise HTTPException(status_code=403, detail="Not your notification")
    if payload.is_read is not None:
        if payload.is_read:
            row.mark_read()
        else:
            row.is_read = False
            row.read_at = None
    if payload.is_dismissed is not None:
        if payload.is_dismissed:
            row.dismiss()
        else:
            row.is_dismissed = False
            row.dismissed_at = None
    db.flush()
    db.commit()
    db.refresh(row)
    return NotificationRead.model_validate(row)


@router.post("/{notification_id}/dismiss", response_model=NotificationRead)
async def dismiss_notification(
    notification_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Convenience endpoint for the bell's swipe-to-dismiss action."""
    row = dismiss(db, notification_id=notification_id, user_id=current_user.id)
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    db.commit()
    db.refresh(row)
    return NotificationRead.model_validate(row)


# ── Subscriptions ─────────────────────────────────────────────────────────────


def _default_channels() -> dict[str, bool]:
    """Channels a brand-new subscription row starts with."""
    return {"in_app": True, "email": False, "sms": False, "push": False}


@router.get("/subscriptions", response_model=SubscriptionListResponse)
async def list_subscriptions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Return all subscription rows for the caller.

    Rows that don't exist yet are *not* returned; the UI should treat
    "missing == default" (in-app on, everything else off).
    """
    rows = (
        db.query(NotificationSubscription)
        .filter(NotificationSubscription.user_id == current_user.id)
        .order_by(NotificationSubscription.category.asc())
        .all()
    )
    return SubscriptionListResponse(
        subscriptions=[SubscriptionRead.model_validate(r) for r in rows]
    )


@router.put(
    "/subscriptions/{category}",
    response_model=SubscriptionRead,
)
async def upsert_subscription(
    category: str,
    payload: SubscriptionUpsert,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Create or update the caller's subscription for *category*."""
    # Validate category.
    allowed = {c.value for c in NotificationCategory}
    if category not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown notification category '{category}'",
        )
    # Validate channels.
    if not isinstance(payload.channels, dict):
        raise HTTPException(status_code=400, detail="channels must be an object")
    valid_keys = {"in_app", "email", "sms", "push"}
    bad = set(payload.channels.keys()) - valid_keys
    if bad:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown channel keys: {sorted(bad)}",
        )

    existing = (
        db.query(NotificationSubscription)
        .filter(
            NotificationSubscription.user_id == current_user.id,
            NotificationSubscription.category == category,
        )
        .first()
    )
    if existing is None:
        existing = NotificationSubscription(
            id=str(_uuid.uuid4()),
            user_id=current_user.id,
            category=category,
            channels=_default_channels(),
            min_severity="info",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(existing)
    existing.channels = payload.channels
    existing.min_severity = payload.min_severity
    existing.updated_at = datetime.utcnow()
    db.flush()
    db.refresh(existing)
    return SubscriptionRead.model_validate(existing)
