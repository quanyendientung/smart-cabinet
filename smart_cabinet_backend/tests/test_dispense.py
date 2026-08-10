"""Tests for dispense event endpoints.

Phase A / Step 5 updates: /upload and /batch now require a device-scoped
JWT whose sub must match the inbound device_id. /list is now restricted
to pharmacist-or-admin. Original tests asserted the unauthenticated
contract; they have been replaced with auth-aware versions.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _device_token(device_id: str) -> str:
    return create_access_token(
        data={"sub": device_id, "type": "device", "roles": ["device"]}
    )


def _device_headers(device_id: str) -> dict:
    return {"Authorization": f"Bearer {_device_token(device_id)}"}


def _pharm_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "pharmacist", "password": "pharm123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _admin_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------


class TestDispenseEventUpload:
    """Tests for POST /api/v1/dispense-events/upload"""

    def test_upload_requires_auth(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-001",
                "device_id": test_device.id,
                "user_id": test_user.id,
                "medication_code": "MORPHINE10",
                "quantity": 5,
                "success": True,
                "face_verified": True,
            },
        )
        assert response.status_code == 401

    def test_upload_rejects_user_jwt(self, client, test_device, test_user, auth_headers):
        response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-001",
                "device_id": test_device.id,
                "user_id": test_user.id,
                "medication_code": "MORPHINE10",
                "quantity": 5,
                "success": True,
                "face_verified": True,
            },
            headers=auth_headers,
        )
        assert response.status_code == 401

    def test_upload_dispense_event_success(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-001",
                "device_id": test_device.id,
                "order_id": "order-001",
                "user_id": test_user.id,
                "bin_id": "bin-01",
                "medication_code": "MORPHINE10",
                "quantity": 5,
                "success": True,
                "face_verified": True,
                "two_person_verified": False,
                "rfid_tags": ["RFID123"],
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["status"] == "created"
        assert "id" in data

    def test_upload_controlled_dispense(self, client, test_device, test_user, pharmacist_user):
        response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-002",
                "device_id": test_device.id,
                "order_id": "order-002",
                "user_id": test_user.id,
                "secondary_user_id": pharmacist_user.id,
                "bin_id": "bin-cont-01",
                "medication_code": "MORPHINE10",
                "quantity": 2,
                "success": True,
                "face_verified": True,
                "two_person_verified": True,
                "rfid_tags": ["RFID123", "RFID456"],
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200

    def test_upload_device_id_mismatch_is_403(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-mismatch",
                "device_id": "some-other-device",
                "order_id": "order-x",
                "user_id": test_user.id,
                "bin_id": "bin-01",
                "medication_code": "MORPHINE10",
                "quantity": 1,
                "success": True,
                "face_verified": True,
                "two_person_verified": False,
                "rfid_tags": [],
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 403

    def test_upload_emits_dispense_audit_event(
        self, client, db, test_device, test_user, auth_headers
    ):
        from app.models.audit import AuditLog

        client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "event-audit",
                "device_id": test_device.id,
                "order_id": "order-audit",
                "user_id": test_user.id,
                "bin_id": "bin-01",
                "medication_code": "MORPHINE10",
                "quantity": 1,
                "success": True,
                "face_verified": True,
                "two_person_verified": False,
                "rfid_tags": [],
            },
            headers=_device_headers(test_device.id),
        )

        rows = (
            db.query(AuditLog)
            .filter(AuditLog.event_type == "dispense.uploaded")
            .all()
        )
        assert any(r.device_id == test_device.id for r in rows)


# ---------------------------------------------------------------------------
# Batch
# ---------------------------------------------------------------------------


class TestDispenseEventBatch:
    """Tests for POST /api/v1/dispense-events/batch"""

    def test_batch_requires_auth(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/batch",
            json={
                "events": [
                    {
                        "event_id": "batch-event-001",
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                        "quantity": 1,
                        "success": True,
                        "face_verified": True,
                    }
                ]
            },
        )
        assert response.status_code == 401

    def test_batch_upload_success(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/batch",
            json={
                "events": [
                    {
                        "event_id": "batch-event-001",
                        "device_id": test_device.id,
                        "order_id": "order-001",
                        "user_id": test_user.id,
                        "quantity": 1,
                        "success": True,
                        "face_verified": True,
                    },
                    {
                        "event_id": "batch-event-002",
                        "device_id": test_device.id,
                        "order_id": "order-002",
                        "user_id": test_user.id,
                        "quantity": 2,
                        "success": True,
                        "face_verified": True,
                    },
                ]
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"
        assert data["count"] == 2

    def test_batch_mixed_device_ids_is_403(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/dispense-events/batch",
            json={
                "events": [
                    {
                        "event_id": "batch-good",
                        "device_id": test_device.id,
                        "order_id": "batch-order-good",
                        "user_id": test_user.id,
                        "bin_id": "bin-01",
                        "medication_code": "MORPHINE10",
                        "quantity": 1,
                        "success": True,
                        "face_verified": True,
                        "two_person_verified": False,
                        "rfid_tags": [],
                    },
                    {
                        "event_id": "batch-rogue",
                        "device_id": "rogue-device",
                        "order_id": "batch-order-rogue",
                        "user_id": test_user.id,
                        "bin_id": "bin-02",
                        "medication_code": "MORPHINE10",
                        "quantity": 1,
                        "success": True,
                        "face_verified": True,
                        "two_person_verified": False,
                        "rfid_tags": [],
                    },
                ]
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# List - now pharmacist-or-admin
# ---------------------------------------------------------------------------


class TestDispenseEventList:
    """Tests for GET /api/v1/dispense-events (pharmacist-or-admin)."""

    def _seed_event(self, client, test_device, test_user):
        client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "list-test-001",
                "device_id": test_device.id,
                "order_id": "order-001",
                "user_id": test_user.id,
                "quantity": 1,
                "success": True,
                "face_verified": True,
            },
            headers=_device_headers(test_device.id),
        )

    def test_list_requires_auth(self, client):
        response = client.get("/api/v1/dispense-events")
        assert response.status_code == 401

    def test_list_rejects_nurse(self, client, auth_headers):
        response = client.get("/api/v1/dispense-events", headers=auth_headers)
        assert response.status_code == 403

    def test_list_accepts_pharmacist(self, client, test_device, test_user, pharmacist_user):
        self._seed_event(client, test_device, test_user)
        response = client.get(
            "/api/v1/dispense-events",
            headers=_pharm_headers(client),
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_accepts_admin(self, client, test_device, test_user, admin_user):
        self._seed_event(client, test_device, test_user)
        response = client.get(
            "/api/v1/dispense-events",
            headers=_admin_headers(client),
        )
        assert response.status_code == 200

    def test_filter_by_device(self, client, test_device, test_user, pharmacist_user):
        response = client.get(
            f"/api/v1/dispense-events?device_id={test_device.id}",
            headers=_pharm_headers(client),
        )
        assert response.status_code == 200

    def test_limit_enforced(self, client, pharmacist_user):
        response = client.get(
            "/api/v1/dispense-events?limit=10000",
            headers=_pharm_headers(client),
        )
        assert response.status_code == 422
