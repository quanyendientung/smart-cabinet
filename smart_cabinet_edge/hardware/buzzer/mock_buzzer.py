"""
Mock Buzzer Adapter

Mock buzzer for development and testing.
"""

import time
import logging
import threading
from typing import Optional

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)


class MockBuzzer:
    """
    Mock buzzer for testing without hardware.
    """
    
    def __init__(self):
        """Initialize mock buzzer."""
        self._initialized = False
        self._playing = False
        self._current_thread: Optional[threading.Thread] = None
    
    def initialize(self) -> bool:
        """Initialize the buzzer."""
        self._initialized = True
        logger.info("Mock buzzer initialized")
        return True
    
    def beep(self, duration_ms: int = 200) -> bool:
        """
        Play a single beep.
        
        Args:
            duration_ms: Beep duration in milliseconds
            
        Returns:
            True if successful
        """
        if not self._initialized:
            return False
        
        logger.info(f"Mock buzzer: beep({duration_ms}ms)")
        
        # In real implementation, this would play actual sound
        # For mock, we just log
        return True
    
    def beep_pattern(self, pattern: list[int]) -> bool:
        """
        Play a beep pattern.
        
        Args:
            pattern: List of (duration_on, duration_off) in ms
            
        Returns:
            True if successful
        """
        if not self._initialized:
            return False
        
        logger.info(f"Mock buzzer: beep_pattern({pattern})")
        
        # Play pattern in background
        def _play_pattern():
            for i, duration in enumerate(pattern):
                if i % 2 == 0:  # On
                    time.sleep(duration / 1000)
                else:  # Off
                    time.sleep(duration / 1000)
        
        thread = threading.Thread(target=_play_pattern, daemon=True)
        thread.start()
        
        return True
    
    def alarm(self, duration_ms: int = 1000) -> bool:
        """
        Play an alarm sound.
        
        Args:
            duration_ms: Alarm duration in milliseconds
            
        Returns:
            True if successful
        """
        if not self._initialized:
            return False
        
        logger.warning(f"Mock buzzer: ALARM({duration_ms}ms)")
        return True
    
    def stop(self) -> None:
        """Stop any playing sound."""
        if self._current_thread and self._current_thread.is_alive():
            # Would stop the sound
            pass
        self._playing = False
        logger.info("Mock buzzer: stopped")
    
    def get_status(self) -> DeviceStatus:
        """Get buzzer status."""
        if not self._initialized:
            return DeviceStatus.DISCONNECTED
        return DeviceStatus.OK
