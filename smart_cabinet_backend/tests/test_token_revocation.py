"""Tests for Phase A / Step 2 - token revocation and status re-check.

Covers:
  * ``revoke_token`` / ``is_token_revoked`` round-trip.
  * ``/auth/logout`` actually revokes the access token used for the call.
  * ``/auth/refresh`` rotates refresh tokens and revokes the old one.
  * ``/auth/me`` re-checks user.status on every call (suspended users
    get 403, even with a still-valid JWT).
  * Login rejects INACTIVE users.
  * Replay of a revoked refresh token is rejected.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import decode_token, is_token_revoked, revoke_token
from app.models.token_blacklist import TokenBlacklist
from app.models.user import EntityStatus, UserRole


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _login(client: TestClient, username: str, password: str) -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _decode_unverified_jwt(token: str) -> dict:
    """Decode a JWT without verifying it - we just want the jti / sub."""
    return decode_token(token)


# ---------------------------------------------------------------------------
# revoke_token / is_token_revoked
# ---------------------------------------------------------------------------


class TestRevokeToken:
    """Direct unit tests for the revocation helpers."""

    def test_revoke_then_check_returns_true(self, db):
        payload = {
            "jti": "abc123",
            "sub": "test-user-001",
            "exp": 9999999999,
        }
        assert revoke_token(
            db,
            jti=payload["jti"],
            user_id=payload["sub"],
            exp=payload["exp"],
        ) is True
        assert is_token_revoked(db, payload["jti"]) is True

    def test_revoke_is_idempotent(self, db):
        kwargs = dict(jti="dup", user_id="u", exp=9999999999)
        assert revoke_token(db, **kwargs) is True
        assert revoke_token(db, **kwargs) is False
        assert is_token_revoked(db, "dup") is True

    def test_revoke_empty_jti_raises(self, db):
        with pytest.raises(ValueError):
            revoke_token(db, jti="", user_id="u", exp=9999999999)


# ---------------------------------------------------------------------------
# Login / status re-check
# ---------------------------------------------------------------------------


class TestLoginStatusCheck:
    def test_inactive_user_cannot_login(self, client, db, test_user):
        test_user.status = EntityStatus.INACTIVE
        db.commit()

        response = client.post(
            "/api/v1/auth/login",
            json={"username": test_user.username, "password": "testpass123"},
        )
        assert response.status_code == 403
        assert "not active" in response.json()["detail"].lower()

    def test_suspended_user_cannot_login(self, client, db, test_user):
        test_user.status = EntityStatus.SUSPENDED
        db.commit()

        response = client.post(
            "/api/v1/auth/login",
            json={"username": test_user.username, "password": "testpass123"},
        )
        assert response.status_code == 403

    def test_active_user_logs_in(self, client, test_user):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": test_user.username, "password": "testpass123"},
        )
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# Logout actually revokes
# ---------------------------------------------------------------------------


class TestLogoutRevokes:
    def test_logout_revokes_access_token(self, client, test_user, db):
        tokens = _login(client, test_user.username, "testpass123")
        access = tokens["access_token"]
        jti = _decode_unverified_jwt(access)["jti"]

        # Pre-condition: token works.
        me_before = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"}
        )
        assert me_before.status_code == 200

        # Logout using the same token.
        logout = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access}"},
        )
        assert logout.status_code == 200

        # Token now blacklisted.
        assert is_token_revoked(db, jti) is True

        # And subsequent requests with the same token are rejected.
        me_after = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"}
        )
        assert me_after.status_code == 401

    def test_logout_without_token_is_rejected(self, client):
        response = client.post("/api/v1/auth/logout")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# Refresh-token rotation
# ---------------------------------------------------------------------------


class TestRefreshRotation:
    def test_refresh_replaces_refresh_token(self, client, test_user):
        tokens = _login(client, test_user.username, "testpass123")
        old_refresh = tokens["refresh_token"]
        old_jti = _decode_unverified_jwt(old_refresh)["jti"]

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        )
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["refresh_token"] != old_refresh

        new_jti = _decode_unverified_jwt(body["refresh_token"])["jti"]
        assert new_jti != old_jti

    def test_old_refresh_token_cannot_be_replayed(self, client, test_user, db):
        tokens = _login(client, test_user.username, "testpass123")
        old_refresh = tokens["refresh_token"]

        # First refresh consumes the old token.
        first = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        )
        assert first.status_code == 200

        # Second refresh with the same old token must fail.
        second = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        )
        assert second.status_code == 401

    def test_refresh_rejected_after_user_suspended(
        self, client, db, test_user
    ):
        tokens = _login(client, test_user.username, "testpass123")
        test_user.status = EntityStatus.SUSPENDED
        db.commit()

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# /me re-checks status
# ---------------------------------------------------------------------------


class TestMeRechecksStatus:
    def test_me_succeeds_for_active_user(self, client, auth_headers, test_user):
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["username"] == test_user.username

    def test_me_rejects_user_suspended_after_token_issued(
        self, client, db, test_user, auth_headers
    ):
        # Token was issued when test_user was ACTIVE.
        # Now suspend them and check that /me rejects the still-valid JWT.
        test_user.status = EntityStatus.SUSPENDED
        db.commit()

        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 403

    def test_me_rejects_user_soft_deleted(
        self, client, db, test_user, auth_headers
    ):
        test_user.status = EntityStatus.DELETED
        db.commit()

        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# TokenBlacklist table is exercised end-to-end
# ---------------------------------------------------------------------------


class TestTokenBlacklistModel:
    def test_blacklist_row_persisted(self, db):
        row = TokenBlacklist(
            jti="xyz",
            user_id="u",
            expires_at=__import__("datetime").datetime.utcnow(),
            token_type="access",
            reason="test",
        )
        db.add(row)
        db.commit()

        loaded = (
            db.query(TokenBlacklist).filter(TokenBlacklist.jti == "xyz").first()
        )
        assert loaded is not None
        assert loaded.token_type == "access"
        assert loaded.reason == "test"
