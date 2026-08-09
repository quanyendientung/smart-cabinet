"""Tests for device management endpoints.

Phase A / Step 4 updates: many endpoints that were previously open or
auth-only are now role-gated and audit-logged. These tests assert the
new contract.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token, get_password_hash, verify_device_secret
from app.models.audit import AuditLog
from app.models.user import EntityStatus, User, UserRole


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _admin_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _nurse_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "testpass123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _device_token(device_id: str) -> str:
    return create_access_token(
        data={"sub": device_id, "type": "device", "roles": ["device"]}
    )


def _device_headers(device_id: str) -> dict:
    return {"Authorization": f"Bearer {_device_token(device_id)}"}


@pytest.fixture
def biomed_user(db):
    user = User(
        id="biomed-001",
        employee_code="EMP-BIOMED-2",
        username="biomed2",
        email="biomed2@example.com",
        hashed_password=get_password_hash("biomed123"),
        full_name="Biomed User",
        role=UserRole.BIOMEDICAL_ENGINEER,
        department="Engineering",
        status=EntityStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _biomed_headers(client: TestClient, biomed_user) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "biomed2", "password": "biomed123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ---------------------------------------------------------------------------
# /devices/register - now admin-only + emits device_secret
# ---------------------------------------------------------------------------


class TestDeviceRegistration:
    """Tests for POST /api/v1/devices/register"""

    def _reg_payload(self, device_id: str) -> dict:
        return {
            "device_id": device_id,
            "device_name": "New Cabinet",
            "device_type": "smart_cabinet",
            "firmware_version": "1.0.0",
            "hardware_version": "1.0.0",
            "location": "Room 101",
            "department": "ICU",
            "capabilities": ["face_recognition", "rfid"],
        }

    def test_register_device_requires_admin(self, client):
        response = client.post(
            "/api/v1/devices/register",
            json=self._reg_payload("unauth-device"),
        )
        assert response.status_code == 401

    def test_register_device_rejects_nurse(self, client, auth_headers):
        response = client.post(
            "/api/v1/devices/register",
            json=self._reg_payload("nurse-device"),
            headers=auth_headers,
        )
        assert response.status_code == 403

    def test_register_device_success_returns_secret(self, client, admin_user):
        headers = _admin_headers(client)
        device_id = "new-device-001"
        response = client.post(
            "/api/v1/devices/register",
            json=self._reg_payload(device_id),
            headers=headers,
        )

        assert response.status_code == 200, response.text
        data = response.json()
        assert data["deviceId"] == device_id
        assert data["status"] == "created"
        assert "deviceSecret" in data
        assert len(data["deviceSecret"]) >= 32
        assert "deviceSecretPrefix" in data
        assert len(data["deviceSecretPrefix"]) == 4

    def test_register_persists_secret_hash_not_plaintext(
        self, client, db, admin_user
    ):
        from app.models.device import Device

        headers = _admin_headers(client)
        response = client.post(
            "/api/v1/devices/register",
            json=self._reg_payload("hash-test-device"),
            headers=headers,
        )
        assert response.status_code == 200, response.text
        plaintext = response.json()["deviceSecret"]

        device = (
            db.query(Device).filter(Device.id == "hash-test-device").first()
        )
        assert device is not None
        assert device.device_secret_hash is not None
        assert device.device_secret_hash != plaintext  # never plaintext
        assert device.device_secret_prefix == plaintext[-4:]
        # Round-trip: the hash verifies the plaintext we returned.
        assert verify_device_secret(plaintext, device.device_secret_hash)

    def test_register_emits_audit_event(self, client, db, admin_user):
        from app.models.audit import AuditLog

        headers = _admin_headers(client)
        client.post(
            "/api/v1/devices/register",
            json=self._reg_payload("audit-device"),
            headers=headers,
        )

        rows = (
            db.query(AuditLog)
            .filter(AuditLog.event_type == "device.registered")
            .all()
        )
        assert any(r.device_id == "audit-device" for r in rows), (
            [r.event_type for r in rows]
        )

    def test_register_existing_device_returns_updated_without_secret(
        self, client, db, admin_user, test_device
    ):
        headers = _admin_headers(client)
        response = client.post(
            "/api/v1/devices/register",
            json=self._reg_payload(test_device.id),
            headers=headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "updated"
        # No secret is rotated / re-leaked on existing-device update.
        assert "deviceSecret" not in body


# ---------------------------------------------------------------------------
# /devices/{id}/heartbeat - now device-JWT only
# ---------------------------------------------------------------------------


class TestDeviceHeartbeat:
    """Tests for POST /api/v1/devices/{device_id}/heartbeat"""

    def _hb_payload(self, device_id: str) -> dict:
        return {
            "device_id": device_id,
            "status": "healthy",
            "uptime_seconds": 3600,
            "cpu_usage": 25.5,
            "memory_usage": 50.0,
            "disk_usage": 30.0,
            "temperature": 45.0,
            "active_sessions": 2,
            "pending_alerts": 0,
        }

    def test_heartbeat_requires_token(self, client, test_device):
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json=self._hb_payload(test_device.id),
        )
        assert response.status_code == 401

    def test_heartbeat_rejects_user_jwt(self, client, test_device, auth_headers):
        # A nurse's JWT must NOT be able to push heartbeats.
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json=self._hb_payload(test_device.id),
            headers=auth_headers,
        )
        assert response.status_code == 401

    def test_heartbeat_accepts_device_jwt(self, client, test_device, db):
        headers = _device_headers(test_device.id)
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json=self._hb_payload(test_device.id),
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_heartbeat_url_must_match_token_subject(
        self, client, test_device, db
    ):
        headers = _device_headers(test_device.id)
        response = client.post(
            "/api/v1/devices/some-other-device/heartbeat",
            json=self._hb_payload("some-other-device"),
            headers=headers,
        )
        assert response.status_code == 403

    def test_heartbeat_unknown_device_is_401(
        self, client, test_device, db
    ):
        # Device JWT signed for a device that does not exist in DB.
        headers = _device_headers("ghost-device")
        response = client.post(
            "/api/v1/devices/ghost-device/heartbeat",
            json=self._hb_payload("ghost-device"),
            headers=headers,
        )
        assert response.status_code == 401

    def test_heartbeat_device_not_online_is_403(
        self, client, test_device, db
    ):
        test_device.status = "offline"
        db.commit()
        headers = _device_headers(test_device.id)
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json=self._hb_payload(test_device.id),
            headers=headers,
        )
        assert response.status_code == 403

    def test_heartbeat_not_found_url(self, client, db):
        # Token is for a real device, URL references a different id.
        headers = _device_headers("real-but-different")
        response = client.post(
            "/api/v1/devices/never-registered/heartbeat",
            json=self._hb_payload("never-registered"),
            headers=headers,
        )
        # Token subject "real-but-different" is not registered.
        assert response.status_code == 401

    def test_degraded_health_emits_warning_audit(
        self, client, db, test_device
    ):
        headers = _device_headers(test_device.id)
        payload = self._hb_payload(test_device.id)
        payload["cpu_usage"] = 95.0  # above the 90% threshold
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json=payload,
            headers=headers,
        )
        assert response.status_code == 200

        rows = (
            db.query(AuditLog)
            .filter(AuditLog.event_type == "device.health.degraded")
            .all()
        )
        assert any(r.device_id == test_device.id for r in rows)


# ---------------------------------------------------------------------------
# /devices/{id}/status - now requires clinical/admin
# ---------------------------------------------------------------------------


class TestDeviceStatus:
    """Tests for GET /api/v1/devices/{device_id}/status"""

    def test_status_requires_auth(self, client, test_device):
        response = client.get(f"/api/v1/devices/{test_device.id}/status")
        assert response.status_code == 401

    def test_status_rejects_biomed(self, client, test_device, biomed_user):
        headers = _biomed_headers(client, biomed_user)
        response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=headers,
        )
        assert response.status_code == 403

    def test_status_accepts_nurse(self, client, test_device, auth_headers):
        response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["deviceId"] == test_device.id
        assert "isOnline" in data
        assert "status" in data

    def test_status_accepts_admin(self, client, test_device, admin_user):
        headers = _admin_headers(client)
        response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=headers,
        )
        assert response.status_code == 200

    def test_status_404_for_unknown(self, client, auth_headers):
        response = client.get(
            "/api/v1/devices/no-such-device/status",
            headers=auth_headers,
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# /devices/{id}/config - clinical/admin only
# ---------------------------------------------------------------------------


class TestDeviceConfig:
    """Tests for GET /api/v1/devices/{device_id}/config"""

    def test_config_accepts_nurse(self, client, test_device, auth_headers):
        response = client.get(
            f"/api/v1/devices/{test_device.id}/config",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["deviceId"] == test_device.id
        assert "capabilities" in data

    def test_config_rejects_biomed(self, client, test_device, biomed_user):
        headers = _biomed_headers(client, biomed_user)
        response = client.get(
            f"/api/v1/devices/{test_device.id}/config",
            headers=headers,
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# /devices/{id}/unlock - pharmacist-or-admin only (HIGH #2)
# ---------------------------------------------------------------------------


class TestDeviceUnlock:
    """Tests for POST /api/v1/devices/{device_id}/unlock"""

    def test_unlock_requires_auth(self, client, test_device):
        response = client.post(f"/api/v1/devices/{test_device.id}/unlock")
        assert response.status_code == 401

    def test_unlock_rejects_nurse(self, client, test_device, auth_headers):
        response = client.post(
            f"/api/v1/devices/{test_device.id}/unlock",
            headers=auth_headers,
        )
        assert response.status_code == 403

    def test_unlock_rejects_biomed(self, client, test_device, biomed_user):
        headers = _biomed_headers(client, biomed_user)
        response = client.post(
            f"/api/v1/devices/{test_device.id}/unlock",
            headers=headers,
        )
        assert response.status_code == 403

    def test_unlock_accepts_admin_and_emits_audit(
        self, client, test_device, db, admin_user
    ):
        headers = _admin_headers(client)
        response = client.post(
            f"/api/v1/devices/{test_device.id}/unlock",
            headers=headers,
        )
        # May return 200 (ws bridge OK) or 503 (no ws in test) - both
        # are still "the dep accepted the caller". 503 indicates the
        # WebSocket bridge raised, which is fine - the audit row must
        # still be present in either case.
        assert response.status_code in (200, 503)

        rows = (
            db.query(AuditLog)
            .filter(AuditLog.event_type.in_(["device.unlock", "device.unlock.failed"]))
            .all()
        )
        assert any(r.user_id == admin_user.id for r in rows)

    def test_unlock_404_for_unknown(self, client, admin_user):
        headers = _admin_headers(client)
        response = client.post(
            "/api/v1/devices/no-such-device/unlock",
            headers=headers,
        )
        assert response.status_code == 404