"""Tests for audit event endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestAuditEventUpload:
    """Tests for POST /api/v1/audit/events/upload"""
    
    def test_upload_audit_event_success(self, client, test_device, test_user):
        """Test uploading an audit event."""
        response = client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {"method": "rfid", "success": True},
                "device_id": test_device.id,
                "user_id": test_user.id,
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"
        assert "id" in data
    
    def test_upload_critical_event(self, client, test_device):
        """Test uploading a critical audit event."""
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
            }
        )
        
        assert response.status_code == 200


class TestAuditEventBatch:
    """Tests for POST /api/v1/audit/events/batch"""
    
    def test_batch_upload_success(self, client, test_device, test_user):
        """Test batch uploading audit events."""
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
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "created"
        assert data["count"] == 2


class TestAuditEventList:
    """Tests for GET /api/v1/audit/events"""
    
    def test_list_audit_events(self, client, auth_headers, test_device, test_user):
        """Test listing audit events."""
        # First upload some events
        for i in range(3):
            client.post(
                "/api/v1/audit/events/upload",
                json={
                    "event_type": "LOGIN",
                    "severity": "INFO",
                    "details": {"attempt": i},
                    "device_id": test_device.id,
                    "user_id": test_user.id,
                }
            )
        
        # List events
        response = client.get(
            "/api/v1/audit/events",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3
    
    def test_filter_by_event_type(self, client, auth_headers, test_device, test_user):
        """Test filtering audit events by type."""
        # Upload different event types
        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "LOGIN",
                "severity": "INFO",
                "details": {},
                "device_id": test_device.id,
            }
        )
        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "DISPENSE",
                "severity": "INFO",
                "details": {},
                "device_id": test_device.id,
            }
        )
        
        # Filter by LOGIN
        response = client.get(
            "/api/v1/audit/events?event_type=LOGIN",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        for event in data:
            assert event["event_type"] == "LOGIN"
    
    def test_filter_by_severity(self, client, auth_headers, test_device):
        """Test filtering by severity."""
        client.post(
            "/api/v1/audit/events/upload",
            json={
                "event_type": "ERROR",
                "severity": "ERROR",
                "details": {"error": "test_error"},
                "device_id": test_device.id,
            }
        )
        
        response = client.get(
            "/api/v1/audit/events?severity=ERROR",
            headers=auth_headers
        )
        
        assert response.status_code == 200
