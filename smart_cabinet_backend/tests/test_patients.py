"""Tests for patient endpoints.

Phase A / Step 5: all patient endpoints now require clinical-or-admin
auth (PHI). ``/{patient_mrn}/sync-his`` is admin-only.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import get_password_hash
from app.models.user import EntityStatus, User, UserRole


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _admin_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _pharm_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "pharmacist", "password": "pharm123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def biomed_user(db):
    user = User(
        id="biomed-patient-001",
        employee_code="EMP-BIOMED-P",
        username="biomed_p",
        email="biomed_p@example.com",
        hashed_password=get_password_hash("biomed123"),
        full_name="Biomed Patient",
        role=UserRole.BIOMEDICAL_ENGINEER,
        department="Engineering",
        status=EntityStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    return user


def _biomed_headers(client: TestClient, biomed_user) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "biomed_p", "password": "biomed123"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _patient_payload(mrn: str = "MRN-001") -> dict:
    return {
        "mrn": mrn,
        "first_name": "John",
        "last_name": "Doe",
        "date_of_birth": "1980-01-01",
        "gender": "M",
        "address": "1 Main St",
        "phone": "555-0001",
        "email": "john@example.com",
    }


# ---------------------------------------------------------------------------
# GET /patients/
# ---------------------------------------------------------------------------


class TestPatientList:
    def test_list_requires_auth(self, client):
        resp = client.get("/api/v1/patients/")
        assert resp.status_code == 401

    def test_list_rejects_biomed(self, client, biomed_user):
        resp = client.get(
            "/api/v1/patients/",
            headers=_biomed_headers(client, biomed_user),
        )
        assert resp.status_code == 403

    def test_list_accepts_nurse(self, client, auth_headers):
        resp = client.get("/api/v1/patients/", headers=auth_headers)
        assert resp.status_code == 200

    def test_list_accepts_admin(self, client, admin_user):
        resp = client.get("/api/v1/patients/", headers=_admin_headers(client))
        assert resp.status_code == 200

    def test_list_returns_brief_only(self, client, db, auth_headers):
        """The list endpoint must NOT leak address / phone / email /
        allergies / medical_conditions. Use the per-id endpoint for
        those."""
        from datetime import date

        from app.models.patient import Patient

        p = Patient(
            id="phi-patient-001",
            mrn="MRN-PHI-001",
            first_name="Alice",
            last_name="Phi",
            date_of_birth=date(1980, 1, 1),
            gender="F",
            address="123 Sensitive Lane",
            phone="555-LEAK-1",
            email="leak@example.com",
            allergies="peanuts",
            medical_conditions="diabetes",
        )
        db.add(p)
        db.commit()

        resp = client.get("/api/v1/patients/", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, dict)
        assert "patients" in body
        assert body["limit"] <= 100
        row = next(r for r in body["patients"] if r["id"] == p.id)
        for forbidden in (
            "address",
            "phone",
            "email",
            "allergies",
            "medical_conditions",
            "date_of_birth",
        ):
            assert forbidden not in row, forbidden

    def test_list_limit_enforced(self, client, auth_headers):
        resp = client.get("/api/v1/patients/?limit=10000", headers=auth_headers)
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# GET /patients/search
# ---------------------------------------------------------------------------


class TestPatientSearch:
    def test_search_requires_auth(self, client):
        resp = client.get("/api/v1/patients/search?q=jo")
        assert resp.status_code == 401

    def test_search_rejects_biomed(self, client, biomed_user):
        resp = client.get(
            "/api/v1/patients/search?q=jo",
            headers=_biomed_headers(client, biomed_user),
        )
        assert resp.status_code == 403

    def test_search_accepts_nurse(self, client, auth_headers):
        resp = client.get(
            "/api/v1/patients/search?q=jo",
            headers=auth_headers,
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# GET /patients/{id}
# ---------------------------------------------------------------------------


class TestPatientGet:
    def test_get_404_when_unauthenticated(self, client):
        resp = client.get("/api/v1/patients/no-such-id")
        assert resp.status_code == 401

    def test_get_rejects_biomed(self, client, biomed_user):
        resp = client.get(
            "/api/v1/patients/no-such-id",
            headers=_biomed_headers(client, biomed_user),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /patients/
# ---------------------------------------------------------------------------


class TestPatientCreate:
    def test_create_requires_auth(self, client):
        resp = client.post("/api/v1/patients/", json=_patient_payload())
        assert resp.status_code == 401

    def test_create_rejects_biomed(self, client, biomed_user):
        resp = client.post(
            "/api/v1/patients/",
            json=_patient_payload(),
            headers=_biomed_headers(client, biomed_user),
        )
        assert resp.status_code == 403

    def test_create_accepts_nurse(self, client, auth_headers):
        resp = client.post(
            "/api/v1/patients/",
            json=_patient_payload("MRN-NEW-001"),
            headers=auth_headers,
        )
        assert resp.status_code == 201, resp.text


# ---------------------------------------------------------------------------
# POST /patients/{mrn}/sync-his - admin-only
# ---------------------------------------------------------------------------


class TestPatientSyncHis:
    def test_sync_his_requires_auth(self, client):
        resp = client.post("/api/v1/patients/MRN-001/sync-his")
        assert resp.status_code == 401

    def test_sync_his_rejects_nurse(self, client, auth_headers, test_user):
        resp = client.post(
            "/api/v1/patients/MRN-001/sync-his",
            headers=auth_headers,
        )
        # Sync-his is admin-only; nurse expects 403.
        assert resp.status_code == 403

    def test_sync_his_rejects_biomed(self, client, biomed_user):
        resp = client.post(
            "/api/v1/patients/MRN-001/sync-his",
            headers=_biomed_headers(client, biomed_user),
        )
        assert resp.status_code == 403
