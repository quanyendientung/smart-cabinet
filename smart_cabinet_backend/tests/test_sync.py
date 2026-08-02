"""Tests for sync endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestFullSync:
    """Tests for GET /api/v1/sync/full"""
    
    def test_full_sync_success(self, client, auth_headers, test_user, pharmacist_user):
        """Test full sync."""
        response = client.get(
            "/api/v1/sync/full",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "syncId" in data
        assert "lastSyncTime" in data
        assert "users" in data
        assert "orders" in data
        assert "hasMore" in data
    
    def test_full_sync_with_device(self, client, auth_headers, test_device):
        """Test full sync with device filter."""
        response = client.get(
            f"/api/v1/sync/full?device_id={test_device.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "orders" in data


class TestIncrementalSync:
    """Tests for GET /api/v1/sync/incremental"""
    
    def test_incremental_sync_success(self, client, auth_headers, test_device):
        """Test incremental sync."""
        response = client.get(
            f"/api/v1/sync/incremental?device_id={test_device.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "syncId" in data
        assert "lastSyncTime" in data
        assert "hasMore" in data
    
    def test_incremental_sync_with_since(self, client, auth_headers, test_device):
        """Test incremental sync with since parameter."""
        response = client.get(
            f"/api/v1/sync/incremental?device_id={test_device.id}&since=2026-07-01T00:00:00Z",
            headers=auth_headers
        )
        
        assert response.status_code == 200
