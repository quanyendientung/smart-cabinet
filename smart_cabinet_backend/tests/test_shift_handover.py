"""Phase B / Step 2 — shift handover API tests.

Exercises the surface exposed by the dual-auth router:

* ``POST /dual-auth/handover``                 initiate
* ``POST /dual-auth/handover/sign``           sign (outgoing / incoming)
* ``POST /dual-auth/handover/{id}/cancel``   cancel (admin)
* ``POST /dual-auth/handover/{id}/complete-checklist``
* ``GET  /dual-auth/handover/``              list
* ``GET  /dual-auth/handover/{id}``          get one
* ``GET  /dual-auth/handover/{id}/checklist``
* ``GET  /dual-auth/handover/checklist-preview``
* ``POST /dual-auth/handover/expire-stale``

Also tests the state machine transitions in the service layer.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest

from app.models.shift_handover import HandoverStatus, ShiftHandover
from app.services.shift_handover import (
    cancel,
    complete_checklist,
    expire_stale,
    generate_checklist_summary,
    initiate,
    list_handoffs,
    sign,
)


# ── helpers ─────────────────────────────────────────────────────────────────


def _seed(db, *, device, outgoing, incoming, window_minutes=15, status=HandoverStatus.PENDING):
    """Create a handover using real fixture objects."""
    h = initiate(
        db,
        device_id=device.id,
        outgoing_user_id=outgoing.id,
        incoming_user_id=incoming.id,
        window_minutes=window_minutes,
    )
    if status != HandoverStatus.PENDING:
        h.status = status
    db.commit()
    db.refresh(h)
    return h


# ── service: initiate ───────────────────────────────────────────────────────


def test_initiate_creates_pending_handover(db, test_device, test_user, admin_user):
    h = initiate(
        db,
        device_id=test_device.id,
        outgoing_user_id=test_user.id,
        incoming_user_id=admin_user.id,
        window_minutes=10,
    )
    db.commit()
    db.refresh(h)
    assert h.status == HandoverStatus.PENDING
    assert h.outgoing_user_id == test_user.id
    assert h.incoming_user_id == admin_user.id
    assert h.checklist_completed is False
    delta = h.window_expires_at - datetime.utcnow()
    assert 9 <= delta.total_seconds() / 60 <= 11


def test_initiate_rejects_unknown_device(db, test_user, admin_user):
    with pytest.raises(ValueError, match="not found or not registered"):
        initiate(
            db,
            device_id="not-a-real-device",
            outgoing_user_id=test_user.id,
            incoming_user_id=admin_user.id,
        )


def test_initiate_rejects_unknown_user(db, test_device, admin_user):
    with pytest.raises(ValueError, match="not found or not active"):
        initiate(
            db,
            device_id=test_device.id,
            outgoing_user_id="not-a-user",
            incoming_user_id=admin_user.id,
        )


def test_initiate_rejects_same_user(db, test_device, test_user):
    with pytest.raises(ValueError, match="must be different"):
        initiate(
            db,
            device_id=test_device.id,
            outgoing_user_id=test_user.id,
            incoming_user_id=test_user.id,
        )


def test_initiate_rejects_open_handover_for_same_device(db, test_device, test_user, admin_user):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    with pytest.raises(ValueError, match="already exists"):
        initiate(
            db,
            device_id=test_device.id,
            outgoing_user_id=test_user.id,
            incoming_user_id=admin_user.id,
        )


# ── service: sign ────────────────────────────────────────────────────────────


def test_sign_outgoing_advances_to_outgoing_signed(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    signed = sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)
    db.commit()
    assert signed.status == HandoverStatus.OUTGOING_SIGNED
    assert signed.outgoing_signed_at is not None
    assert signed.incoming_signed_at is None


def test_sign_incoming_after_outgoing_advances_to_incoming_signed(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)
    db.commit()
    signed = sign(db, handover_id=h.id, role="incoming", actor_user_id=admin_user.id)
    db.commit()
    # Both signed but checklist not done -> stays in INCOMING_SIGNED.
    assert signed.status == HandoverStatus.INCOMING_SIGNED


def test_sign_both_signed_with_checklist_completes(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)
    complete_checklist(db, handover_id=h.id, checklist_items=[], actor_user_id=admin_user.id)
    db.commit()
    signed = sign(db, handover_id=h.id, role="incoming", actor_user_id=admin_user.id)
    db.commit()
    assert signed.status == HandoverStatus.COMPLETED
    assert signed.completed_at is not None


def test_sign_rejects_wrong_user(db, test_device, test_user, admin_user):
    """admin_user tries to sign as 'incoming' but test_user is the incoming party."""
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    with pytest.raises(ValueError, match="cannot sign as incoming"):
        sign(db, handover_id=h.id, role="incoming", actor_user_id=test_user.id)


def test_sign_rejects_duplicate(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)
    db.commit()
    with pytest.raises(ValueError, match="already signed"):
        sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)


def test_sign_rejects_terminal_state(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user, status=HandoverStatus.COMPLETED)
    with pytest.raises(ValueError, match="terminal state"):
        sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)


# ── service: complete_checklist ──────────────────────────────────────────────


def test_complete_checklist_sets_flag(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    items = [
        {"type": "inventory_low", "description": "Aspirin: 5/10 units", "count": 1, "severity": "warning"}
    ]
    updated = complete_checklist(
        db, handover_id=h.id, checklist_items=items, actor_user_id=admin_user.id
    )
    db.commit()
    assert updated.checklist_completed is True
    assert len(updated.checklist_items) == 1


def test_complete_checklist_triggers_completion_when_both_signed(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    sign(db, handover_id=h.id, role="outgoing", actor_user_id=test_user.id)
    complete_checklist(db, handover_id=h.id, checklist_items=[], actor_user_id=admin_user.id)
    db.commit()
    signed = sign(db, handover_id=h.id, role="incoming", actor_user_id=admin_user.id)
    db.commit()
    assert signed.status == HandoverStatus.COMPLETED


# ── service: cancel ─────────────────────────────────────────────────────────


def test_cancel(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    cancelled = cancel(
        db, handover_id=h.id, cancelled_by=admin_user.id, reason="shift cancelled"
    )
    db.commit()
    assert cancelled.status == HandoverStatus.CANCELLED
    assert cancelled.cancel_reason == "shift cancelled"
    assert cancelled.cancelled_at is not None


def test_cancel_rejects_terminal(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user, status=HandoverStatus.COMPLETED)
    with pytest.raises(ValueError, match="terminal state"):
        cancel(db, handover_id=h.id, cancelled_by=admin_user.id, reason="oops")


# ── service: expire_stale ───────────────────────────────────────────────────


def test_expire_stale_marks_expired(db, test_device, test_user, admin_user):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user, window_minutes=-1)
    count = expire_stale(db)
    db.commit()
    assert count == 1
    db.refresh(h)
    assert h.status == HandoverStatus.EXPIRED


def test_expire_stale_ignores_active(db, test_device, test_user, admin_user):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user, window_minutes=60)
    count = expire_stale(db)
    db.commit()
    assert count == 0


# ── service: list_handoffs ──────────────────────────────────────────────────


def test_list_handoffs_filters_by_device(db, test_device, test_user, admin_user):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    rows, total = list_handoffs(db, device_id=test_device.id)
    assert total >= 1
    assert all(r.device_id == test_device.id for r in rows)


def test_list_handoffs_filters_by_status(db, test_device, test_device_2, test_user, admin_user):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    _seed(db, device=test_device_2, outgoing=test_user, incoming=admin_user, status=HandoverStatus.COMPLETED)
    rows, total = list_handoffs(db, status="pending")
    assert total >= 1
    assert all(r.status == HandoverStatus.PENDING for r in rows)


def test_list_handoffs_filters_by_user(db, test_device, test_user, admin_user):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    rows, total = list_handoffs(db, user_id=test_user.id)
    assert total >= 1
    assert all(
        r.outgoing_user_id == test_user.id or r.incoming_user_id == test_user.id
        for r in rows
    )


# ── service: generate_checklist_summary ────────────────────────────────────


def test_generate_checklist_summary_empty(db, test_device):
    items, total, crit, warn = generate_checklist_summary(db, device_id=test_device.id)
    assert total == 0
    assert crit == 0
    assert warn == 0


# ── API: init ──────────────────────────────────────────────────────────────


def test_api_initiate_handover(client, db, test_device, test_user, admin_user, auth_headers):
    payload = {
        "device_id": test_device.id,
        "outgoing_user_id": test_user.id,
        "incoming_user_id": admin_user.id,
        "window_minutes": 5,
    }
    resp = client.post("/api/v1/dual-auth/handover", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "pending"
    assert "session_id" in body
    assert body["outgoing_user_id"] == test_user.id
    assert body["incoming_user_id"] == admin_user.id


def test_api_initiate_requires_auth(client, db, test_device, test_user, admin_user):
    payload = {
        "device_id": test_device.id,
        "outgoing_user_id": test_user.id,
        "incoming_user_id": admin_user.id,
    }
    resp = client.post("/api/v1/dual-auth/handover", json=payload)
    assert resp.status_code == 401


# ── API: sign ──────────────────────────────────────────────────────────────


def test_api_sign_outgoing(client, db, test_device, test_user, admin_user, auth_headers):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    resp = client.post(
        "/api/v1/dual-auth/handover/sign",
        json={"handover_id": h.id, "role": "outgoing"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "outgoing_signed"


# ── API: cancel ─────────────────────────────────────────────────────────────


def test_api_cancel_requires_admin(client, db, test_device, test_user, admin_user, auth_headers):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    # auth_headers is for test_user (nurse) — should be forbidden.
    resp = client.post(
        f"/api/v1/dual-auth/handover/{h.id}/cancel",
        json={"reason": "no reason"},
        headers=auth_headers,
    )
    assert resp.status_code == 403


def test_api_cancel_admin(client, db, test_device, test_user, admin_user, admin_auth_headers):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    resp = client.post(
        f"/api/v1/dual-auth/handover/{h.id}/cancel",
        json={"reason": "shift cancelled"},
        headers=admin_auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"


# ── API: list + get ───────────────────────────────────────────────────────


def test_api_list_handoffs(client, db, test_device, test_user, admin_user, auth_headers):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    resp = client.get("/api/v1/dual-auth/handover/", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "handoffs" in body
    assert body["total"] >= 1


def test_api_get_handover(client, db, test_device, test_user, admin_user, auth_headers):
    h = _seed(db, device=test_device, outgoing=test_user, incoming=admin_user)
    resp = client.get(f"/api/v1/dual-auth/handover/{h.id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == h.id


def test_api_get_handover_404(client, auth_headers):
    resp = client.get(
        f"/api/v1/dual-auth/handover/{uuid.uuid4()}", headers=auth_headers
    )
    assert resp.status_code == 404


# ── API: checklist preview ──────────────────────────────────────────────────


def test_api_checklist_preview(client, db, test_device, test_user, admin_user, admin_auth_headers):
    # Show all handover routes and their order
    handover_routes = [r.path for r in client.app.routes
                       if hasattr(r, 'path') and r.path.startswith('/api/v1/dual-auth/handover')]
    print("All handover routes:", handover_routes)
    resp = client.get(
        f"/api/v1/dual-auth/handover/checklist-preview?device_id={test_device.id}",
        headers=admin_auth_headers,
    )
    print("checklist-preview body:", resp.json())
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.json()}"
    body = resp.json()
    assert "items" in body
    assert "total" in body
    assert "critical_count" in body


# ── API: expire-stale ──────────────────────────────────────────────────────


def test_api_expire_stale_requires_admin(client, auth_headers):
    resp = client.post("/api/v1/dual-auth/handover/expire-stale", headers=auth_headers)
    assert resp.status_code == 403


def test_api_expire_stale(client, db, test_device, test_user, admin_user, admin_auth_headers):
    _seed(db, device=test_device, outgoing=test_user, incoming=admin_user, window_minutes=-1)
    resp = client.post("/api/v1/dual-auth/handover/expire-stale", headers=admin_auth_headers)
    assert resp.status_code == 200
    assert "expired" in resp.json()
