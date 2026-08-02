"""
Mock Emergency Handler

Mock emergency handler for testing.
"""

import time
import logging
from typing import Optional

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)


class MockEmergencyHandler:
    """
    Mock emergency handler for testing.
    """
    
    def __init__(self):
        """Initialize mock emergency handler."""
        self._emergency_active = False
        self._emergency_start_time: Optional[float] = None
        self._triggered_by: Optional[str] = None
        self._cleared_by: Optional[str] = None
        self._enabled = True
        self._initialized = False
    
    def initialize(self) -> bool:
        """Initialize the mock emergency handler."""
        self._initialized = True
        logger.info("Mock emergency handler initialized")
        return True
    
    def is_emergency_pressed(self) -> bool:
        """Check if emergency button is pressed (simulated)."""
        return False
    
    def trigger_emergency(self, operator_id: Optional[str] = None) -> bool:
        """Trigger emergency mode (simulated)."""
        self._emergency_active = True
        self._emergency_start_time = time.time()
        self._triggered_by = operator_id or "MOCK"
        logger.warning(f"Mock emergency triggered by {self._triggered_by}")
        return True
    
    def clear_emergency(self, authorized_by: str) -> bool:
        """Clear emergency mode (simulated)."""
        self._emergency_active = False
        self._cleared_by = authorized_by
        if self._emergency_start_time:
            duration = time.time() - self._emergency_start_time
            logger.info(f"Mock emergency cleared. Duration: {duration:.1f}s")
        return True
    
    def is_emergency_active(self) -> bool:
        """Check if emergency mode is active."""
        return self._emergency_active
    
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        if not self._initialized:
            return DeviceStatus.INITIALIZING
        if self._emergency_active:
            return DeviceStatus.ERROR
        return DeviceStatus.OK
    
    def enable(self) -> None:
        """Enable emergency monitoring."""
        self._enabled = True
    
    def disable(self) -> None:
        """Disable emergency monitoring."""
        self._enabled = False
    
    def simulate_button_press(self) -> None:
        """Simulate emergency button press."""
        logger.info("Simulating emergency button press")
        self.trigger_emergency("MOCK_BUTTON")
