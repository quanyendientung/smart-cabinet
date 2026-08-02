"""Tests for dispense event endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestDispenseEventUpload:
    """Tests for POST /api/v1/dispense-events/upload"""
    
    def test_upload_dispense_event_success(self, client, test_device, test_user):
        """Test uploading a dispense event."""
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
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"
        assert "id" in data
    
    def test_upload_controlled_dispense(self, client, test_device, test_user, pharmacist_user):
        """Test uploading a controlled substance dispense with two-person verification."""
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
            }
        )
        
        assert response.status_code == 200


class TestDispenseEventBatch:
    """Tests for POST /api/v1/dispense-events/batch"""
    
    def test_batch_upload_success(self, client, test_device, test_user):
        """Test batch uploading dispense events."""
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
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"
        assert data["count"] == 2


class TestDispenseEventList:
    """Tests for GET /api/v1/dispense-events"""
    
    def test_list_dispense_events(self, client, auth_headers, test_device, test_user):
        """Test listing dispense events."""
        # First upload an event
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
            }
        )
        
        # List events
        response = client.get(
            "/api/v1/dispense-events",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_filter_by_device(self, client, auth_headers, test_device, test_user):
        """Test filtering dispense events by device."""
        response = client.get(
            f"/api/v1/dispense-events?device_id={test_device.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
