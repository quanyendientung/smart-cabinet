"""End-to-end integration tests for complete workflows.

Phase A / Step 5 updates: /audit/events/upload, /audit/events/batch,
/dispense-events/upload, /dispense-events/batch all now require a
device-scoped JWT. The e2e flows below were updated to mint one for
the relevant upload steps.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token


def _mint_device_token(device_id: str) -> str:
    return create_access_token(
        data={"sub": device_id, "type": "device", "roles": ["device"]}
    )


def _device_headers(device_id: str) -> dict:
    return {"Authorization": f"Bearer {_mint_device_token(device_id)}"}


def _login_headers(client: TestClient, username: str, password: str) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


class TestAuthenticationWorkflow:
    """Test complete authentication workflow."""

    def test_full_login_to_logout_flow(self, client, test_user):
        """Test complete login -> operations -> logout flow."""
        login_response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "testpass123"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Verify token works
        users_response = client.get("/api/v1/users/", headers=headers)
        assert users_response.status_code == 200

        # Refresh token
        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": login_response.json()["refresh_token"]},
        )
        assert refresh_response.status_code == 200

        # Logout (requires the access token in Authorization)
        logout_response = client.post(
            "/api/v1/auth/logout", headers=headers
        )
        assert logout_response.status_code == 200


class TestDeviceRegistrationWorkflow:
    """Test device registration and heartbeat workflow."""

    def test_register_and_heartbeat(self, client, test_device, test_user):
        """Test registering device and sending heartbeats."""
        device_headers = _device_headers(test_device.id)

        heartbeat_response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json={
                "device_id": test_device.id,
                "status": "healthy",
                "uptime_seconds": 3600,
                "cpu_usage": 25.0,
                "memory_usage": 50.0,
                "disk_usage": 30.0,
                "temperature": 45.0,
                "active_sessions": 1,
                "pending_alerts": 0,
            },
            headers=device_headers,
        )
        assert heartbeat_response.status_code == 200

        # Verify status - requires clinical/admin auth (Phase A / Step 4).
        user_headers = _login_headers(client, "testuser", "testpass123")
        status_response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=user_headers,
        )
        assert status_response.status_code == 200


class TestDispensingWorkflow:
    """Test complete dispensing workflow."""

    def test_create_order_and_dispense(
        self, client, auth_headers, test_device, test_user, pharmacist_user
    ):
        """Test creating an order and dispensing medication."""
        # Step 1: Create order
        order_response = client.post(
            "/api/v1/orders/",
            json={
                "order_number": "E2E-ORD-001",
                "patient_id": "e2e-patient-001",
                "patient_name": "E2E Test Patient",
                "medication_code": "MORPHINE10",
                "drug_name": "Morphine Sulfate 10mg",
                "dosage": "10mg",
                "route": "IV",
                "frequency": "Q4H PRN",
                "prescribed_by": "Dr. Smith",
                "bin_id": "BIN-E2E-01",
                "quantity_ordered": 10,
                "controlled_level": "schedule_2",
                "device_id": test_device.id,
            },
            headers=auth_headers,
        )
        assert order_response.status_code == 201
        order_id = order_response.json()["id"]

        # Step 2: Upload dispense event with two-person verification
        # (Phase A / Step 5: device JWT required).
        dispense_response = client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "E2E-DISP-001",
                "device_id": test_device.id,
                "order_id": order_id,
                "user_id": test_user.id,
                "secondary_user_id": pharmacist_user.id,
                "bin_id": "BIN-E2E-01",
                "medication_code": "MORPHINE10",
                "quantity": 2,
                "success": True,
                "face_verified": True,
                "two_person_verified": True,
                "rfid_tags": ["E2E-RFID-001", "E2E-RFID-002"],
            },
            headers=_device_headers(test_device.id),
        )
        assert dispense_response.status_code == 200

        # Step 3: Record partial dispense in order
        update_response = client.patch(
            f"/api/v1/orders/{order_id}/dispense",
            params={"quantity": 2},
            headers=auth_headers,
        )
        assert update_response.status_code == 200

        # Step 4: Upload audit event (device JWT required).
        audit_response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "DISPENSE",
                "severity": "INFO",
                "details": {
                    "order_id": order_id,
                    "quantity": 2,
                    "two_person_verified": True,
                    "secondary_user": pharmacist_user.id,
                },
                "device_id": test_device.id,
                "user_id": test_user.id,
            },
            headers=_device_headers(test_device.id),
        )
        assert audit_response.status_code == 200


class TestSyncWorkflow:
    """Test synchronization workflow."""

    def test_full_sync_after_operations(
        self, client, auth_headers, test_user, test_device
    ):
        """Test full sync retrieves all created data."""
        device_headers = _device_headers(test_device.id)

        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {"method": "test"},
                "device_id": test_device.id,
            },
            headers=device_headers,
        )

        client.post(
            "/api/v1/dispense-events/upload",
            json={
                "event_id": "SYNC-TEST-001",
                "device_id": test_device.id,
                "order_id": "sync-order-001",
                "user_id": test_user.id,
                "quantity": 1,
                "success": True,
                "face_verified": True,
            },
            headers=device_headers,
        )

        sync_response = client.get(
            "/api/v1/sync/full",
            headers=auth_headers,
        )
        assert sync_response.status_code == 200

        data = sync_response.json()
        assert "syncId" in data
        assert "users" in data
        assert "orders" in data

        incremental_response = client.get(
            f"/api/v1/sync/incremental?device_id={test_device.id}",
            headers=auth_headers,
        )
        assert incremental_response.status_code == 200


class TestEmergencyWorkflow:
    """Test emergency access workflow."""

    def test_emergency_access_creates_audit_trail(self, client, test_device, admin_user):
        """Test that emergency access creates proper audit trail."""
        device_headers = _device_headers(test_device.id)

        emergency_response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "EMERGENCY_ACCESS",
                "severity": "CRITICAL",
                "details": {
                    "reason": "patient_emergency",
                    "override_level": "full_override",
                    "cabinet_id": test_device.id,
                    "acknowledged": True,
                },
                "device_id": test_device.id,
                "user_id": "EMERGENCY-USER",
            },
            headers=device_headers,
        )
        assert emergency_response.status_code == 200

        # Audit log list is admin-only (Phase A / Step 5). Verify that
        # the event was actually persisted by reading it back with admin
        # credentials.
        admin_headers = _login_headers(client, "admin", "admin123")
        events_response = client.get(
            "/api/v1/audit/events?event_type=EMERGENCY_ACCESS",
            headers=admin_headers,
        )
        assert events_response.status_code == 200
        assert any(
            e["event_type"] == "EMERGENCY_ACCESS" for e in events_response.json()
        )


class TestBatchOperationsWorkflow:
    """Test batch upload operations."""

    def test_batch_dispense_and_audit(self, client, test_device, test_user):
        """Test batch uploading dispense and audit events."""
        device_headers = _device_headers(test_device.id)

        dispense_batch = client.post(
            "/api/v1/dispense-events/batch",
            json={
                "events": [
                    {
                        "event_id": f"batch-disp-{i}",
                        "device_id": test_device.id,
                        "order_id": f"batch-order-{i}",
                        "user_id": test_user.id,
                        "quantity": 1,
                        "success": True,
                        "face_verified": True,
                    }
                    for i in range(5)
                ]
            },
            headers=device_headers,
        )
        assert dispense_batch.status_code == 200
        assert dispense_batch.json()["count"] == 5

        audit_batch = client.post(
            "/api/v1/audit/events/batch",
            json={
                "events": [
                    {
                        "event_type": "CONFIG_CHANGE",
                        "severity": "INFO",
                        "details": {"setting": f"setting_{i}"},
                        "device_id": test_device.id,
                        "user_id": test_user.id,
                    }
                    for i in range(3)
                ]
            },
            headers=device_headers,
        )
        assert audit_batch.status_code == 200
        assert audit_batch.json()["count"] == 3
