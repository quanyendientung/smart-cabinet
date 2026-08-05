"""Integration tests for the unified HardwareController.

These tests exercise the real ``HardwareController`` orchestration against the
mock hardware implementations in :mod:`src.hal` to verify that:

- Door, temperature, and RFID components can be brought up together.
- ``get_hardware_status()`` reflects the actual instantiated implementation
  (mock vs. real hardware).
- A full ``__enter__`` / ``__exit__`` lifecycle works without leaking resources.
"""

from __future__ import annotations

import pytest

from src.hal import (
    HardwareController,
    MockRfidReader,
)


class TestHardwareControllerBringup:
    """Verify the unified controller brings up all mock components."""

    def test_use_real_hardware_false_initializes_mocks(self):
        """With use_real_hardware=False, every component should be a mock impl."""
        with HardwareController(use_real_hardware=False) as hw:
            status = hw.get_hardware_status()

            assert status["door"]["initialized"] is True
            assert status["door"]["real_hardware"] is False
            assert status["temperature"]["initialized"] is True
            assert status["temperature"]["real_hardware"] is False
            assert status["rfid"]["initialized"] is True
            assert status["rfid"]["real_hardware"] is False

    def test_door_default_state_is_locked_and_closed(self):
        """Mock door starts locked and closed; nothing has been opened."""
        with HardwareController(use_real_hardware=False) as hw:
            assert hw.is_door_locked() is True
            assert hw.is_door_closed() is True

    def test_unlock_then_lock_cycles_door_state(self):
        """Unlocking and locking the door should toggle state correctly."""
        with HardwareController(use_real_hardware=False) as hw:
            hw.unlock_door()
            assert hw.is_door_locked() is False

            hw.lock_door()
            assert hw.is_door_locked() is True

    def test_temperature_reading_returns_float(self):
        """A temperature read should return a float in a sensible range."""
        with HardwareController(use_real_hardware=False) as hw:
            temp = hw.read_temperature()
            assert isinstance(temp, float)
            # Mock base is 4.0C +/- 0.5; cabinet always sits cold
            assert -5.0 <= temp <= 20.0

    def test_rfid_scan_with_no_badge_returns_none(self):
        """Without a queued UID, RFID scan returns None (timeout)."""
        with HardwareController(use_real_hardware=False) as hw:
            assert hw.scan_rfid(timeout=1) is None

    def test_rfid_scan_returns_queued_uid(self):
        """A queued UID should be returned by the next scan."""
        with HardwareController(use_real_hardware=False) as hw:
            assert isinstance(hw._rfid_reader, MockRfidReader)
            hw._rfid_reader.queue_uid("BADGE-1234")

            assert hw.scan_rfid(timeout=1) == "BADGE-1234"

    def test_cancel_rfid_scan_does_not_raise(self):
        """cancel_rfid_scan is a no-op on the mock but should be safe to call."""
        with HardwareController(use_real_hardware=False) as hw:
            hw.cancel_rfid_scan()  # no exception


class TestHardwareStatusReflection:
    """Status reporting reflects the *real* instantiated implementations."""

    def test_status_after_unlock_reports_unlocked(self):
        with HardwareController(use_real_hardware=False) as hw:
            hw.unlock_door()
            status = hw.get_hardware_status()
            assert status["door"]["locked"] is False
            assert status["door"]["closed"] is True

    def test_status_includes_last_temperature_reading(self):
        with HardwareController(use_real_hardware=False) as hw:
            hw.read_temperature()
            status = hw.get_hardware_status()
            assert status["temperature"]["value"] is not None
            assert isinstance(status["temperature"]["value"], float)
            assert status["temperature"]["operational"] is True


class TestContextManager:
    """``with`` semantics release resources and idempotently close."""

    def test_context_manager_releases_resources(self):
        with HardwareController(use_real_hardware=False) as hw:
            door = hw._door
            assert door is not None

        # After exit, internal refs are cleared
        assert hw._door is None
        assert hw._initialized is False

    def test_double_close_is_idempotent(self):
        hw = HardwareController(use_real_hardware=False)
        hw.initialize()
        hw.close()
        hw.close()  # Should not raise


class TestHardwareStatusGating:
    """Door state gates downstream operations."""

    def test_unlock_then_close_door_sensor_reflects_state(self):
        """After unlocking, is_door_locked() reflects the unlocked state but
        the door remains closed unless explicitly opened."""
        with HardwareController(use_real_hardware=False) as hw:
            assert hw.is_door_locked() is True
            assert hw.is_door_closed() is True

            hw.unlock_door()
            assert hw.is_door_locked() is False
            # Door is still considered closed until somebody opens it
            assert hw.is_door_closed() is True

            hw.lock_door()
            assert hw.is_door_locked() is True


@pytest.fixture(autouse=True)
def _silence_logging(caplog):
    """Suppress noisy info-level logs from HAL during tests."""
    import logging

    caplog.set_level(logging.CRITICAL, logger="src.hal")