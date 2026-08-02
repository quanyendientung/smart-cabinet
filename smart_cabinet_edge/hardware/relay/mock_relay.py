"""
Mock Relay Adapter

Mock relay controller for development and testing.
"""

import time
import logging
import threading
from typing import Dict

from hardware.interfaces import RelayStatus


logger = logging.getLogger(__name__)


class MockRelay:
    """
    Mock relay controller for testing without hardware.
    """
    
    def __init__(self, num_channels: int = 32):
        """
        Initialize mock relay.
        
        Args:
            num_channels: Number of relay channels
        """
        self._num_channels = num_channels
        self._states: Dict[int, RelayStatus] = {
            i: RelayStatus.LOCKED for i in range(num_channels)
        }
        self._active_channels: Dict[int, threading.Timer] = {}
        self._initialized = False
    
    def initialize(self) -> bool:
        """Initialize the relay controller."""
        logger.info(f"Mock relay initialized with {self._num_channels} channels")
        self._initialized = True
        return True
    
    def shutdown(self) -> None:
        """Shutdown the relay controller."""
        # Cancel all active timers
        for timer in self._active_channels.values():
            timer.cancel()
        self._active_channels.clear()
        
        # Lock all relays
        for i in range(self._num_channels):
            self._states[i] = RelayStatus.LOCKED
        
        self._initialized = False
        logger.info("Mock relay shutdown")
    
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
            logger.error(f"Invalid channel: {channel}")
            return False
        
        # Cancel any existing timer
        if channel in self._active_channels:
            self._active_channels[channel].cancel()
        
        # Set to unlocked
        self._states[channel] = RelayStatus.UNLOCKED
        logger.info(f"Channel {channel} unlocked for {duration}s")
        
        # Set timer to re-lock
        timer = threading.Timer(duration, self._auto_relock, args=[channel])
        timer.daemon = True
        timer.start()
        self._active_channels[channel] = timer
        
        return True
    
    def _auto_relock(self, channel: int) -> None:
        """Auto re-lock a channel after unlock duration."""
        self._states[channel] = RelayStatus.LOCKED
        if channel in self._active_channels:
            del self._active_channels[channel]
        logger.debug(f"Channel {channel} auto-relocked")
    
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
        
        # Cancel any active unlock timer
        if channel in self._active_channels:
            self._active_channels[channel].cancel()
            del self._active_channels[channel]
        
        self._states[channel] = RelayStatus.LOCKED
        logger.info(f"Channel {channel} locked")
        return True
    
    def lock_all(self) -> bool:
        """Lock all relays."""
        for channel in self._states:
            self.lock(channel)
        return True
    
    def get_status(self, channel: int) -> RelayStatus:
        """
        Get the status of a relay channel.
        
        Args:
            channel: Relay channel number
            
        Returns:
            Current relay status
        """
        if not self.is_channel_valid(channel):
            return RelayStatus.ERROR
        return self._states.get(channel, RelayStatus.UNKNOWN)
    
    def is_channel_valid(self, channel: int) -> bool:
        """Check if a channel number is valid."""
        return 0 <= channel < self._num_channels
    
    def get_all_status(self) -> Dict[int, RelayStatus]:
        """Get status of all channels."""
        return self._states.copy()
    
    def get_num_channels(self) -> int:
        """Get total number of channels."""
        return self._num_channels
