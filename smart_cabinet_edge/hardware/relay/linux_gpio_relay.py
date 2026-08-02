"""
Linux GPIO Relay Adapter

GPIO-based relay controller for Linux/Raspberry Pi.
"""

import time
import logging
from typing import Dict, Optional

from hardware.interfaces import RelayStatus


logger = logging.getLogger(__name__)

# Check for GPIO availability
GPIO_AVAILABLE = False
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    try:
        import lgpio as GPIO
        GPIO_AVAILABLE = True
    except ImportError:
        GPIO = None
        logger.warning("No GPIO library available")


class LinuxGPIORelay:
    """
    GPIO-based relay controller for Linux systems.
    
    Supports Raspberry Pi and similar single-board computers.
    """
    
    # Default GPIO pin mappings for relay channels
    DEFAULT_PIN_MAP = {
        0: 18,   # Channel 0 -> GPIO 18
        1: 23,   # Channel 1 -> GPIO 23
        2: 24,   # Channel 2 -> GPIO 24
        3: 25,   # Channel 3 -> GPIO 25
        # Add more as needed
    }
    
    def __init__(
        self,
        num_channels: int = 32,
        pin_map: Optional[Dict[int, int]] = None
    ):
        """
        Initialize GPIO relay controller.
        
        Args:
            num_channels: Number of relay channels
            pin_map: Mapping of channel number to GPIO pin
        """
        if not GPIO_AVAILABLE:
            raise RuntimeError("No GPIO library available")
        
        self._num_channels = num_channels
        self._pin_map = pin_map or self.DEFAULT_PIN_MAP
        self._states: Dict[int, RelayStatus] = {}
        self._initialized = False
        self._chip: Optional[int] = None
    
    def initialize(self) -> bool:
        """Initialize the GPIO relay controller."""
        try:
            # Setup GPIO mode
            if hasattr(GPIO, 'setmode'):
                GPIO.setmode(GPIO.BCM)  # Use Broadcom pin-numbering
            
            # Configure pins
            for channel in range(self._num_channels):
                pin = self._pin_map.get(channel)
                if pin is not None:
                    GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH)  # HIGH = off (relay NC)
                self._states[channel] = RelayStatus.LOCKED
            
            self._initialized = True
            logger.info(f"GPIO relay initialized with {self._num_channels} channels")
            return True
            
        except Exception as e:
            logger.exception(f"Failed to initialize GPIO relay: {e}")
            return False
    
    def shutdown(self) -> None:
        """Shutdown the GPIO relay controller."""
        try:
            # Lock all relays
            self.lock_all()
            
            # Cleanup GPIO
            if hasattr(GPIO, 'cleanup'):
                GPIO.cleanup()
            
            self._initialized = False
            logger.info("GPIO relay shutdown")
            
        except Exception as e:
            logger.exception(f"Error during GPIO relay shutdown: {e}")
    
    def _get_pin(self, channel: int) -> Optional[int]:
        """Get GPIO pin for a channel."""
        return self._pin_map.get(channel)
    
    def unlock(self, channel: int, duration: float) -> bool:
        """
        Unlock a relay for a specified duration.
        
        Args:
            channel: Relay channel number
            duration: Duration in seconds
            
        Returns:
            True if successful
        """
        if not self.is_channel_valid(channel):
            return False
        
        pin = self._get_pin(channel)
        if pin is None:
            logger.error(f"No GPIO pin mapped for channel {channel}")
            return False
        
        try:
            # Unlock: Set GPIO LOW (relay energized, unlocked)
            if hasattr(GPIO, 'output'):
                GPIO.output(pin, GPIO.LOW)
            
            self._states[channel] = RelayStatus.UNLOCKED
            logger.info(f"Channel {channel} unlocked for {duration}s")
            
            # Schedule re-lock
            def _relock():
                self.lock(channel)
            
            timer = __import__('threading').Timer(duration, _relock)
            timer.daemon = True
            timer.start()
            
            return True
            
        except Exception as e:
            logger.exception(f"Failed to unlock channel {channel}: {e}")
            return False
    
    def lock(self, channel: int) -> bool:
        """
        Lock (deactivate) a relay.
        
        Args:
            channel: Relay channel number
            
        Returns:
            True if successful
        """
        if not self.is_channel_valid(channel):
            return False
        
        pin = self._get_pin(channel)
        if pin is None:
            return False
        
        try:
            # Lock: Set GPIO HIGH (relay de-energized, locked)
            if hasattr(GPIO, 'output'):
                GPIO.output(pin, GPIO.HIGH)
            
            self._states[channel] = RelayStatus.LOCKED
            return True
            
        except Exception as e:
            logger.exception(f"Failed to lock channel {channel}: {e}")
            return False
    
    def lock_all(self) -> bool:
        """Lock all relays."""
        for channel in range(self._num_channels):
            self.lock(channel)
        return True
    
    def get_status(self, channel: int) -> RelayStatus:
        """Get the status of a relay channel."""
        if not self.is_channel_valid(channel):
            return RelayStatus.ERROR
        return self._states.get(channel, RelayStatus.UNKNOWN)
    
    def is_channel_valid(self, channel: int) -> bool:
        """Check if a channel number is valid."""
        return 0 <= channel < self._num_channels
    
    def get_all_status(self) -> Dict[int, RelayStatus]:
        """Get status of all channels."""
        return self._states.copy()
