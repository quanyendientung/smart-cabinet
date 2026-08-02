"""Tests for user management endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestUserCreate:
    """Tests for POST /api/v1/users"""
    
    def test_create_user_success(self, client, admin_auth_headers):
        """Test creating a new user."""
        response = client.post(
            "/api/v1/users/",
            json={
                "employee_code": "NEW001",
                "username": "newuser",
                "password": "password123",
                "full_name": "New User",
                "role": "nurse",
                "department": "ICU",
            },
            headers=admin_auth_headers,
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "newuser"
        assert data["employee_code"] == "NEW001"
        assert data["role"] == "nurse"
    
    def test_create_user_duplicate_username(self, client, admin_auth_headers, test_user):
        """Test creating user with duplicate username."""
        response = client.post(
            "/api/v1/users/",
            json={
                "employee_code": "NEW001",
                "username": "testuser",  # Already exists
                "password": "password123",
                "full_name": "Duplicate User",
                "role": "nurse",
            },
            headers=admin_auth_headers,
        )
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]
    
    def test_create_user_unauthorized(self, client, auth_headers):
        """Test creating user without admin privileges."""
        response = client.post(
            "/api/v1/users/",
            json={
                "employee_code": "NEW001",
                "username": "newuser",
                "password": "password123",
                "full_name": "New User",
                "role": "nurse",
            },
            headers=auth_headers,  # Non-admin token
        )
        
        # Should fail or have limited access
        assert response.status_code in [401, 403, 404]


class TestUserList:
    """Tests for GET /api/v1/users"""
    
    def test_list_users_success(self, client, auth_headers, test_user):
        """Test listing users."""
        response = client.get("/api/v1/users/", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
    
    def test_list_users_filter_by_role(self, client, auth_headers, test_user, pharmacist_user):
        """Test filtering users by role."""
        response = client.get(
            "/api/v1/users/?role=nurse",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        for user in data:
            assert user["role"] == "nurse"


class TestUserGet:
    """Tests for GET /api/v1/users/{user_id}"""
    
    def test_get_user_success(self, client, auth_headers, test_user):
        """Test getting a specific user."""
        response = client.get(
            f"/api/v1/users/{test_user.id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_user.id
        assert data["username"] == test_user.username
    
    def test_get_user_not_found(self, client, auth_headers):
        """Test getting nonexistent user."""
        response = client.get(
            "/api/v1/users/nonexistent-id",
            headers=auth_headers
        )
        
        assert response.status_code == 404


class TestUserUpdate:
    """Tests for PATCH /api/v1/users/{user_id}"""
    
    def test_update_user_success(self, client, admin_auth_headers, test_user):
        """Test updating a user."""
        response = client.patch(
            f"/api/v1/users/{test_user.id}",
            json={"full_name": "Updated Name"},
            headers=admin_auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"
    
    def test_update_user_not_found(self, client, admin_auth_headers):
        """Test updating nonexistent user."""
        response = client.patch(
            "/api/v1/users/nonexistent-id",
            json={"full_name": "Test"},
            headers=admin_auth_headers,
        )
        
        assert response.status_code == 404


class TestUserSync:
    """Tests for GET /api/v1/users/sync"""
    
    def test_sync_users_success(self, client, auth_headers, test_user, pharmacist_user):
        """Test syncing users."""
        response = client.get("/api/v1/users/sync", headers=auth_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert "lastSyncTime" in data
        assert len(data["users"]) >= 2
