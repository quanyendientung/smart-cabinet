"""
RFID Module

RFID reader adapters.
"""

from hardware.rfid.rfid_interface import IRFIDReader

try:
    from hardware.rfid.usb_rfid_adapter import USBRFIDAdapter
except ImportError:
    USBRFIDAdapter = None

from hardware.rfid.mock_rfid import MockRFID

__all__ = [
    "IRFIDReader",
    "USBRFIDAdapter",
    "MockRFID",
]
