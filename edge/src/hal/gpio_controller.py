"""
GPIO-based Door Lock Controller

Controls electromagnetic locks and monitors door state via GPIO pins.
Supports both real hardware (Raspberry Pi) and mock implementations for testing.

Hardware Configuration:
- Relay Module: Controls 12V/24V electromagnetic lock
- Magnetic Reed Switch: Monitors door open/closed state
- Buzzer (optional): Audio feedback for lock/unlock events

Wiring:
    ┌─────────────────┐
    │   Raspberry Pi  │
    │                 │
    │  GPIO 17 ───────┼──► Relay (Lock Control)
    │  GPIO 27 ───────┼──► Reed Switch (Door Sensor)
    │  GPIO 22 ───────┼──► Buzzer (Optional)
    └─────────────────┘
"""

import logging

from .interfaces import IDoorController

logger = logging.getLogger(__name__)


class HardwareNotAvailableError(Exception):
    """Raised when GPIO hardware is not available (e.g., not on Raspberry Pi)."""


class MagneticLockController(IDoorController):
    """
    Controls a 12V/24V electromagnetic lock via a relay module,
    and monitors door state via a magnetic reed switch.
    
    The lock is fail-safe: it disengages when power is removed
    (compliant with healthcare safety requirements).
    
    Attributes:
        relay_pin: BCM GPIO pin number for lock relay
        sensor_pin: BCM GPIO pin number for door sensor
        buzzer_pin: BCM GPIO pin number for buzzer (optional)
    """
    
    def __init__(
        self,
        relay_pin: int = 17,
        sensor_pin: int = 27,
        buzzer_pin: int | None = None,
    ):
        self.relay_pin = relay_pin
        self.sensor_pin = sensor_pin
        self.buzzer_pin = buzzer_pin
        
        self._relay: object | None = None
        self._door_sensor: object | None = None
        self._buzzer: object | None = None
        self._is_unlocked: bool = False
        
        self._initialize_hardware()
    
    def _initialize_hardware(self) -> None:
        """Initialize GPIO devices with proper configuration."""
        try:
            from gpiozero import Button, Buzzer, DigitalOutputDevice
            
            # Initialize lock relay (active_low for low-level trigger)
            self._relay = DigitalOutputDevice(
                self.relay_pin,
                active_high=False,
                initial_value=False,  # Locked on startup
            )
            logger.info(f"Lock relay initialized on GPIO {self.relay_pin}")
            
            # Initialize door sensor (pull_up for normally-open reed switch)
            self._door_sensor = Button(
                self.sensor_pin,
                pull_up=True,
            )
            logger.info(f"Door sensor initialized on GPIO {self.sensor_pin}")
            
            # Initialize buzzer if configured
            if self.buzzer_pin is not None:
                self._buzzer = Buzzer(self.buzzer_pin)
                logger.info(f"Buzzer initialized on GPIO {self.buzzer_pin}")
                
        except ImportError:
            raise HardwareNotAvailableError(
                "gpiozero not installed. Install with: pip install gpiozero"
            )
        except Exception as e:
            if "No access to /dev/gpio" in str(e) or "Permission denied" in str(e):
                raise HardwareNotAvailableError(
                    f"GPIO access denied. Run as root or add user to gpio group: {e}"
                )
            raise
    
    def unlock(self) -> None:
        """
        Disengage the electromagnetic lock to allow door opening.
        
        This activates the relay, removing power from the lock.
        The door can now be opened.
        """
        if self._relay is None:
            logger.warning("Lock relay not initialized")
            return
            
        logger.info("Hardware HAL: Disengaging electromagnetic lock")
        self._relay.on()
        self._is_unlocked = True
        
        # Audio feedback
        self._beep("unlock")
    
    def lock(self) -> None:
        """
        Engage the electromagnetic lock to prevent door opening.
        
        This deactivates the relay, applying power to the lock.
        The door is secured.
        """
        if self._relay is None:
            logger.warning("Lock relay not initialized")
            return
            
        logger.info("Hardware HAL: Engaging electromagnetic lock")
        self._relay.off()
        self._is_unlocked = False
        
        # Audio feedback
        self._beep("lock")
    
    def is_closed(self) -> bool:
        """
        Query the current door state.
        
        Returns:
            True if the door is closed (magnet aligned with reed switch),
            False if the door is open.
        """
        if self._door_sensor is None:
            logger.warning("Door sensor not initialized")
            return True  # Default to safe state
            
        # is_pressed returns True when magnet is close (door closed)
        return self._door_sensor.is_pressed
    
    def is_locked(self) -> bool:
        """
        Query the current lock state.
        
        Returns:
            True if the lock is engaged, False if disengaged.
        """
        return not self._is_unlocked
    
    def _beep(self, event: str) -> None:
        """Play audio feedback for lock events."""
        if self._buzzer is None:
            return
            
        try:
            if event == "unlock":
                # Two short beeps for unlock
                self._buzzer.beep(on_time=0.1, n=2, background=True)
            elif event == "lock":
                # One long beep for lock
                self._buzzer.beep(on_time=0.3, n=1, background=True)
        except Exception as e:
            logger.warning(f"Buzzer error: {e}")
    
    def close(self) -> None:
        """
        Release GPIO resources.
        
        Call this during application shutdown.
        """
        logger.info("Releasing GPIO resources")
        
        # Ensure lock is engaged
        self.lock()
        
        # Close devices
        if self._relay:
            self._relay.close()
            self._relay = None
            
        if self._door_sensor:
            self._door_sensor.close()
            self._door_sensor = None
            
        if self._buzzer:
            self._buzzer.close()
            self._buzzer = None


class MockDoorController(IDoorController):
    """
    Mock implementation for testing without hardware.
    
    Simulates door lock behavior in memory for CI/CD pipelines
    and local development.
    """
    
    def __init__(self):
        self._is_unlocked = False
        self._door_closed = True
        self._unlock_count = 0
        self._lock_count = 0
        self._closed = True
        
        logger.info("MockDoorController initialized (no hardware)")
    
    def unlock(self) -> None:
        logger.info("MockDoorController: Unlocking door")
        self._is_unlocked = True
        self._unlock_count += 1
    
    def lock(self) -> None:
        logger.info("MockDoorController: Locking door")
        self._is_unlocked = False
        self._lock_count += 1
    
    def is_closed(self) -> bool:
        return self._door_closed
    
    def is_locked(self) -> bool:
        return not self._is_unlocked
    
    def set_door_state(self, closed: bool) -> None:
        """Set simulated door state for testing."""
        self._door_closed = closed
    
    @property
    def unlock_count(self) -> int:
        return self._unlock_count
    
    @property
    def lock_count(self) -> int:
        return self._lock_count
    
    def close(self) -> None:
        """Release mock resources (no-op)."""
        logger.info("MockDoorController: Releasing mock resources")
