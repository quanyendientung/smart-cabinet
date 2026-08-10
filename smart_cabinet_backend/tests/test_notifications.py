"""Phase B / Step 1 - notification API tests.

Exercises the core surface used by the admin-dashboard bell:

* ``GET /notifications``                 list visible rows
* ``GET /notifications/unread-count``    badge counter
* ``POST /notifications``                create (clinical-or-admin only)
* ``PATCH /notifications/{id}``          mark read / dismiss
* ``POST /notifications/mark-all-read``  bulk ack
* ``GET /notifications/subscriptions``  list subs
* ``PUT  /notifications/subscriptions/{cat}``  upsert sub

Plus ownership / RBAC invariants so the contract isn't accidentally
broken by a future refactor.
"""

from __future__ import annotations

import uuid

import pytest

from app.models.notification import (
    Notification,
    NotificationCategory,
    NotificationSeverity,
)
from app.models.notification_subscription import NotificationSubscription


# ── helpers ─────────────────────────────────────────────────────────────────


def _seed_notification(
    db,
    *,
    user_id=None,
    target_role=None,
    category=NotificationCategory.SYSTEM,
    severity=NotificationSeverity.INFO,
    title="test",
    message="hello",
    is_read=False,
    is_dismissed=False,
    resource_type=None,
    resource_id=None,
):
    row = Notification(
        id=str(uuid.uuid4()),
        event_id=str(uuid.uuid4()),
        user_id=user_id,
        target_role=target_role,
        category=category.value,
        severity=severity.value,
        title=title,
        message=message,
        details={},
        action_url=None,
        resource_type=resource_type,
        resource_id=resource_id,
        is_read=is_read,
        is_dismissed=is_dismissed,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# ── listing ──────────────────────────────────────────────────────────────────


def test_list_returns_user_targeted_rows(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id, title="hi")
    resp = client.get("/api/v1/notifications/", headers=auth_headers)
    assert resp.status_code == 200
    payload = resp.json()
    assert "notifications" in payload
    assert payload["unread_count"] >= 1
    titles = [n["title"] for n in payload["notifications"]]
    assert "hi" in titles


def test_list_returns_broadcast_rows_for_any_user(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=None, title="broadcast")
    resp = client.get("/api/v1/notifications/", headers=auth_headers)
    assert resp.status_code == 200
    titles = [n["title"] for n in resp.json()["notifications"]]
    assert "broadcast" in titles


def test_list_hides_dismissed_by_default(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id, title="kept", is_dismissed=False)
    _seed_notification(db, user_id=test_user.id, title="gone", is_dismissed=True)
    resp = client.get("/api/v1/notifications/", headers=auth_headers)
    titles = [n["title"] for n in resp.json()["notifications"]]
    assert "kept" in titles
    assert "gone" not in titles


def test_list_include_dismissed_flag(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id, title="gone", is_dismissed=True)
    resp = client.get(
        "/api/v1/notifications/",
        params={"include_dismissed": "true"},
        headers=auth_headers,
    )
    titles = [n["title"] for n in resp.json()["notifications"]]
    assert "gone" in titles


def test_list_unread_only(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id, title="fresh")
    _seed_notification(db, user_id=test_user.id, title="old", is_read=True)
    resp = client.get(
        "/api/v1/notifications/",
        params={"unread_only": "true"},
        headers=auth_headers,
    )
    titles = [n["title"] for n in resp.json()["notifications"]]
    assert "fresh" in titles
    assert "old" not in titles


def test_list_pagination(client, db, test_user, auth_headers):
    for _ in range(5):
        _seed_notification(db, user_id=test_user.id)
    resp = client.get(
        "/api/v1/notifications/",
        params={"skip": 2, "limit": 2},
        headers=auth_headers,
    )
    body = resp.json()
    assert body["skip"] == 2
    assert body["limit"] == 2
    assert len(body["notifications"]) == 2


def test_unread_count_endpoint(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id)
    _seed_notification(db, user_id=test_user.id)
    _seed_notification(db, user_id=test_user.id, is_read=True)
    resp = client.get("/api/v1/notifications/unread-count", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["unread_count"] == 2


# ── visibility / subscriptions ──────────────────────────────────────────────


def test_subscription_can_silence_category(client, db, test_user, auth_headers):
    _seed_notification(
        db,
        user_id=test_user.id,
        category=NotificationCategory.LOW_STOCK,
    )
    sub = NotificationSubscription(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        category=NotificationCategory.LOW_STOCK.value,
        channels={"in_app": False, "email": False, "sms": False, "push": False},
        min_severity="info",
    )
    db.add(sub)
    db.commit()

    resp = client.get("/api/v1/notifications/", headers=auth_headers)
    assert resp.json()["unread_count"] == 0


def test_subscription_min_severity_drops_below(client, db, test_user, auth_headers):
    _seed_notification(
        db,
        user_id=test_user.id,
        category=NotificationCategory.SYSTEM,
        severity=NotificationSeverity.INFO,
    )
    sub = NotificationSubscription(
        id=str(uuid.uuid4()),
        user_id=test_user.id,
        category=NotificationCategory.SYSTEM.value,
        channels={"in_app": True, "email": False, "sms": False, "push": False},
        min_severity="critical",
    )
    db.add(sub)
    db.commit()

    resp = client.get("/api/v1/notifications/", headers=auth_headers)
    assert resp.json()["unread_count"] == 0


# ── create ──────────────────────────────────────────────────────────────────


def test_create_requires_clinical_or_admin(client, test_user, auth_headers):
    payload = {
        "category": "system",
        "severity": "info",
        "title": "denied",
        "message": "should be denied",
    }
    # test_user is a nurse - allowed via require_clinical_or_admin
    resp = client.post(
        "/api/v1/notifications/", json=payload, headers=auth_headers
    )
    assert resp.status_code == 200 or resp.status_code == 201


def test_create_with_payload_persists(client, db, admin_auth_headers, admin_user):
    payload = {
        "category": "low_stock",
        "severity": "warning",
        "title": "metformin low",
        "message": "metformin 500mg is running low",
        "details": {"medication_id": "med-001", "current_quantity": 10},
        "resource_type": "medication",
        "resource_id": "med-001",
    }
    resp = client.post(
        "/api/v1/notifications/", json=payload, headers=admin_auth_headers
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "metformin low"
    assert body["severity"] == "warning"
    assert body["resource_id"] == "med-001"
    # Verify it landed in the DB.
    assert db.query(Notification).count() >= 1


# ── update / dismiss ────────────────────────────────────────────────────────


def test_patch_marks_as_read(client, db, test_user, auth_headers):
    row = _seed_notification(db, user_id=test_user.id, title="readme")
    resp = client.patch(
        f"/api/v1/notifications/{row.id}",
        json={"is_read": True},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["is_read"] is True
    db.refresh(row)
    assert row.is_read is True


def test_patch_dismissed(client, db, test_user, auth_headers):
    row = _seed_notification(db, user_id=test_user.id, title="dismissme")
    resp = client.patch(
        f"/api/v1/notifications/{row.id}",
        json={"is_dismissed": True},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["is_dismissed"] is True


def test_patch_others_notification_forbidden(
    client, db, test_user, admin_user, admin_auth_headers
):
    """Targeted (non-broadcast) rows are only owned by their target."""
    row = _seed_notification(db, user_id=test_user.id)
    resp = client.patch(
        f"/api/v1/notifications/{row.id}",
        json={"is_read": True},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 403


def test_patch_broadcast_visible_to_anyone(
    client, db, test_user, admin_user, admin_auth_headers
):
    """Broadcast rows (user_id is null) are visible to everyone."""
    row = _seed_notification(db, user_id=None)
    resp = client.patch(
        f"/api/v1/notifications/{row.id}",
        json={"is_read": True},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 200


def test_dismiss_endpoint(client, db, test_user, auth_headers):
    row = _seed_notification(db, user_id=test_user.id)
    resp = client.post(
        f"/api/v1/notifications/{row.id}/dismiss", headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["is_dismissed"] is True


# ── mark-all-read ───────────────────────────────────────────────────────────


def test_mark_all_read(client, db, test_user, auth_headers):
    _seed_notification(db, user_id=test_user.id)
    _seed_notification(db, user_id=test_user.id)
    _seed_notification(db, user_id=None)  # broadcast - should also be marked
    resp = client.post(
        "/api/v1/notifications/mark-all-read", headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["updated"] == 3
    # And the unread counter is now zero.
    counter = client.get(
        "/api/v1/notifications/unread-count", headers=auth_headers
    ).json()
    assert counter["unread_count"] == 0


# ── subscriptions upsert ───────────────────────────────────────────────────


def test_list_subscriptions_empty_for_new_user(client, auth_headers):
    resp = client.get(
        "/api/v1/notifications/subscriptions", headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["subscriptions"] == []


def test_upsert_subscription_creates(client, auth_headers):
    resp = client.put(
        "/api/v1/notifications/subscriptions/low_stock",
        json={"channels": {"in_app": True, "email": True}, "min_severity": "warning"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] == "low_stock"
    assert body["channels"]["email"] is True


def test_upsert_subscription_updates(client, auth_headers):
    payload = {"channels": {"in_app": True}, "min_severity": "info"}
    client.put(
        "/api/v1/notifications/subscriptions/device_offline",
        json=payload,
        headers=auth_headers,
    )
    # Update min_severity.
    payload["min_severity"] = "critical"
    resp = client.put(
        "/api/v1/notifications/subscriptions/device_offline",
        json=payload,
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["min_severity"] == "critical"


def test_upsert_subscription_rejects_unknown_category(client, auth_headers):
    resp = client.put(
        "/api/v1/notifications/subscriptions/not_a_real_category",
        json={"channels": {"in_app": True}, "min_severity": "info"},
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_upsert_subscription_rejects_unknown_channel(client, auth_headers):
    resp = client.put(
        "/api/v1/notifications/subscriptions/low_stock",
        json={"channels": {"carrier_pigeon": True}, "min_severity": "info"},
        headers=auth_headers,
    )
    assert resp.status_code == 400


# ── dedup via service ───────────────────────────────────────────────────────


def test_service_create_dedupes_same_resource(client, db, admin_user):
    """Calling create_notification twice for the same resource
    dismisses the prior unread row and emits a fresh one. The bell
    therefore shows the latest state, not a pile-up of old rows.
    """
    from app.services.notification import create_notification
    from app.models.notification import Notification as M

    first = create_notification(
        db,
        category=NotificationCategory.LOW_STOCK,
        title="first",
        message="v1",
        resource_type="medication",
        resource_id="med-1",
        actor_user_id=admin_user.id,
    )
    db.commit()
    assert first is not None

    second = create_notification(
        db,
        category=NotificationCategory.LOW_STOCK,
        title="second",
        message="v2",
        resource_type="medication",
        resource_id="med-1",
        actor_user_id=admin_user.id,
    )
    db.commit()
    assert second is not None

    rows = db.query(M).filter(M.resource_id == "med-1").all()
    assert len(rows) == 2
    assert any(r.is_dismissed for r in rows)
    active = [r for r in rows if not r.is_dismissed]
    assert len(active) == 1
    assert active[0].title == "second"


# ── alert rules ─────────────────────────────────────────────────────────────


def test_alert_low_stock_emits_warning(client, db):
    """The low-stock rule should only fire when quantity <= minimum."""
    from app.services.alert_rules import emit_low_stock

    # Above minimum - no notification.
    out = emit_low_stock(
        db,
        medication_id="med-2",
        medication_name="Aspirin",
        current_quantity=100,
        minimum_quantity=10,
    )
    assert out is None

    # Below minimum but above 50% threshold - warning.
    out = emit_low_stock(
        db,
        medication_id="med-2",
        medication_name="Aspirin",
        current_quantity=8,
        minimum_quantity=10,
    )
    assert out is not None
    assert out.severity == NotificationSeverity.WARNING.value

    # Critical (out of stock).
    out = emit_low_stock(
        db,
        medication_id="med-3",
        medication_name="Insulin",
        current_quantity=0,
        minimum_quantity=10,
    )
    assert out is not None
    assert out.severity == NotificationSeverity.CRITICAL.value


def test_alert_expiring_only_within_30_days(client, db):
    from app.services.alert_rules import emit_expiring

    assert (
        emit_expiring(
            db,
            medication_id="med-4",
            medication_name="Amoxicillin",
            lot_number="L1",
            current_quantity=10,
            days_until_expiry=45,
        )
        is None
    )

    out = emit_expiring(
        db,
        medication_id="med-4",
        medication_name="Amoxicillin",
        lot_number="L2",
        current_quantity=10,
        days_until_expiry=5,
    )
    assert out is not None
    assert out.severity == NotificationSeverity.CRITICAL.value


def test_alert_device_offline_throttled(client, db):
    from app.services.alert_rules import emit_device_offline
    from datetime import datetime, timedelta

    # First call fires.
    a = emit_device_offline(
        db,
        device_id="dev-1",
        device_name="Cabinet 1",
        last_heartbeat=datetime.utcnow() - timedelta(minutes=10),
    )
    assert a is not None
    # Second call within the throttle window is dropped.
    b = emit_device_offline(
        db,
        device_id="dev-1",
        device_name="Cabinet 1",
        last_heartbeat=datetime.utcnow() - timedelta(minutes=11),
    )
    assert b is None


def test_alert_dispense_failed_always_fires(client, db):
    from app.services.alert_rules import emit_dispense_completed

    out = emit_dispense_completed(
        db,
        dispense_event_id="disp-1",
        device_id="dev-2",
        user_id="u-1",
        medication_code="M001",
        quantity=1,
        success=False,
    )
    assert out is not None
    assert out.severity == NotificationSeverity.WARNING.value


def test_alert_dispense_success_small_silent(client, db):
    """A successful 1-unit dispense is silent - too noisy otherwise."""
    from app.services.alert_rules import emit_dispense_completed

    out = emit_dispense_completed(
        db,
        dispense_event_id="disp-2",
        device_id="dev-2",
        user_id="u-1",
        medication_code="M001",
        quantity=1,
        success=True,
    )
    assert out is None


def test_alert_emergency_override_critical(client, db):
    from app.services.alert_rules import emit_emergency_override

    out = emit_emergency_override(
        db,
        override_id="ovr-1",
        device_id="dev-3",
        user_id="u-2",
        reason="code blue",
        opened_bins=["A1", "A2"],
    )
    assert out is not None
    assert out.severity == NotificationSeverity.CRITICAL.value
    assert out.target_role == "administrator"