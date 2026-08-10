"""Cross-module integration tests.

Combines :class:`src.hal.degraded_mode.DegradedModeController` with
:class:`src.domain.clinical_workflows.ClinicalWorkflowClient` to verify that:

- Emergency override is *attempted* even in CRITICAL mode (the workflow
  client never silently no-ops; the backend decides whether to accept it).
- The shelf-life of the cabinet doesn't block shift-handover initiation in
  any mode — handover is a controlled-substance workflow requirement.
- Operational mode telemetry is reflected by the edge backend's degraded
  telemetry payload, allowing the backend to correlate cabinet status
  with clinical-workflow events.
"""

from __future__ import annotations

import httpx
import pytest

from src.domain.clinical_workflows import (
    ClinicalWorkflowClient,
    EmergencyOverrideResult,
    HandoverInitiationResult,
)
from src.hal.degraded_mode import (
    ComponentCategory,
    ComponentHealth,
    ComponentHealthStatus,
    DegradedModeController,
    OPERATION,
    OperationalMode,
)


# ── Stubs ────────────────────────────────────────────────────────────────


class StubAuth:
    def __init__(self, token: str = "test-token") -> None:
        self._token = token

    def __call__(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}


class FakeAsyncClient:
    """Minimal httpx.AsyncClient stand-in for clinical-workflow client tests."""

    def __init__(self, response: httpx.Response) -> None:
        self._response = response
        self.calls: list[tuple[str, str, dict, dict[str, str]]] = []

    async def post(self, path: str, *, json: dict, headers: dict[str, str]) -> httpx.Response:
        self.calls.append((path, "POST", json, headers))
        return self._response


def make_response(status: int, payload: dict) -> httpx.Response:
    request = httpx.Request("POST", "http://test/x")
    return httpx.Response(status, json=payload, request=request)


# ── Fixtures ─────────────────────────────────────────────────────────────


@pytest.fixture
def degraded() -> DegradedModeController:
    return DegradedModeController()


@pytest.fixture
def auth() -> StubAuth:
    return StubAuth()


# ── Degraded mode × clinical workflow integration ────────────────────────


class TestEmergencyOverrideUnderDegradedMode:
    """The clinical client must be invokable in any mode; the backend has the
    final say on whether to accept an emergency override."""

    @pytest.mark.asyncio
    async def test_emergency_override_attempted_in_critical_mode(
        self, degraded: DegradedModeController, auth: StubAuth
    ):
        # Force cabinet into CRITICAL
        degraded.mark_component_offline("door_lock")
        assert degraded.mode == OperationalMode.CRITICAL

        payload = {
            "event_id": "OVR-1",
            "authorizer": "PharmD Alice",
            "override_reason": "Door lock failure",
            "requires_review": True,
            "message": "Recorded.",
        }
        response = make_response(200, payload)
        fake = FakeAsyncClient(response)

        wf = ClinicalWorkflowClient(fake, "cab-1", auth)  # type: ignore[arg-type]
        result = await wf.record_emergency_override(
            quantity=1,
            override_reason="Door lock failure",
            override_authorizer_id="u-pharm",
        )

        # The override was *attempted* — the backend accepted it.
        assert isinstance(result, EmergencyOverrideResult)
        assert result.event_id == "OVR-1"
        assert fake.calls[0][0] == "/api/v1/dual-auth/emergency-override"

    @pytest.mark.asyncio
    async def test_emergency_override_attempted_in_normal_mode(
        self, degraded: DegradedModeController, auth: StubAuth
    ):
        assert degraded.mode == OperationalMode.NORMAL

        payload = {
            "event_id": "OVR-2",
            "authorizer": "PharmD Bob",
            "override_reason": "Test",
            "requires_review": True,
            "message": "Recorded.",
        }
        response = make_response(200, payload)
        fake = FakeAsyncClient(response)

        wf = ClinicalWorkflowClient(fake, "cab-1", auth)  # type: ignore[arg-type]
        result = await wf.record_emergency_override(
            quantity=1,
            override_reason="Test",
            override_authorizer_id="u-pharm",
        )

        # Normal mode: the backend would normally 409 here, but at the client
        # boundary the request is still constructed and sent.
        assert isinstance(result, EmergencyOverrideResult)

    @pytest.mark.asyncio
    async def test_emergency_override_returns_none_when_backend_offline(
        self, degraded: DegradedModeController, auth: StubAuth
    ):
        # Network failure: client should return None, not raise.
        async def boom(*args, **kwargs):
            raise httpx.ConnectError("kaboom")

        # Replace post with a coroutine that raises
        class FailingClient:
            def __init__(self):
                self.calls = []

            async def post(self, path, *, json, headers):
                self.calls.append((path, "POST", json, headers))
                raise httpx.ConnectError("kaboom")

        wf = ClinicalWorkflowClient(FailingClient(), "cab-1", auth)  # type: ignore[arg-type]
        result = await wf.record_emergency_override(
            quantity=1,
            override_reason="Door failure",
            override_authorizer_id="u-pharm",
        )
        assert result is None


