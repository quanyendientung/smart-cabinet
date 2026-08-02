"""
Windows Relay Adapter

USB/Serial relay controller for Windows systems.
"""

import time
import logging
from typing import Dict, Optional

from hardware.interfaces import RelayStatus


logger = logging.getLogger(__name__)

# Check for serial availability
SERIAL_AVAILABLE = False
try:
    import serial
    SERIAL_AVAILABLE = True
except ImportError:
    serial = None
    logger.warning("pyserial not available")


class WindowsRelayAdapter:
    """
    USB/Serial relay controller for Windows.
    
    Supports common USB relay modules with serial control.
    """
    
    # Common USB relay commands
    CMD_ON = b'\xA0\x01\x01\xA2'  # Channel 1 ON
    CMD_OFF = b'\xA0\x01\x00\xA1'  # Channel 1 OFF
    
    def __init__(
        self,
        port: str = 'COM3',
        num_channels: int = 8
    ):
        """
        Initialize Windows relay adapter.
        
        Args:
            port: Serial port (e.g., 'COM3')
            num_channels: Number of relay channels
        """
        if not SERIAL_AVAILABLE:
            raise RuntimeError("pyserial not available")
        
        self._port = port
        self._num_channels = num_channels
        self._serial: Optional[serial.Serial] = None
        self._states: Dict[int, RelayStatus] = {
            i: RelayStatus.LOCKED for i in range(num_channels)
        }
        self._initialized = False
    
    def initialize(self) -> bool:
        """Initialize the serial connection."""
        try:
            self._serial = serial.Serial(
                port=self._port,
                baudrate=9600,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            self._initialized = True
            logger.info(f"Serial relay initialized on {self._port}")
            return True
            
        except Exception as e:
            logger.exception(f"Failed to initialize serial relay: {e}")
            return False
    
    def shutdown(self) -> None:
        """Shutdown the relay controller."""
        try:
            # Lock all relays
            self.lock_all()
            
            # Close serial
            if self._serial and self._serial.is_open:
                self._serial.close()
            
            self._initialized = False
            logger.info("Serial relay shutdown")
            
        except Exception as e:
            logger.exception(f"Error during serial relay shutdown: {e}")
    
    def _send_command(self, channel: int, on: bool) -> bool:
        """
        Send command to relay.
        
        Args:
            channel: Channel number (0-indexed)
            on: True to turn on, False to turn off
            
        Returns:
            True if successful
        """
        if not self._serial or not self._serial.is_open:
            logger.error("Serial port not open")
            return False
        
        try:
            # USB relay format: 0xA0 + channel + state + checksum
            state = 0x01 if on else 0x00
            cmd = bytes([0xA0, channel + 1, state, 0xA0 + channel + 1 + state])
            
            self._serial.write(cmd)
            time.sleep(0.1)  # Allow relay to actuate
            
            return True
            
        except Exception as e:
            logger.exception(f"Failed to send relay command: {e}")
            return False
    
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
        
        if not self._send_command(channel, True):
            return False
        
        self._states[channel] = RelayStatus.UNLOCKED
        logger.info(f"Channel {channel} unlocked for {duration}s")
        
        # Schedule re-lock
        def _relock():
            self.lock(channel)
        
        timer = __import__('threading').Timer(duration, _relock)
        timer.daemon = True
        timer.start()
        
        return True
    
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
        
        if self._send_command(channel, False):
            self._states[channel] = RelayStatus.LOCKED
            return True
        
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
