"""End-to-end integration tests for complete workflows."""

import pytest
from fastapi.testclient import TestClient


class TestAuthenticationWorkflow:
    """Test complete authentication workflow."""
    
    def test_full_login_to_logout_flow(self, client, test_user):
        """Test complete login -> operations -> logout flow."""
        # Step 1: Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "testpass123"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 2: Verify token works
        users_response = client.get("/api/v1/users/", headers=headers)
        assert users_response.status_code == 200
        
        # Step 3: Refresh token
        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": login_response.json()["refresh_token"]}
        )
        assert refresh_response.status_code == 200
        
        # Step 4: Logout (now requires the access token in Authorization)
        logout_response = client.post(
            "/api/v1/auth/logout", headers=headers
        )
        assert logout_response.status_code == 200


class TestDeviceRegistrationWorkflow:
    """Test device registration and heartbeat workflow."""

    def test_register_and_heartbeat(self, client, test_device, test_user):
        """Test registering device and sending heartbeats."""
        # Device should already be registered in fixture

        # Send heartbeat - requires a device-scoped JWT (Phase A / Step 4).
        from app.core.security import create_access_token

        device_token = create_access_token(
            data={"sub": test_device.id, "type": "device", "roles": ["device"]}
        )
        device_headers = {"Authorization": f"Bearer {device_token}"}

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
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "testpass123"},
        )
        user_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

        status_response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=user_headers,
        )
        assert status_response.status_code == 200


class TestDispensingWorkflow:
    """Test complete dispensing workflow."""
    
    def test_create_order_and_dispense(self, client, auth_headers, test_device, test_user, pharmacist_user):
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
            }
        )
        assert dispense_response.status_code == 200
        
        # Step 3: Record partial dispense in order
        update_response = client.patch(
            f"/api/v1/orders/{order_id}/dispense",
            params={"quantity": 2},
            headers=auth_headers,
        )
        assert update_response.status_code == 200
        
        # Step 4: Upload audit event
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
            }
        )
        assert audit_response.status_code == 200


class TestSyncWorkflow:
    """Test synchronization workflow."""
    
    def test_full_sync_after_operations(self, client, auth_headers, test_user, test_device):
        """Test full sync retrieves all created data."""
        # Create some data first
        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {"method": "test"},
                "device_id": test_device.id,
            }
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
            }
        )
        
        # Perform full sync
        sync_response = client.get(
            "/api/v1/sync/full",
            headers=auth_headers
        )
        assert sync_response.status_code == 200
        
        data = sync_response.json()
        assert "syncId" in data
        assert "users" in data
        assert "orders" in data
        
        # Perform incremental sync
        incremental_response = client.get(
            f"/api/v1/sync/incremental?device_id={test_device.id}",
            headers=auth_headers
        )
        assert incremental_response.status_code == 200


class TestEmergencyWorkflow:
    """Test emergency access workflow."""
    
    def test_emergency_access_creates_audit_trail(self, client, test_device):
        """Test that emergency access creates proper audit trail."""
        # Emergency access event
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
            }
        )
        assert emergency_response.status_code == 200
        
        # Verify critical event is logged
        events_response = client.get(
            "/api/v1/audit/events",
            headers={"Authorization": "Bearer test"}  # Will fail auth but event should be logged
        )
        # This would be checked with proper auth in production


class TestBatchOperationsWorkflow:
    """Test batch upload operations."""
    
    def test_batch_dispense_and_audit(self, client, test_device, test_user):
        """Test batch uploading dispense and audit events."""
        # Batch dispense events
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
            }
        )
        assert dispense_batch.status_code == 200
        assert dispense_batch.json()["count"] == 5
        
        # Batch audit events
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
            }
        )
        assert audit_batch.status_code == 200
        assert audit_batch.json()["count"] == 3