class TestHandoverAcrossModes:
    """Shift handover must be attemptable in every mode (the door stays
    locked, but the workflow is independent of mode)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "mode_setup",
        [
            ("normal", None),
            ("degraded", "temperature_sensor"),
            ("critical", "door_lock"),
        ],
    )
    async def test_handover_attempted_in_all_modes(
        self, degraded: DegradedModeController, auth: StubAuth, mode_setup
    ):
        label, failed_component = mode_setup
        if failed_component:
            degraded.mark_component_offline(failed_component)

        payload = {
            "id": "ho-1",
            "session_id": "DA-1",
            "outgoing_user_id": "u-out",
            "incoming_user_id": "u-in",
            "status": "pending",
        }
        response = make_response(201, payload)
        fake = FakeAsyncClient(response)

        wf = ClinicalWorkflowClient(fake, "cab-1", auth)  # type: ignore[arg-type]
        result = await wf.initiate_shift_handover("u-out", "u-in")

        assert isinstance(result, HandoverInitiationResult)
        assert result.handover_id == "ho-1"
        assert fake.calls[0][0] == "/api/v1/dual-auth/handover"


class TestDegradedTelemetryInformsClinicalOps:
    """The degraded-mode telemetry payload reflects the same state the
    clinical-workflow client must navigate."""

    def test_critical_mode_payload_signals_blocked_operations(
        self, degraded: DegradedModeController
    ):
        degraded.mark_component_offline("door_lock")
        assert degraded.mode == OperationalMode.CRITICAL

        payload = degraded.get_telemetry_payload()
        assert payload["operational_mode"] == "critical"
        assert payload["critical_failed"] is True

        # In CRITICAL mode, STANDARD_DISPENSE should be blocked — meaning a
        # clinical workflow that *requires* standard dispense (e.g., a
        # normal dispense) cannot proceed. Emergency is still permitted.
        allowed, _ = degraded.is_operation_allowed(OPERATION.STANDARD_DISPENSE)
        assert allowed is False
        allowed, _ = degraded.is_operation_allowed(OPERATION.EMERGENCY_DISPENSE)
        assert allowed is True

    def test_degraded_mode_blocks_visual_verification_only(
        self, degraded: DegradedModeController
    ):
        degraded.mark_component_offline("biometric_camera")
        assert degraded.mode == OperationalMode.DEGRADED

        # Visual verification blocked, but standard dispense still allowed.
        allowed, reason = degraded.is_operation_allowed(OPERATION.VISUAL_DRUG_VERIFICATION)
        assert allowed is False
        assert "manual verification" in reason

        allowed, _ = degraded.is_operation_allowed(OPERATION.STANDARD_DISPENSE)
        assert allowed is True


class TestOperationRecoveryRestoresGating:
    """When a critical component recovers, gating should relax."""

    def test_recovery_from_critical_restores_normal_gating(
        self, degraded: DegradedModeController
    ):
        degraded.mark_component_offline("door_lock")
        assert degraded.mode == OperationalMode.CRITICAL

        # Simulate successful door-lock reads
        for _ in range(3):
            degraded.record_success("door_lock")

        assert degraded.mode == OperationalMode.NORMAL
        allowed, _ = degraded.is_operation_allowed(OPERATION.STANDARD_DISPENSE)
        assert allowed is True

    def test_partial_recovery_keeps_critical_gating(
        self, degraded: DegradedModeController
    ):
        # Two critical components offline
        degraded.mark_component_offline("door_lock")
        degraded.mark_component_offline("rfid_reader")
        assert degraded.mode == OperationalMode.CRITICAL

        # Only one recovers
        for _ in range(3):
            degraded.record_success("door_lock")

        # Still CRITICAL because rfid_reader is failed
        assert degraded.mode == OperationalMode.CRITICAL
        allowed, _ = degraded.is_operation_allowed(OPERATION.STANDARD_DISPENSE)
        assert allowed is False


class TestModeChangeCallbackIntegration:
    """Verify callbacks fire and the workflow layer can subscribe."""

    def test_workflow_can_subscribe_to_mode_changes(
        self, degraded: DegradedModeController
    ):
        observed_modes: list[OperationalMode] = []

        def on_change(old: OperationalMode, new: OperationalMode) -> None:
            observed_modes.append(new)

        degraded.register_mode_change_callback(on_change)

        # Trigger transitions
        degraded.mark_component_offline("temperature_sensor")
        degraded.mark_component_offline("door_lock")

        assert OperationalMode.DEGRADED in observed_modes
        assert OperationalMode.CRITICAL in observed_modes

    def test_callback_exception_does_not_break_other_callbacks(
        self, degraded: DegradedModeController
    ):
        observed: list[OperationalMode] = []

        def bad_callback(old: OperationalMode, new: OperationalMode) -> None:
            raise RuntimeError("nope")

        def good_callback(old: OperationalMode, new: OperationalMode) -> None:
            observed.append(new)

        degraded.register_mode_change_callback(bad_callback)
        degraded.register_mode_change_callback(good_callback)

        degraded.mark_component_offline("door_lock")
        assert OperationalMode.CRITICAL in observed


# Silence unused-import warnings for items imported only for typing.
_ = (ComponentCategory, ComponentHealth, ComponentHealthStatus)