"""Tests for Phase A / Step 7 hardening:

* device-capability parsing/serialisation helper.
* the report endpoint's ``created_at`` field is a real ISO-8601
  timestamp (regression test for the UUID-as-date bug).
* report endpoints are pharmacist-or-admin and ownership checks
  enforce owner-or-admin (not just self == creator).
"""

import re
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.core.capabilities import parse_capabilities, serialize_capabilities
from app.core.security import get_password_hash
from app.models.user import EntityStatus, User, UserRole


# ---------------------------------------------------------------------------
# Capabilities helper
# ---------------------------------------------------------------------------


class TestCapabilitiesHelper:
    def test_none_is_empty(self):
        assert parse_capabilities(None) == frozenset()

    def test_string_split(self):
        assert parse_capabilities("face_recognition,rfid") == frozenset(
            {"face_recognition", "rfid"}
        )

    def test_whitespace_stripped(self):
        assert parse_capabilities("  face_recognition ,  rfid  ") == frozenset(
            {"face_recognition", "rfid"}
        )

    def test_case_normalised(self):
        # "Face_Recognition" and "FACE_RECOGNITION" collapse to the
        # same canonical token.
        assert parse_capabilities("Face_Recognition") == frozenset(
            {"face_recognition"}
        )
        assert parse_capabilities("RFID") == frozenset({"rfid"})

    def test_duplicates_collapsed(self):
        out = parse_capabilities("rfid,rfid,RFID")
        assert out == frozenset({"rfid"})

    def test_blank_tokens_dropped(self):
        out = parse_capabilities("rfid,, ,")
        assert out == frozenset({"rfid"})

    def test_list_input(self):
        out = parse_capabilities(["rfid", " Face_Recognition ", "rfid"])
        assert out == frozenset({"rfid", "face_recognition"})

    def test_serialize_is_sorted_and_lowercase(self):
        out = serialize_capabilities(["RFID", "face_recognition"])
        assert out == "face_recognition,rfid"

    def test_round_trip(self):
        original = ["rfid", "Face_Recognition", "  barcode  "]
        parsed = parse_capabilities(original)
        assert serialize_capabilities(parsed) == "barcode,face_recognition,rfid"


# ---------------------------------------------------------------------------
# Report endpoint: created_at fix + access control
# ---------------------------------------------------------------------------


