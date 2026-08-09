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
        # Phase A / Step 6: list response is now a paginated envelope
        # containing UserBrief rows (no email / phone / RFID / face / etc).
        assert isinstance(data, dict)
        assert "users" in data
        assert "total" in data
        assert "skip" in data
        assert "limit" in data
        assert isinstance(data["users"], list)
        assert len(data["users"]) >= 1
        for u in data["users"]:
            assert set(u.keys()) >= {
                "id",
                "employee_code",
                "username",
                "full_name",
                "role",
                "department",
                "status",
            }
            assert "email" not in u
            assert "phone" not in u
            assert "rfid_uid" not in u

    def test_list_users_filter_by_role(self, client, auth_headers, test_user, pharmacist_user):
        """Test filtering users by role."""
        response = client.get(
            "/api/v1/users/?role=nurse",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        for user in data["users"]:
            assert user["role"] == "nurse"

    def test_list_users_limit_enforced(self, client, auth_headers, test_user):
        """Limit > 200 is rejected with 422 (server cap)."""
        response = client.get(
            "/api/v1/users/?limit=10000",
            headers=auth_headers,
        )
        assert response.status_code == 422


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

    def test_sync_users_invalid_since(self, client, auth_headers):
        """Malformed 'since' timestamp is 400, not 500."""
        response = client.get(
            "/api/v1/users/sync?since=not-a-date",
            headers=auth_headers,
        )
        assert response.status_code == 400
        assert "since" in response.json()["detail"]


class TestLastAdminGuard:
    """Guard that refuses to leave zero active administrators."""

    def test_delete_user_blocks_last_admin(self, client, admin_auth_headers, admin_user):
        """Only admin tries to soft-delete themselves -> 409."""
        response = client.delete(
            f"/api/v1/users/{admin_user.id}",
            headers=admin_auth_headers,
        )
        assert response.status_code == 409
        assert "zero active administrators" in response.json()["detail"]

    def test_update_user_blocks_self_demote(self, client, admin_auth_headers, admin_user):
        """Only admin PATCHes their own role down -> 409."""
        response = client.patch(
            f"/api/v1/users/{admin_user.id}",
            json={"role": "nurse"},
            headers=admin_auth_headers,
        )
        assert response.status_code == 409
        assert "zero active administrators" in response.json()["detail"]

    def test_update_user_blocks_self_suspend(self, client, admin_auth_headers, admin_user):
        """Only admin PATCHes their own status to suspended -> 409."""
        response = client.patch(
            f"/api/v1/users/{admin_user.id}",
            json={"status": "suspended"},
            headers=admin_auth_headers,
        )
        assert response.status_code == 409

    def test_delete_user_allowed_when_other_admin_exists(
        self, client, db, admin_auth_headers, admin_user
    ):
        """With a second admin present, deleting the first admin succeeds."""
        from app.core.security import get_password_hash
        from app.models.user import User, UserRole, EntityStatus

        second = User(
            id="admin-user-002",
            employee_code="ADMIN002",
            username="admin2",
            email="admin2@example.com",
            hashed_password=get_password_hash("admin123"),
            full_name="Second Admin",
            role=UserRole.ADMINISTRATOR,
            department="IT",
            status=EntityStatus.ACTIVE,
        )
        db.add(second)
        db.commit()

        response = client.delete(
            f"/api/v1/users/{admin_user.id}",
            headers=admin_auth_headers,
        )
        assert response.status_code == 204


class TestUserCreateInvalidRole:
    """Locks in the role-validation behavior added in commit 4432341."""

    def test_create_user_rejects_unknown_role(self, client, admin_auth_headers):
        """role='superuser' is rejected with 400, not silently coerced to NURSE."""
        response = client.post(
            "/api/v1/users/",
            json={
                "employee_code": "NEW002",
                "username": "newuser2",
                "password": "password123",
                "full_name": "New User Two",
                "role": "superuser",
            },
            headers=admin_auth_headers,
        )
        assert response.status_code == 400
        assert "Invalid role" in response.json()["detail"]
