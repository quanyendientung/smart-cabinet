"""
Hardware Abstraction Layer Interfaces

Defines abstract interfaces for all hardware devices.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional
import numpy as np


class DeviceStatus(Enum):
    """Device status enumeration."""
    OK = "ok"
    INITIALIZING = "initializing"
    ERROR = "error"
    DISCONNECTED = "disconnected"
    UNSUPPORTED = "unsupported"


class ICamera(ABC):
    """
    Abstract interface for camera devices.
    
    Implementations should handle USB cameras, IP cameras,
    or mock cameras for testing.
    """
    
    @abstractmethod
    def open(self) -> bool:
        """Open the camera connection."""
        pass
    
    @abstractmethod
    def close(self) -> None:
        """Close the camera connection."""
        pass
    
    @abstractmethod
    def is_open(self) -> bool:
        """Check if camera is open."""
        pass
    
    @abstractmethod
    def read_frame(self) -> Optional[np.ndarray]:
        """
        Read a single frame from the camera.
        
        Returns:
            RGB frame as numpy array, or None if failed
        """
        pass
    
    @abstractmethod
    def get_resolution(self) -> tuple[int, int]:
        """Get camera resolution as (width, height)."""
        pass
    
    @abstractmethod
    def set_resolution(self, width: int, height: int) -> bool:
        """Set camera resolution."""
        pass
    
    @abstractmethod
    def get_fps(self) -> int:
        """Get camera FPS."""
        pass
    
    @abstractmethod
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        pass


class IRFIDReader(ABC):
    """
    Abstract interface for RFID readers.
    
    Implementations should handle USB HID, serial, or mock readers.
    """
    
    @abstractmethod
    def connect(self) -> bool:
        """Connect to the RFID reader."""
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """Disconnect from the RFID reader."""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connected to reader."""
        pass
    
    @abstractmethod
    def read_uid(self, timeout_ms: int = 100) -> Optional[str]:
        """
        Read an RFID card UID.
        
        Args:
            timeout_ms: Timeout in milliseconds
            
        Returns:
            Card UID string, or None if no card present
        """
        pass
    
    @abstractmethod
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        pass
    
    @abstractmethod
    def get_device_info(self) -> dict:
        """Get device information."""
        pass


class RelayStatus(Enum):
    """Relay state enumeration."""
    UNKNOWN = "unknown"
    LOCKED = "locked"
    UNLOCKED = "unlocked"
    ERROR = "error"


class IRelayController(ABC):
    """
    Abstract interface for relay controllers.
    
    Implementations should handle GPIO, USB relay modules,
    or mock controllers.
    """
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the relay controller."""
        pass
    
    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown the relay controller."""
        pass
    
    @abstractmethod
    def unlock(self, channel: int, duration: float) -> bool:
        """
        Unlock a relay for a specified duration.
        
        Args:
            channel: Relay channel number
            duration: Duration in seconds
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def lock(self, channel: int) -> bool:
        """
        Lock (deactivate) a relay.
        
        Args:
            channel: Relay channel number
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def lock_all(self) -> bool:
        """Lock all relays."""
        pass
    
    @abstractmethod
    def get_status(self, channel: int) -> RelayStatus:
        """
        Get the status of a relay channel.
        
        Args:
            channel: Relay channel number
            
        Returns:
            Current relay status
        """
        pass
    
    @abstractmethod
    def is_channel_valid(self, channel: int) -> bool:
        """Check if a channel number is valid."""
        pass
    
    @abstractmethod
    def get_all_status(self) -> dict[int, RelayStatus]:
        """Get status of all channels."""
        pass


class IBuzzer(ABC):
    """
    Abstract interface for buzzer/alarm devices.
    """
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the buzzer."""
        pass
    
    @abstractmethod
    def beep(self, duration_ms: int = 200) -> bool:
        """
        Play a single beep.
        
        Args:
            duration_ms: Beep duration in milliseconds
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def beep_pattern(self, pattern: list[int]) -> bool:
        """
        Play a beep pattern.
        
        Args:
            pattern: List of (duration_on, duration_off) in ms
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def alarm(self, duration_ms: int = 1000) -> bool:
        """
        Play an alarm sound.
        
        Args:
            duration_ms: Alarm duration in milliseconds
            
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """Stop any playing sound."""
        pass
    
    @abstractmethod
    def get_status(self) -> DeviceStatus:
        """Get buzzer status."""
        pass


class IEmergencyHandler(ABC):
    """
    Abstract interface for emergency override handling.
    
    Handles hardware emergency buttons and software emergency triggers.
    """
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the emergency handler."""
        pass
    
    @abstractmethod
    def is_emergency_pressed(self) -> bool:
        """Check if emergency button is pressed."""
        pass
    
    @abstractmethod
    def trigger_emergency(self, operator_id: Optional[str] = None) -> bool:
        """
        Trigger emergency mode.
        
        Args:
            operator_id: ID of operator triggering emergency
            
        Returns:
            True if emergency was triggered
        """
        pass
    
    @abstractmethod
    def clear_emergency(self, authorized_by: str) -> bool:
        """
        Clear emergency mode.
        
        Args:
            authorized_by: ID of authorized person clearing emergency
            
        Returns:
            True if cleared successfully
        """
        pass
    
    @abstractmethod
    def is_emergency_active(self) -> bool:
        """Check if emergency mode is active."""
        pass
    
    @abstractmethod
    def get_status(self) -> DeviceStatus:
        """Get emergency handler status."""
        pass
    
    @abstractmethod
    def enable(self) -> None:
        """Enable emergency monitoring."""
        pass
    
    @abstractmethod
    def disable(self) -> None:
        """Disable emergency monitoring."""
        pass