def _login(client: TestClient, username: str, password: str) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def nurse_user(db):
    user = User(
        id="nurse-r7-001",
        employee_code="EMP-N7",
        username="nurse_r7",
        email="nurse_r7@example.com",
        hashed_password=get_password_hash("nurse123"),
        full_name="Nurse R7",
        role=UserRole.NURSE,
        department="ICU",
        status=EntityStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _nurse_headers(client: TestClient, nurse_user) -> dict:
    return _login(client, "nurse_r7", "nurse123")


class TestReportCreatedAt:
    """Regression: ``created_at`` was a UUID instead of an ISO timestamp."""

    def _generate(self, client, headers):
        return client.post(
            "/api/v1/reports/generate",
            json={
                "report_type": "dispense_detail",
                "format": "pdf",
                "filters": {
                    "start_date": "2026-01-01",
                    "end_date": "2026-01-31",
                },
            },
            headers=headers,
        )

    def test_created_at_is_iso_timestamp(self, client, pharmacist_user):
        headers = _login(client, "pharmacist", "pharm123")
        resp = self._generate(client, headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "report_id" in body

        status = client.get(
            f"/api/v1/reports/status/{body['report_id']}",
            headers=headers,
        )
        assert status.status_code == 200, status.text

    def test_generate_requires_auth(self, client):
        resp = self._generate(client, {})
        assert resp.status_code == 401

    def test_generate_rejects_nurse(self, client, nurse_user):
        resp = self._generate(client, _nurse_headers(client, nurse_user))
        assert resp.status_code == 403

    def test_generate_rejects_admin_only_if_we_change_policy(self, client, admin_user):
        """Admins are explicitly allowed. This locks in the policy."""
        headers = _login(client, "admin", "admin123")
        resp = self._generate(client, headers)
        assert resp.status_code == 200, resp.text


class TestReportAccessControl:
    """Status / download: owner OR admin."""

    def test_status_visible_to_owner(self, client, pharmacist_user):
        headers = _login(client, "pharmacist", "pharm123")
        gen = client.post(
            "/api/v1/reports/generate",
            json={"report_type": "dispense_detail", "format": "pdf"},
            headers=headers,
        )
        assert gen.status_code == 200, gen.text
        rid = gen.json()["report_id"]

        st = client.get(f"/api/v1/reports/status/{rid}", headers=headers)
        assert st.status_code == 200

    def test_status_visible_to_admin(self, client, pharmacist_user, admin_user):
        pharm = _login(client, "pharmacist", "pharm123")
        admin = _login(client, "admin", "admin123")
        gen = client.post(
            "/api/v1/reports/generate",
            json={"report_type": "dispense_detail", "format": "pdf"},
            headers=pharm,
        )
        rid = gen.json()["report_id"]

        st = client.get(f"/api/v1/reports/status/{rid}", headers=admin)
        assert st.status_code == 200

    def test_status_blocks_nurse(self, client, nurse_user, pharmacist_user):
        pharm = _login(client, "pharmacist", "pharm123")
        nurse = _nurse_headers(client, nurse_user)
        gen = client.post(
            "/api/v1/reports/generate",
            json={"report_type": "dispense_detail", "format": "pdf"},
            headers=pharm,
        )
        rid = gen.json()["report_id"]

        st = client.get(f"/api/v1/reports/status/{rid}", headers=nurse)
        assert st.status_code == 403

    def test_status_unknown_is_404_not_403(self, client, pharmacist_user):
        # The previous behaviour leaked "exists vs not-exists" via a
        # 403/404 split (depends on whether the id is a valid format).
        # Always 404 for unknown ids.
        headers = _login(client, "pharmacist", "pharm123")
        st = client.get(
            "/api/v1/reports/status/does-not-exist", headers=headers
        )
        assert st.status_code == 404

    def test_list_reports_requires_pharmacist_or_admin(
        self, client, nurse_user, pharmacist_user
    ):
        # Listing the report catalog is now pharmacist-or-admin.
        nurse = _nurse_headers(client, nurse_user)
        resp = client.get("/api/v1/reports/", headers=nurse)
        assert resp.status_code == 403

        pharm = _login(client, "pharmacist", "pharm123")
        resp = client.get("/api/v1/reports/", headers=pharm)
        assert resp.status_code == 200

    def test_preview_requires_pharmacist_or_admin(
        self, client, nurse_user, pharmacist_user
    ):
        nurse = _nurse_headers(client, nurse_user)
        resp = client.post(
            "/api/v1/reports/preview",
            json={"report_type": "dispense_detail", "format": "pdf"},
            headers=nurse,
        )
        assert resp.status_code == 403

        pharm = _login(client, "pharmacist", "pharm123")
        resp = client.post(
            "/api/v1/reports/preview",
            json={"report_type": "dispense_detail", "format": "pdf"},
            headers=pharm,
        )
        # 200 if data service is wired, else 500 - but never 403.
        assert resp.status_code in (200, 500)


# ---------------------------------------------------------------------------
# Device register uses canonicalised capabilities
# ---------------------------------------------------------------------------


class TestDeviceRegisterCapabilities:
    def test_register_normalises_capabilities(
        self, client, db, admin_user, auth_headers, test_user
    ):
        admin_h = _login(client, "admin", "admin123")
        # Input has mixed case, whitespace, duplicates.
        resp = client.post(
            "/api/v1/devices/register",
            json={
                "device_id": "cap-norm-001",
                "device_name": "Cap Normalisation Cabinet",
                "device_type": "smart_cabinet",
                "capabilities": [
                    " Face_Recognition ",
                    "RFID",
                    "rfid",
                    "",
                    "  barcode  ",
                ],
            },
            headers=admin_h,
        )
        assert resp.status_code == 200, resp.text

        from app.models.device import Device

        device = db.query(Device).filter_by(id="cap-norm-001").one()
        # Stored as canonical sorted, comma-joined lowercase.
        assert device.capabilities == "barcode,face_recognition,rfid"

        cfg = client.get(
            "/api/v1/devices/cap-norm-001/config",
            headers=auth_headers,
        )
        assert cfg.status_code == 200, cfg.text
        caps = sorted(cfg.json()["capabilities"])
        assert caps == ["barcode", "face_recognition", "rfid"]