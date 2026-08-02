"""
System State Enumeration

Defines the operational states of the Smart Cabinet system.
"""

from enum import Enum, auto


class SystemState(Enum):
    """
    Represents the current operational state of the cabinet system.
    
    These states determine which operations are available and how
    the system responds to user interactions.
    """
    
    # Normal operational states
    IDLE = auto()
    """System is idle and awaiting user interaction."""
    
    AUTHENTICATING = auto()
    """A user is currently authenticating."""
    
    AUTHENTICATED = auto()
    """User successfully authenticated, ready for operations."""
    
    DISPENSING = auto()
    """A medication dispensing operation is in progress."""
    
    RESTOCKING = auto()
    """System is in pharmacist restocking mode."""
    
    MAINTENANCE = auto()
    """System is in maintenance/diagnostics mode."""
    
    CALIBRATION = auto()
    """System is calibrating sensors."""
    
    # Degraded/failure states
    DEGRADED_RFID_ONLY = auto()
    """Camera unavailable, RFID-only authentication."""
    
    DEGRADED_FACE_ONLY = auto()
    """RFID unavailable, face-only authentication."""
    
    DEGRADED_OFFLINE = auto()
    """Both camera and RFID unavailable, limited operation."""
    
    # Special states
    EMERGENCY = auto()
    """Emergency override mode active."""
    
    LOCKDOWN = auto()
    """System locked due to security concern."""
    
    STARTUP = auto()
    """System is initializing."""
    
    SHUTDOWN = auto()
    """System is shutting down."""
    
    ERROR = auto()
    """System encountered an error requiring attention."""
    
    def is_degraded(self) -> bool:
        """Check if system is in a degraded operational mode."""
        return self in {
            SystemState.DEGRADED_RFID_ONLY,
            SystemState.DEGRADED_FACE_ONLY,
            SystemState.DEGRADED_OFFLINE,
        }
    
    def is_normal_operation(self) -> bool:
        """Check if system is in normal full operation."""
        return self in {
            SystemState.IDLE,
            SystemState.AUTHENTICATED,
            SystemState.DISPENSING,
            SystemState.RESTOCKING,
        }
    
    def supports_dispensing(self) -> bool:
        """Check if system can perform dispensing operations."""
        return self.is_normal_operation() or self == SystemState.EMERGENCY
    
    def supports_controlled_dispensing(self) -> bool:
        """Check if system can dispense controlled substances."""
        return self == SystemState.AUTHENTICATED and not self.is_degraded()
