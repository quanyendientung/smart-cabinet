"""Tests for device management endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestDeviceRegistration:
    """Tests for POST /api/v1/devices/register"""
    
    def test_register_device_success(self, client):
        """Test registering a new device."""
        response = client.post(
            "/api/v1/devices/register",
            json={
                "device_id": "new-device-001",
                "device_name": "New Cabinet",
                "device_type": "smart_cabinet",
                "firmware_version": "1.0.0",
                "hardware_version": "1.0.0",
                "location": "Room 101",
                "department": "ICU",
                "capabilities": ["face_recognition", "rfid"],
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["deviceId"] == "new-device-001"
        assert data["status"] == "created"
    
    def test_register_existing_device(self, client, test_device):
        """Test registering an already registered device."""
        response = client.post(
            "/api/v1/devices/register",
            json={
                "device_id": test_device.id,
                "device_name": "Updated Cabinet",
                "device_type": "smart_cabinet",
                "capabilities": ["face_recognition"],
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "updated"


class TestDeviceHeartbeat:
    """Tests for POST /api/v1/devices/{device_id}/heartbeat"""
    
    def test_heartbeat_success(self, client, test_device):
        """Test sending device heartbeat."""
        response = client.post(
            f"/api/v1/devices/{test_device.id}/heartbeat",
            json={
                "device_id": test_device.id,
                "status": "healthy",
                "uptime_seconds": 3600,
                "cpu_usage": 25.5,
                "memory_usage": 50.0,
                "disk_usage": 30.0,
                "temperature": 45.0,
                "active_sessions": 2,
                "pending_alerts": 0,
            }
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
    
    def test_heartbeat_device_not_found(self, client):
        """Test heartbeat for nonexistent device."""
        response = client.post(
            "/api/v1/devices/nonexistent/heartbeat",
            json={
                "device_id": "nonexistent",
                "status": "healthy",
                "uptime_seconds": 100,
                "cpu_usage": 10.0,
                "memory_usage": 20.0,
                "disk_usage": 10.0,
            }
        )
        
        assert response.status_code == 404


class TestDeviceStatus:
    """Tests for GET /api/v1/devices/{device_id}/status"""
    
    def test_get_device_status(self, client, auth_headers, test_device):
        """Test getting device status."""
        response = client.get(
            f"/api/v1/devices/{test_device.id}/status",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["deviceId"] == test_device.id
        assert "isOnline" in data
        assert "status" in data


class TestDeviceConfig:
    """Tests for GET /api/v1/devices/{device_id}/config"""
    
    def test_get_device_config(self, client, auth_headers, test_device):
        """Test getting device configuration."""
        response = client.get(
            f"/api/v1/devices/{test_device.id}/config",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["deviceId"] == test_device.id
        assert "capabilities" in data
