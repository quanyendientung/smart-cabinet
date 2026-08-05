"""Tests for the edge clinical-workflow orchestrator.

These tests use a stub ``httpx.AsyncClient`` (no real network calls) and
verify the orchestrator shapes requests correctly and maps responses into
the dataclasses the rest of the edge runtime consumes.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from src.domain.clinical_workflows import (
    ClinicalWorkflowClient,
    EmergencyOverrideResult,
    HandoverInitiationResult,
)


class StubAuth:
    """Auth header provider — returns a fixed bearer token."""

    def __init__(self, token: str = "test-token") -> None:
        self._token = token

    def __call__(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}


class FakeAsyncClient:
    """Records calls and returns canned responses."""

    def __init__(self, response: httpx.Response) -> None:
        self._response = response
        self.calls: list[tuple[str, str, dict[str, Any], dict[str, str]]] = []

    async def post(
        self,
        path: str,
        *,
        json: dict[str, Any],
        headers: dict[str, str],
    ) -> httpx.Response:
        self.calls.append((path, "POST", json, headers))
        return self._response


@pytest.mark.asyncio
async def test_initiate_shift_handover_returns_typed_result() -> None:
    payload = {
        "id": "ho-1",
        "session_id": "DA-ABC123",
        "outgoing_user_id": "u-out",
        "incoming_user_id": "u-in",
        "status": "pending",
    }
    request = httpx.Request("POST", "http://test/api/v1/dual-auth/handover")
    response = httpx.Response(201, json=payload, request=request)
    client = FakeAsyncClient(response)

    wf = ClinicalWorkflowClient(client, "cab-7", StubAuth())  # type: ignore[arg-type]
    result = await wf.initiate_shift_handover("u-out", "u-in")

    assert isinstance(result, HandoverInitiationResult)
    assert result.handover_id == "ho-1"
    assert result.session_id == "DA-ABC123"
    assert result.status == "pending"
    assert client.calls[0][0] == "/api/v1/dual-auth/handover"
    assert client.calls[0][2]["device_id"] == "cab-7"
    assert client.calls[0][3]["Authorization"] == "Bearer test-token"


@pytest.mark.asyncio
async def test_sign_shift_handover_invalid_role_raises() -> None:
    request = httpx.Request("POST", "http://test/x")
    response = httpx.Response(200, json={}, request=request)
    client = FakeAsyncClient(response)
    wf = ClinicalWorkflowClient(client, "cab-7", StubAuth())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Invalid role"):
        await wf.sign_shift_handover("ho-1", "manager")


@pytest.mark.asyncio
async def test_record_emergency_override_returns_result() -> None:
    payload = {
        "status": "ok",
        "event_id": "OVR-XYZ",
        "override_used": True,
        "override_reason": "Door lock failure",
        "authorizer": "PharmD Alice",
        "requires_review": True,
        "message": "Emergency override recorded.",
    }
    request = httpx.Request("POST", "http://test/api/v1/dual-auth/emergency-override")
    response = httpx.Response(200, json=payload, request=request)
    client = FakeAsyncClient(response)

    wf = ClinicalWorkflowClient(client, "cab-7", StubAuth())  # type: ignore[arg-type]
    result = await wf.record_emergency_override(
        quantity=2,
        override_reason="Door lock failure",
        override_authorizer_id="u-pharm",
        order_id="o-1",
        medication_id="m-1",
    )

    assert isinstance(result, EmergencyOverrideResult)
    assert result.event_id == "OVR-XYZ"
    assert result.authorizer == "PharmD Alice"
    assert result.requires_review is True
    sent = client.calls[0][2]
    assert sent["device_id"] == "cab-7"
    assert sent["quantity"] == 2
    assert sent["order_id"] == "o-1"


@pytest.mark.asyncio
async def test_emergency_override_quantity_must_be_positive() -> None:
    request = httpx.Request("POST", "http://test/x")
    response = httpx.Response(200, json={}, request=request)
    client = FakeAsyncClient(response)
    wf = ClinicalWorkflowClient(client, "cab-7", StubAuth())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="positive"):
        await wf.record_emergency_override(
            quantity=0,
            override_reason="x",
            override_authorizer_id="u",
        )