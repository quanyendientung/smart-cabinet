"""
Mock RFID Adapter

Mock RFID reader for development and testing.
"""

import time
import logging
import threading
from typing import Optional, Callable

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)


class MockRFID:
    """
    Mock RFID reader for testing without hardware.
    
    Can simulate card reads with callbacks or direct assignment.
    """
    
    def __init__(self, default_uid: Optional[str] = None):
        """
        Initialize mock RFID.
        
        Args:
            default_uid: Default UID to return on read
        """
        self._is_connected = False
        self._default_uid = default_uid or "MOCK12345678"
        self._last_uid: Optional[str] = None
        self._read_callback: Optional[Callable[[str], None]] = None
        self._read_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Pre-loaded card UIDs for testing
        self._card_uids = {
            "MOCK12345678": "Test User 1",
            "MOCK87654321": "Test User 2",
            "NURSE001": "Nurse Smith",
            "PHARM001": "Pharm. Johnson",
            "ADMIN001": "Admin User",
        }
    
    def connect(self) -> bool:
        """Connect to mock RFID reader."""
        logger.info("Connecting to mock RFID reader")
        self._is_connected = True
        return True
    
    def disconnect(self) -> None:
        """Disconnect from mock RFID reader."""
        self._running = False
        if self._read_thread and self._read_thread.is_alive():
            self._read_thread.join(timeout=1.0)
        self._is_connected = False
        logger.info("Disconnected from mock RFID reader")
    
    def is_connected(self) -> bool:
        """Check if connected."""
        return self._is_connected
    
    def read_uid(self, timeout_ms: int = 100) -> Optional[str]:
        """
        Read an RFID card UID.
        
        Args:
            timeout_ms: Timeout in milliseconds
            
        Returns:
            Card UID or None if no card present
        """
        if not self._is_connected:
            return None
        
        # Return last read UID if available (card still present)
        if self._last_uid:
            return self._last_uid
        
        # Simulate no card
        return None
    
    def set_card(self, uid: Optional[str]) -> None:
        """
        Simulate a card being present.
        
        Args:
            uid: Card UID to return, or None for no card
        """
        self._last_uid = uid
        if uid and self._read_callback:
            self._read_callback(uid)
    
    def set_callback(self, callback: Callable[[str], None]) -> None:
        """
        Set callback for card read events.
        
        Args:
            callback: Function to call when card is read
        """
        self._read_callback = callback
    
    def start_continuous_read(self) -> None:
        """Start continuous card reading in background thread."""
        if self._running:
            return
        
        self._running = True
        self._read_thread = threading.Thread(
            target=self._continuous_read_loop,
            daemon=True
        )
        self._read_thread.start()
        logger.info("Started continuous RFID reading")
    
    def stop_continuous_read(self) -> None:
        """Stop continuous card reading."""
        self._running = False
    
    def _continuous_read_loop(self) -> None:
        """Background loop for continuous reading."""
        while self._running:
            # Simulate polling
            time.sleep(0.1)
            
            # Occasionally simulate card removal/insertion
            if self._last_uid and self._card_uids:
                # 5% chance of card being removed
                if time.time() % 20 < 1:
                    self._last_uid = None
    
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        if not self._is_connected:
            return DeviceStatus.DISCONNECTED
        return DeviceStatus.OK
    
    def get_device_info(self) -> dict:
        """Get device information."""
        return {
            "name": "Mock RFID Reader",
            "model": "MOCK-RFID-001",
            "firmware": "1.0.0",
            "connected": self._is_connected,
        }
    
    def simulate_card_read(self, uid: str) -> None:
        """
        Simulate reading a specific card.
        
        Args:
            uid: Card UID to simulate reading
        """
        if uid in self._card_uids:
            self._last_uid = uid
            logger.info(f"Mock RFID: Card read - {uid}")
            if self._read_callback:
                self._read_callback(uid)
        else:
            logger.warning(f"Unknown card UID: {uid}")
