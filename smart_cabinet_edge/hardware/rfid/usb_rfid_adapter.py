"""
USB RFID Adapter

USB HID RFID reader implementation.
"""

import logging
from typing import Optional

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)

# Try to import HID for USB HID access
HID_AVAILABLE = False
try:
    import hid
    HID_AVAILABLE = True
except ImportError:
    hid = None
    logger.warning("hidapi not available, USB RFID not supported")


class USBRFIDAdapter:
    """
    USB HID RFID reader adapter.
    
    Supports most USB HID RFID readers.
    """
    
    # Common HID RFID reader VID/PID pairs
    KNOWN_DEVICES = [
        (0x0C2E, 0x0401),  # Example RFID reader
        (0xFFFF, 0x0035),  # Generic HID RFID
    ]
    
    def __init__(
        self,
        vid: Optional[int] = None,
        pid: Optional[int] = None,
        device_path: Optional[str] = None
    ):
        """
        Initialize USB RFID adapter.
        
        Args:
            vid: USB Vendor ID (auto-detect if None)
            pid: USB Product ID (auto-detect if None)
            device_path: Specific device path (overrides vid/pid)
        """
        if not HID_AVAILABLE:
            raise RuntimeError("HID API not available (hidapi not installed)")
        
        self._vid = vid
        self._pid = pid
        self._device_path = device_path
        self._device: Optional[hid.device] = None
        self._is_connected = False
    
    def connect(self) -> bool:
        """
        Connect to the RFID reader.
        
        Returns:
            True if connected successfully
        """
        try:
            if self._device_path:
                # Connect to specific device
                self._device = hid.device()
                self._device.open_path(self._device_path.encode())
            elif self._vid and self._pid:
                # Connect by VID/PID
                self._device = hid.device()
                self._device.open(self._vid, self._pid)
            else:
                # Auto-detect
                self._device = hid.device()
                for vid, pid in self.KNOWN_DEVICES:
                    try:
                        self._device.open(vid, pid)
                        break
                    except Exception:
                        continue
                else:
                    logger.error("No known RFID reader found")
                    return False
            
            self._device.set_nonblocking(1)
            self._is_connected = True
            logger.info(f"Connected to RFID reader")
            return True
            
        except Exception as e:
            logger.exception(f"Failed to connect to RFID reader: {e}")
            return False
    
    def disconnect(self) -> None:
        """Disconnect from the RFID reader."""
        if self._device:
            self._device.close()
            self._device = None
        self._is_connected = False
        logger.info("Disconnected from RFID reader")
    
    def is_connected(self) -> bool:
        """Check if connected."""
        return self._is_connected
    
    def read_uid(self, timeout_ms: int = 100) -> Optional[str]:
        """
        Read an RFID card UID.
        
        Args:
            timeout_ms: Timeout in milliseconds
            
        Returns:
            Card UID or None
        """
        if not self._is_connected or not self._device:
            return None
        
        try:
            # Read data from HID
            data = self._device.read(64, timeout_ms)
            if not data:
                return None
            
            # Parse HID report (format varies by reader)
            # Most HID RFID readers send the UID as ASCII hex
            uid = self._parse_uid(data)
            return uid
            
        except Exception as e:
            logger.exception(f"Error reading RFID: {e}")
            return None
    
    def _parse_uid(self, data: bytes) -> Optional[str]:
        """
        Parse UID from HID report data.
        
        Args:
            data: Raw HID report data
            
        Returns:
            Parsed UID string
        """
        if not data:
            return None
        
        # Try to find ASCII hex digits in the data
        hex_chars = "0123456789ABCDEFabcdef"
        uid_chars = []
        
        for byte in data:
            char = chr(byte)
            if char in hex_chars:
                uid_chars.append(char)
            elif uid_chars:
                # Stop at first non-hex after some chars
                if len(uid_chars) >= 8:
                    break
                uid_chars = []
        
        if uid_chars:
            return "".join(uid_chars[:16])  # Max 16 chars
        
        return None
    
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        if not self._is_connected:
            return DeviceStatus.DISCONNECTED
        return DeviceStatus.OK
    
    def get_device_info(self) -> dict:
        """Get device information."""
        if not self._device:
            return {}
        
        return {
            "manufacturer": self._device.get_manufacturer_string(),
            "product": self._device.get_product_string(),
            "serial": self._device.get_serial_number_string(),
        }
