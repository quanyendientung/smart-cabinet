"""Tests for Degraded Mode Controller."""

import pytest
from src.hal.degraded_mode import (
    DegradedModeController,
    OperationalMode,
    ComponentHealthStatus,
    ComponentCategory,
    OPERATION,
)


class TestDegradedModeController:
    """Tests for DegradedModeController state machine."""

    def test_starts_in_normal_mode(self):
        """Fresh controller should start in NORMAL mode."""
        ctrl = DegradedModeController()
        assert ctrl.mode == OperationalMode.NORMAL

    def test_non_critical_failure_transitions_to_degraded(self):
        """A non-critical component marked offline should put cabinet in DEGRADED mode."""
        ctrl = DegradedModeController()
        assert ctrl.mode == OperationalMode.NORMAL

        ctrl.mark_component_offline("temperature_sensor")
        assert ctrl.mode == OperationalMode.DEGRADED

    def test_critical_failure_transitions_to_critical(self):
        """A critical component marked offline should put cabinet in CRITICAL mode."""
        ctrl = DegradedModeController()
        assert ctrl.mode == OperationalMode.NORMAL

        ctrl.mark_component_offline("door_lock")
        assert ctrl.mode == OperationalMode.CRITICAL

    def test_degraded_plus_critical_failure_transitions_to_critical(self):
        """Already degraded; then a critical fails → CRITICAL."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("temperature_sensor")
        assert ctrl.mode == OperationalMode.DEGRADED

        ctrl.mark_component_offline("door_lock")
        assert ctrl.mode == OperationalMode.CRITICAL

    def test_recovery_restores_normal(self):
        """Non-critical recovery with no other failures → NORMAL."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("temperature_sensor")
        assert ctrl.mode == OperationalMode.DEGRADED

        ctrl.record_success("temperature_sensor")
        ctrl.record_success("temperature_sensor")
        ctrl.record_success("temperature_sensor")
        assert ctrl.mode == OperationalMode.NORMAL

    def test_partial_recovery_stays_degraded(self):
        """Non-critical component marked offline should keep cabinet in DEGRADED."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("temperature_sensor")
        assert ctrl._components["temperature_sensor"].status == ComponentHealthStatus.FAILED
        assert ctrl.mode == OperationalMode.DEGRADED

    def test_mark_component_offline_immediately_fails(self):
        """mark_component_offline should transition to FAILED without counting failures."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("biometric_camera")
        assert ctrl._components["biometric_camera"].status == ComponentHealthStatus.FAILED
        assert ctrl.mode == OperationalMode.DEGRADED

    def test_known_component(self):
        """Unknown components are ignored gracefully."""
        ctrl = DegradedModeController()
        ctrl.record_success("unknown_component")
        ctrl.record_failure("unknown_component")
        assert ctrl.mode == OperationalMode.NORMAL


