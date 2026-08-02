"""
Hardware Abstraction Layer Module

Provides hardware device interfaces and adapters.
"""

from hardware.interfaces import (
    ICamera,
    IRFIDReader,
    IRelayController,
    IBuzzer,
    IEmergencyHandler,
    DeviceStatus,
)

from hardware.hal_manager import HALManager

__all__ = [
    "ICamera",
    "IRFIDReader",
    "IRelayController",
    "IBuzzer",
    "IEmergencyHandler",
    "DeviceStatus",
    "HALManager",
]
