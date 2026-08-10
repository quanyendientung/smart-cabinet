"""Tests for Phase A / Step 3 - permission module extraction.

Covers the role x endpoint matrix implemented in
``app.core.permissions``. We exercise the dependencies directly rather
than mounting routers - the goal is to verify the access control
contract, not FastAPI's plumbing (already covered elsewhere).
"""

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.deps import get_current_user, get_db
from app.core.permissions import (
    require_admin,
    require_clinical_or_admin,
    require_nurse_or_admin,
    require_pharmacist,
    require_pharmacist_or_admin,
    require_role,
    user_has_any_role,
)
from app.core.security import get_password_hash
from app.models.user import EntityStatus, User, UserRole
from tests.conftest import override_get_db


# ---------------------------------------------------------------------------
# Test app that exposes each require_role helper as a separate route so
# we can hit them via TestClient and verify the matrix end-to-end.
# ---------------------------------------------------------------------------


def _build_test_app() -> FastAPI:
    """Standalone FastAPI app that wires the matrix deps + the real get_db."""
    from app.core.database import get_db as _real_get_db

    app = FastAPI()

    @app.get("/admin-only")
    def admin_only(_user: User = Depends(require_admin)):
        return {"ok": True}

    @app.get("/pharm-only")
    def pharm_only(_user: User = Depends(require_pharmacist)):
        return {"ok": True}

    @app.get("/pharm-or-admin")
    def pharm_or_admin(_user: User = Depends(require_pharmacist_or_admin)):
        return {"ok": True}

    @app.get("/nurse-or-admin")
    def nurse_or_admin(_user: User = Depends(require_nurse_or_admin)):
        return {"ok": True}

    @app.get("/clinical-or-admin")
    def clinical_or_admin(_user: User = Depends(require_clinical_or_admin)):
        return {"ok": True}

    @app.get("/any-active")
    def any_active(_user: User = Depends(get_current_user)):
        return {"ok": True}

    @app.get("/biomed-only")
    def biomed_only(_user: User = Depends(require_role(UserRole.BIOMEDICAL_ENGINEER))):
        return {"ok": True}

    @app.get("/multi")
    def multi(_user: User = Depends(require_role(UserRole.DOCTOR, UserRole.PHARMACIST))):
        return {"ok": True}

    # Use the same in-memory DB the rest of the suite uses.
    app.dependency_overrides[_real_get_db] = override_get_db
    return app


@pytest.fixture
def perm_app(db):
    """Fresh FastAPI app for the matrix tests, sharing the suite's in-memory DB."""
    return _build_test_app()


@pytest.fixture
def perm_client(perm_app, db):
    """TestClient bound to ``perm_app`` (does NOT touch the main app)."""
    return TestClient(perm_app)