class TestOperationGating:
    """Tests for operation permission in each operational mode."""

    def test_standard_operations_blocked_in_critical(self):
        """Most operations should be blocked in CRITICAL mode."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("door_lock")
        assert ctrl.mode == OperationalMode.CRITICAL

        allowed, reason = ctrl.is_operation_allowed(OPERATION.STANDARD_DISPENSE)
        assert allowed is False
        assert "CRITICAL mode" in reason

    def test_emergency_dispense_allowed_in_critical(self):
        """Emergency dispense must remain allowed in CRITICAL mode."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("door_lock")
        assert ctrl.mode == OperationalMode.CRITICAL

        allowed, reason = ctrl.is_operation_allowed(OPERATION.EMERGENCY_DISPENSE)
        assert allowed is True
        assert reason == ""

    def test_lock_allowed_in_critical(self):
        """Lock operation must always be available."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("door_lock")
        assert ctrl.mode == OperationalMode.CRITICAL

        allowed, reason = ctrl.is_operation_allowed(OPERATION.LOCK)
        assert allowed is True

    def test_visual_verification_blocked_in_degraded(self):
        """Visual drug verification should be blocked in DEGRADED mode."""
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("biometric_camera")
        assert ctrl.mode == OperationalMode.DEGRADED

        allowed, reason = ctrl.is_operation_allowed(OPERATION.VISUAL_DRUG_VERIFICATION)
        assert allowed is False
        assert "manual verification" in reason

    def test_all_operations_allowed_in_normal(self):
        """All operations should be allowed in NORMAL mode."""
        ctrl = DegradedModeController()
        assert ctrl.mode == OperationalMode.NORMAL

        for op in OPERATION:
            allowed, reason = ctrl.is_operation_allowed(op)
            assert allowed is True, f"{op.value} should be allowed in NORMAL mode"


class TestComponentHealth:
    """Tests for individual component health tracking."""

    def test_component_starts_healthy(self):
        ctrl = DegradedModeController()
        comp = ctrl.get_component_health("door_lock")
        assert comp.status == ComponentHealthStatus.HEALTHY

    def test_failure_transitions_through_degraded_to_failed(self):
        """Component should go FAILED after 3 consecutive failures."""
        ctrl = DegradedModeController()
        comp = ctrl.get_component_health("door_lock")

        ctrl.record_failure("door_lock")
        assert comp.status == ComponentHealthStatus.HEALTHY  # not yet failed

        ctrl.record_failure("door_lock")
        assert comp.status == ComponentHealthStatus.HEALTHY

        ctrl.record_failure("door_lock")
        assert comp.status == ComponentHealthStatus.FAILED

    def test_consecutive_successes_recover_component(self):
        """After 3 successes, component recovers from DEGRADED."""
        ctrl = DegradedModeController()
        comp = ctrl.get_component_health("temperature_sensor")

        # Put in degraded state
        for _ in range(5):
            ctrl.record_failure("temperature_sensor")

        assert comp.status == ComponentHealthStatus.FAILED

        # Recovery
        ctrl.record_success("temperature_sensor")
        ctrl.record_success("temperature_sensor")
        ctrl.record_success("temperature_sensor")

        assert comp.status == ComponentHealthStatus.HEALTHY


class TestTelemetryPayload:
    """Tests for telemetry payload generation."""

    def test_payload_contains_mode_info(self):
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("temperature_sensor")
        payload = ctrl.get_telemetry_payload()

        assert payload["operational_mode"] == "degraded"
        assert "component_health" in payload
        assert payload["component_health"]["temperature_sensor"]["is_failed"] is True
        assert payload["critical_failed"] is False
        assert payload["non_critical_failed"] is True

    def test_payload_critical_mode(self):
        ctrl = DegradedModeController()
        ctrl.mark_component_offline("door_lock")
        payload = ctrl.get_telemetry_payload()

        assert payload["operational_mode"] == "critical"
        assert payload["critical_failed"] is True


class TestModeChangeCallback:
    """Tests for mode-change callbacks."""

    def test_callback_called_on_transition(self):
        ctrl = DegradedModeController()
        transitions = []

        def on_change(old, new):
            transitions.append((old, new))

        ctrl.register_mode_change_callback(on_change)
        ctrl.mark_component_offline("temperature_sensor")

        assert len(transitions) == 1
        assert transitions[0] == (OperationalMode.NORMAL, OperationalMode.DEGRADED)

    def test_callback_called_multiple_times(self):
        ctrl = DegradedModeController()
        transitions = []

        def on_change(old, new):
            transitions.append((old.value, new.value))

        ctrl.register_mode_change_callback(on_change)
        ctrl.mark_component_offline("temperature_sensor")
        ctrl.mark_component_offline("door_lock")

        assert len(transitions) == 2
        assert transitions[0] == ("normal", "degraded")
        assert transitions[1] == ("degraded", "critical")

    def test_callback_error_does_not_crash(self):
        ctrl = DegradedModeController()

        def bad_callback(old, new):
            raise RuntimeError("callback error")

        ctrl.register_mode_change_callback(bad_callback)
        ctrl.mark_component_offline("temperature_sensor")  # should not raise
        assert ctrl.mode == OperationalMode.DEGRADED
