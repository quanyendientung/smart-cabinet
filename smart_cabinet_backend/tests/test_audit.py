"""Tests for audit event endpoints.

Phase A / Step 5 updates: /events/upload and /events/batch now require
either a device-scoped JWT or an admin token. /events list is now
admin-only. The original tests asserted the unauthenticated contract;
they have been replaced/supplemented with auth-aware versions.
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


class TestAuditEventUpload:
    """Tests for POST /api/v1/audit/events/upload"""

    def test_upload_requires_auth(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {"method": "rfid"},
                "device_id": test_device.id,
                "user_id": test_user.id,
            },
        )
        assert response.status_code == 401

    def test_upload_device_jwt_matches_event(self, client, test_device, test_user):
        """Device-scoped JWT can upload events for its own device_id."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {"method": "rfid", "success": True},
                "device_id": test_device.id,
                "user_id": test_user.id,
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "created"

    def test_upload_device_jwt_mismatch_is_403(self, client, test_device, test_user):
        """Device cannot upload events for a different device_id."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {},
                "device_id": "some-other-device",
                "user_id": test_user.id,
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 403

    def test_upload_user_jwt_rejected(self, client, test_device, test_user, auth_headers):
        """Regular user token cannot upload audit events."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {},
                "device_id": test_device.id,
                "user_id": test_user.id,
            },
            headers=auth_headers,
        )
        assert response.status_code == 403

    def test_upload_admin_jwt_accepted(self, client, test_device, test_user, admin_user):
        """Admin can upload audit events."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "EMERGENCY_ACCESS",
                "severity": "CRITICAL",
                "details": {"reason": "patient_emergency"},
                "device_id": test_device.id,
                "user_id": test_user.id,
            },
            headers=_admin_headers(client),
        )
        assert response.status_code == 200, response.text

    def test_upload_critical_event(self, client, test_device):
        """Critical-severity event is accepted (device JWT)."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "EMERGENCY_ACCESS",
                "severity": "CRITICAL",
                "details": {
                    "reason": "patient_emergency",
                    "override_reason": "life_threatening",
                },
                "device_id": test_device.id,
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200


class TestAuditEventBatch:
    """Tests for POST /api/v1/audit/events/batch"""

    def test_batch_requires_auth(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/audit/events/batch",
            json={
                "events": [
                    {
                        "event_type": "LOGIN",
                        "severity": "INFO",
                        "details": {},
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                    }
                ]
            },
        )
        assert response.status_code == 401

    def test_batch_device_jwt(self, client, test_device, test_user):
        response = client.post(
            "/api/v1/audit/events/batch",
            json={
                "events": [
                    {
                        "event_type": "LOGIN",
                        "severity": "INFO",
                        "details": {"method": "face"},
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                    },
                    {
                        "event_type": "DISPENSE",
                        "severity": "INFO",
                        "details": {"order_id": "order-001"},
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                    },
                ]
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["status"] == "created"
        assert data["count"] == 2

    def test_batch_mixed_device_ids_is_403(self, client, test_device, test_user, admin_user):
        response = client.post(
            "/api/v1/audit/events/batch",
            json={
                "events": [
                    {
                        "event_type": "LOGIN",
                        "severity": "INFO",
                        "details": {},
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                    },
                    {
                        "event_type": "DISPENSE",
                        "severity": "INFO",
                        "details": {},
                        "device_id": "rogue-device",
                        "user_id": test_user.id,
                    },
                ]
            },
            headers=_device_headers(test_device.id),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# List - now admin-only
# ---------------------------------------------------------------------------


class TestAuditEventList:
    """Tests for GET /api/v1/audit/events (admin-only)."""

    def test_list_requires_auth(self, client):
        response = client.get("/api/v1/audit/events")
        assert response.status_code == 401

    def test_list_rejects_nurse(self, client, auth_headers):
        response = client.get("/api/v1/audit/events", headers=auth_headers)
        assert response.status_code == 403

    def test_list_admin_sees_events(self, client, test_device, test_user, admin_user):
        # Upload a few events first (via device JWT).
        for i in range(3):
            client.post(
                "/api/v1/audit/events/upload",
                json={
                    "event_type": "LOGIN",
                    "severity": "INFO",
                    "details": {"attempt": i},
                    "device_id": test_device.id,
                    "user_id": test_user.id,
                },
                headers=_device_headers(test_device.id),
            )

        response = client.get(
            "/api/v1/audit/events",
            headers=_admin_headers(client),
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3

    def test_filter_by_event_type(self, client, test_device, admin_user):
        for evt_type in ("LOGIN", "DISPENSE"):
            client.post(
                "/api/v1/audit/events/upload",
                json={
                    "event_type": evt_type,
                    "severity": "INFO",
                    "details": {},
                    "device_id": test_device.id,
                },
                headers=_device_headers(test_device.id),
            )

        response = client.get(
            "/api/v1/audit/events?event_type=LOGIN",
            headers=_admin_headers(client),
        )
        assert response.status_code == 200
        for event in response.json():
            assert event["event_type"] == "LOGIN"

    def test_filter_by_severity(self, client, test_device, admin_user):
        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "ERROR",
                "severity": "ERROR",
                "details": {"error": "test_error"},
                "device_id": test_device.id,
            },
            headers=_device_headers(test_device.id),
        )

        response = client.get(
            "/api/v1/audit/events?severity=ERROR",
            headers=_admin_headers(client),
        )
        assert response.status_code == 200

    def test_limit_enforced(self, client, admin_user):
        """Audit list is admin-only AND server cap is 200 rows."""
        response = client.get(
            "/api/v1/audit/events?limit=10000",
            headers=_admin_headers(client),
        )
        assert response.status_code == 422
