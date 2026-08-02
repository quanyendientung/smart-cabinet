"""
Emergency Handler

Emergency override handling with hardware integration.
"""

import time
import logging
from typing import Optional, TYPE_CHECKING

from hardware.interfaces import DeviceStatus

if TYPE_CHECKING:
    from hardware.interfaces import IRelayController


logger = logging.getLogger(__name__)


class EmergencyHandler:
    """
    Emergency override handler.
    
    Handles emergency button input and software emergency triggers.
    Ensures cabinet can be opened during emergencies while maintaining
    audit trail and accountability.
    """
    
    def __init__(self, relay: Optional["IRelayController"] = None):
        """
        Initialize emergency handler.
        
        Args:
            relay: Relay controller for cabinet unlock
        """
        self._relay = relay
        self._emergency_active = False
        self._emergency_start_time: Optional[float] = None
        self._emergency_triggered_by: Optional[str] = None
        self._emergency_cleared_by: Optional[str] = None
        self._enabled = True
        self._initialized = False
    
    def initialize(self) -> bool:
        """Initialize the emergency handler."""
        self._initialized = True
        self._emergency_active = False
        logger.info("Emergency handler initialized")
        return True
    
    def is_emergency_pressed(self) -> bool:
        """Check if emergency button is pressed."""
        # In real implementation, this would read from GPIO
        # For now, always return False
        return False
    
    def trigger_emergency(self, operator_id: Optional[str] = None) -> bool:
        """
        Trigger emergency mode.
        
        Args:
            operator_id: ID of operator triggering emergency
            
        Returns:
            True if emergency was triggered
        """
        if not self._enabled:
            logger.warning("Emergency handler is disabled")
            return False
        
        self._emergency_active = True
        self._emergency_start_time = time.time()
        self._emergency_triggered_by = operator_id or "SYSTEM"
        
        logger.warning(
            f"EMERGENCY TRIGGERED by {self._emergency_triggered_by} "
            f"at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        # Unlock all relays
        if self._relay:
            self._relay.lock_all()  # First lock all
        
        return True
    
    def clear_emergency(self, authorized_by: str) -> bool:
        """
        Clear emergency mode.
        
        Args:
            authorized_by: ID of authorized person clearing emergency
            
        Returns:
            True if cleared successfully
        """
        if not self._emergency_active:
            return True  # Already clear
        
        self._emergency_active = False
        self._emergency_cleared_by = authorized_by
        
        # Calculate emergency duration
        if self._emergency_start_time:
            duration = time.time() - self._emergency_start_time
            logger.info(
                f"Emergency cleared by {authorized_by}. "
                f"Duration: {duration:.1f}s"
            )
        
        # Re-lock all relays
        if self._relay:
            self._relay.lock_all()
        
        return True
    
    def is_emergency_active(self) -> bool:
        """Check if emergency mode is active."""
        return self._emergency_active
    
    def get_emergency_duration(self) -> Optional[float]:
        """Get duration of current emergency in seconds."""
        if not self._emergency_active or not self._emergency_start_time:
            return None
        return time.time() - self._emergency_start_time
    
    def get_status(self) -> DeviceStatus:
        """Get emergency handler status."""
        if not self._initialized:
            return DeviceStatus.INITIALIZING
        if self._emergency_active:
            return DeviceStatus.ERROR  # Emergency is like an error state
        return DeviceStatus.OK
    
    def enable(self) -> None:
        """Enable emergency monitoring."""
        self._enabled = True
        logger.info("Emergency handler enabled")
    
    def disable(self) -> None:
        """Disable emergency monitoring."""
        self._enabled = False
        logger.warning("Emergency handler disabled")
    
    def get_emergency_info(self) -> dict:
        """Get detailed emergency status information."""
        return {
            "active": self._emergency_active,
            "triggered_by": self._emergency_triggered_by,
            "start_time": self._emergency_start_time,
            "duration": self.get_emergency_duration(),
            "cleared_by": self._emergency_cleared_by,
            "enabled": self._enabled,
        }