def _login(client: TestClient, username: str, password: str) -> str:
    """Login via the main app's auth endpoint (the matrix app has no /login)."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def biomed_user(db):
    user = User(
        id="biomed-001",
        employee_code="EMP-BIOMED",
        username="biomed",
        email="biomed@example.com",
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


@pytest.fixture
def doctor_user(db):
    user = User(
        id="doctor-001",
        employee_code="EMP-DOC",
        username="doctor",
        email="doctor@example.com",
        hashed_password=get_password_hash("doc123"),
        full_name="Dr Doctor",
        role=UserRole.DOCTOR,
        department="ICU",
        status=EntityStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------------------
# require_role factory
# ---------------------------------------------------------------------------


class TestRequireRoleFactory:
    """The factory builds a dep that only allows listed roles."""

    def test_empty_allowed_roles_raises_at_construction(self):
        with pytest.raises(ValueError):
            require_role()

    def test_factory_rejects_user_not_in_allowed(self, db):
        from app.core.permissions import require_role as _rr

        dep = _rr(UserRole.ADMINISTRATOR)
        # Pass a NURSE in - should raise HTTPException(403)
        user = User(
            id="u-1", employee_code="x", username="x", email="x@x",
            hashed_password="x", full_name="X", role=UserRole.NURSE,
            status=EntityStatus.ACTIVE,
        )
        with pytest.raises(HTTPException) as exc_info:
            dep(current_user=user)
        assert exc_info.value.status_code == 403

    def test_factory_accepts_listed_role(self):
        dep = require_role(UserRole.PHARMACIST, UserRole.ADMINISTRATOR)
        user = User(
            id="u-2", employee_code="y", username="y", email="y@y",
            hashed_password="y", full_name="Y", role=UserRole.PHARMACIST,
            status=EntityStatus.ACTIVE,
        )
        # Should NOT raise - pharmacist is allowed.
        assert dep(current_user=user).id == "u-2"


# ---------------------------------------------------------------------------
# user_has_any_role helper
# ---------------------------------------------------------------------------


class TestUserHasAnyRole:
    def test_matches_enum_member(self):
        user = User(role=UserRole.PHARMACIST, status=EntityStatus.ACTIVE)
        assert user_has_any_role(user, [UserRole.PHARMACIST]) is True

    def test_matches_string_value(self):
        user = User(role=UserRole.PHARMACIST, status=EntityStatus.ACTIVE)
        assert user_has_any_role(user, ["pharmacist"]) is True

    def test_no_match(self):
        user = User(role=UserRole.NURSE, status=EntityStatus.ACTIVE)
        assert user_has_any_role(user, [UserRole.ADMINISTRATOR]) is False


# ---------------------------------------------------------------------------
# End-to-end role matrix via FastAPI router
# ---------------------------------------------------------------------------


class TestRoleMatrixE2E:
    """Hit each named dep via TestClient and verify the matrix."""

    def test_admin_can_hit_admin_only(self, perm_client, admin_auth_headers):
        assert perm_client.get("/admin-only", headers=admin_auth_headers).status_code == 200

    def test_nurse_cannot_hit_admin_only(self, perm_client, auth_headers):
        resp = perm_client.get("/admin-only", headers=auth_headers)
        assert resp.status_code == 403

    def test_admin_can_hit_pharm_or_admin(self, perm_client, admin_auth_headers):
        assert perm_client.get("/pharm-or-admin", headers=admin_auth_headers).status_code == 200

    def test_pharmacist_can_hit_pharm_or_admin(self, perm_client, client, pharmacist_user):
        token = _login(client, "pharmacist", "pharm123")
        headers = {"Authorization": f"Bearer {token}"}
        assert perm_client.get("/pharm-or-admin", headers=headers).status_code == 200

    def test_nurse_cannot_hit_pharm_or_admin(self, perm_client, auth_headers):
        assert perm_client.get("/pharm-or-admin", headers=auth_headers).status_code == 403

    def test_nurse_can_hit_nurse_or_admin(self, perm_client, auth_headers):
        assert perm_client.get("/nurse-or-admin", headers=auth_headers).status_code == 200

    def test_pharmacist_cannot_hit_nurse_or_admin(self, perm_client, client, pharmacist_user):
        token = _login(client, "pharmacist", "pharm123")
        headers = {"Authorization": f"Bearer {token}"}
        assert perm_client.get("/nurse-or-admin", headers=headers).status_code == 403

    def test_unauthenticated_request_is_401(self, perm_client):
        for path in (
            "/admin-only",
            "/pharm-only",
            "/pharm-or-admin",
            "/nurse-or-admin",
            "/clinical-or-admin",
            "/any-active",
        ):
            assert perm_client.get(path).status_code == 401, path

    def test_biomed_can_hit_biomed_only(self, perm_client, client, db, biomed_user):
        token = _login(client, "biomed", "biomed123")
        headers = {"Authorization": f"Bearer {token}"}
        assert perm_client.get("/biomed-only", headers=headers).status_code == 200

    def test_nurse_cannot_hit_biomed_only(self, perm_client, auth_headers):
        assert perm_client.get("/biomed-only", headers=auth_headers).status_code == 403

    def test_multi_accepts_doctor(self, perm_client, client, db, doctor_user):
        token = _login(client, "doctor", "doc123")
        headers = {"Authorization": f"Bearer {token}"}
        assert perm_client.get("/multi", headers=headers).status_code == 200

    def test_multi_rejects_nurse(self, perm_client, auth_headers):
        assert perm_client.get("/multi", headers=auth_headers).status_code == 403

    def test_any_active_accepts_nurse(self, perm_client, auth_headers):
        assert perm_client.get("/any-active", headers=auth_headers).status_code == 200

    def test_clinical_or_admin_rejects_biomed(self, perm_client, client, db, biomed_user):
        token = _login(client, "biomed", "biomed123")
        headers = {"Authorization": f"Bearer {token}"}
        resp = perm_client.get("/clinical-or-admin", headers=headers)
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Active-user enforcement still applies
# ---------------------------------------------------------------------------


class TestPermissionsRequireActiveUser:
    """``require_*`` must reject suspended / inactive callers via Step 2 chain."""

    def test_suspended_admin_is_rejected(self, perm_client, db, admin_user, admin_auth_headers):
        admin_user.status = EntityStatus.SUSPENDED
        db.commit()

        resp = perm_client.get("/admin-only", headers=admin_auth_headers)
        # ``get_current_active_user`` rejects suspended accounts with 403
        # before the role check fires.
        assert resp.status_code == 403

    def test_inactive_admin_is_rejected(self, perm_client, db, admin_user, admin_auth_headers):
        admin_user.status = EntityStatus.INACTIVE
        db.commit()

        resp = perm_client.get("/admin-only", headers=admin_auth_headers)
        assert resp.status_code == 403
