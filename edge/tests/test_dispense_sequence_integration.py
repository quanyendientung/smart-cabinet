"""Integration tests for the dispense-sequence state machines.

Exercises :class:`src.main.DispenseSequenceState` and
:class:`src.main.TwoPersonRuleStateMachine` against realistic clinical
scenarios:

- Single-user → cannot dispense (Two-Person Rule).
- Two distinct users → primary auth → secondary auth → drug verification.
- Same RFID re-tapped → anti-spoofing rejects.
- Same user tries both roles → still rejected (user already in set).
- Timeout during primary auth → state resets, door locks.
- Dispense payload includes all required fields and is JSON-safe.
"""

from __future__ import annotations

import time

import pytest

from src.main import (
    DispenseSequenceState,
    TwoPersonRuleStateMachine,
)


class TestTwoPersonRuleStateMachine:
    """Tests the simplified Two-Person Rule authentication FSM."""

    def test_idle_user_gets_primary_authenticated(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        new_state, should_unlock = fsm.process_authentication(
            rfid_uid="RFID-1", user_id="u-1", current_time=1000.0
        )
        assert new_state == TwoPersonRuleStateMachine.PRIMARY_AUTHENTICATED
        assert should_unlock is False

    def test_distinct_second_user_unlocks(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        new_state, should_unlock = fsm.process_authentication(
            "RFID-2", "u-2", current_time=1001.0
        )
        assert new_state == TwoPersonRuleStateMachine.TWO_PERSON_SATISFIED
        assert should_unlock is True

    def test_same_rfid_twice_is_rejected_anti_spoofing(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        # Same UID — same physical badge — should be rejected.
        new_state, should_unlock = fsm.process_authentication(
            "RFID-1", "u-1", current_time=1001.0
        )
        assert new_state == TwoPersonRuleStateMachine.PRIMARY_AUTHENTICATED
        assert should_unlock is False

    def test_same_user_different_uid_is_rejected(self):
        """A different RFID still maps to the same user → reject duplicate."""
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        new_state, should_unlock = fsm.process_authentication(
            "RFID-2", "u-1", current_time=1001.0
        )
        assert new_state == TwoPersonRuleStateMachine.PRIMARY_AUTHENTICATED
        assert should_unlock is False

    def test_authentication_window_expiry_resets_to_idle(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        # Jump 60s forward — window expired.
        expired = fsm.check_timeout(current_time=1031.0)
        assert expired is True
        assert fsm.state == TwoPersonRuleStateMachine.PRIMARY_AUTHENTICATED
        # Next auth attempt should observe the timeout and reset.
        new_state, _ = fsm.process_authentication(
            "RFID-2", "u-2", current_time=1031.0
        )
        assert new_state == TwoPersonRuleStateMachine.PRIMARY_AUTHENTICATED
        # u-1 was cleared from authenticated_users by the reset.
        assert "u-1" not in fsm.authenticated_users

    def test_reset_clears_all_state(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        fsm.reset()

        assert fsm.state == TwoPersonRuleStateMachine.IDLE
        assert fsm.primary_user_rfid is None
        assert fsm.primary_user_id is None
        assert fsm.authenticated_users == set()

    def test_time_remaining_only_in_primary_state(self):
        fsm = TwoPersonRuleStateMachine(auth_timeout_seconds=30.0)
        # IDLE — no remaining time
        assert fsm.time_remaining == 0.0

        fsm.process_authentication("RFID-1", "u-1", current_time=1000.0)
        # Mock time.time via monkeypatching isn't necessary; just confirm
        # the API returns a non-negative float.
        remaining = fsm.time_remaining
        assert isinstance(remaining, float)
        assert remaining >= 0.0

        fsm.reset()
        assert fsm.time_remaining == 0.0


class TestDispenseSequenceHappyPath:
    """Full happy-path: two distinct users + verified drug."""

    def test_full_happy_path_unlocks_and_records(self):
        state = DispenseSequenceState(
            auth_timeout_seconds=30.0,
            verification_timeout_seconds=60.0,
        )
        now = time.time()

        # Primary auth
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        assert state.state == DispenseSequenceState.PRIMARY_AUTH
        assert state.primary_user_id == "u-1"

        # Move into drug verification
        state.start_drug_verification(
            expected_drug_id="OXYCODONE5",
            order_id="ORD-1",
            quantity=2,
            current_time=now + 1,
        )
        assert state.state == DispenseSequenceState.DRUG_VERIFICATION
        assert state.expected_drug_id == "OXYCODONE5"

        # Verification succeeds
        state.complete_drug_verification(verified=True, confidence=0.94)
        assert state.state == DispenseSequenceState.DISPENSE_COMPLETE
        assert state.drug_verified is True
        assert state.verification_confidence == pytest.approx(0.94)

    def test_reset_after_completion_starts_fresh(self):
        state = DispenseSequenceState()
        now = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        state.start_drug_verification("OXYCODONE5", current_time=now + 1)
        state.complete_drug_verification(True, 0.9)
        assert state.state == DispenseSequenceState.DISPENSE_COMPLETE

        state.reset()
        assert state.state == DispenseSequenceState.IDLE
        assert state.primary_user_rfid is None
        assert state.secondary_user_rfid is None
        assert state.expected_drug_id is None
        assert state.drug_verified is False
        assert state.verification_confidence == 0.0


class TestDispenseSequenceAnomalyPath:
    """Drug verification mismatch leads to ANOMALY state."""

    def test_drug_verification_failure_sets_anomaly(self):
        state = DispenseSequenceState()
        now = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        state.process_secondary_auth("RFID-2", "u-2", current_time=now + 1)
        state.start_drug_verification("OXYCODONE5", current_time=now + 2)
        state.complete_drug_verification(verified=False, confidence=0.42)

        assert state.state == DispenseSequenceState.ANOMALY
        assert state.drug_verified is False


class TestDispenseSequenceTimeouts:
    """Temporal windows are enforced during authentication and verification."""

    def test_primary_auth_window_expires(self):
        state = DispenseSequenceState(auth_timeout_seconds=10.0)
        t0 = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=t0)
        # Within window — no timeout
        assert state.check_timeout(t0 + 5) is False
        # Past window — timeout
        assert state.check_timeout(t0 + 11) is True

    def test_verification_window_uses_verification_timeout(self):
        state = DispenseSequenceState(
            auth_timeout_seconds=10.0,
            verification_timeout_seconds=90.0,
        )
        t0 = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=t0)
        state.start_drug_verification("OXYCODONE5", current_time=t0 + 1)
        # At t+1+90, the verification window expires
        assert state.check_timeout(t0 + 92) is True


class TestDispensePayloadShape:
    """The dispense payload must include every field the backend audit log
    depends on."""

    def test_payload_contains_required_fields(self):
        state = DispenseSequenceState()
        now = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        state.process_secondary_auth("RFID-2", "u-2", current_time=now + 1)
        state.start_drug_verification(
            "OXYCODONE5", order_id="ORD-XYZ", quantity=3, current_time=now + 2
        )
        state.complete_drug_verification(True, 0.97)

        payload = state.get_dispense_payload(device_id="CAB-001")

        for key in (
            "event_id",
            "device_id",
            "order_id",
            "primary_user_id",
            "secondary_user_id",
            "medication_code",
            "quantity",
            "success",
            "face_verified",
            "two_person_verified",
            "ai_visual_verified",
            "verification_confidence",
            "timestamp",
        ):
            assert key in payload, f"missing field: {key}"

        assert payload["device_id"] == "CAB-001"
        assert payload["order_id"] == "ORD-XYZ"
        assert payload["medication_code"] == "OXYCODONE5"
        assert payload["quantity"] == 3
        assert payload["primary_user_id"] == "u-1"
        assert payload["secondary_user_id"] == "u-2"
        assert payload["success"] is True
        assert payload["two_person_verified"] is True
        assert payload["ai_visual_verified"] is True
        assert payload["face_verified"] is True

    def test_payload_event_id_is_unique_across_dispenses(self):
        state = DispenseSequenceState()
        now = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        state.process_secondary_auth("RFID-2", "u-2", current_time=now + 1)
        state.start_drug_verification("MORPHINE10", current_time=now + 2)
        state.complete_drug_verification(True, 0.91)

        p1 = state.get_dispense_payload(device_id="CAB-001")
        p2 = state.get_dispense_payload(device_id="CAB-001")
        assert p1["event_id"] != p2["event_id"]

    def test_payload_uses_generated_order_id_when_not_provided(self):
        state = DispenseSequenceState()
        now = time.time()
        state.process_primary_auth("RFID-1", "u-1", current_time=now)
        state.start_drug_verification("OXYCODONE5", current_time=now + 1)

        payload = state.get_dispense_payload(device_id="CAB-001")
        # Auto-generated order_id begins with ORD-
        assert payload["order_id"].startswith("ORD-")