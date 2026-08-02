"""
Relay Module

Relay controller adapters.
"""

from hardware.relay.relay_interface import IRelayController, RelayStatus

from hardware.relay.mock_relay import MockRelay

try:
    from hardware.relay.linux_gpio_relay import LinuxGPIORelay
except ImportError:
    LinuxGPIORelay = None

try:
    from hardware.relay.windows_relay_adapter import WindowsRelayAdapter
except ImportError:
    WindowsRelayAdapter = None

__all__ = [
    "IRelayController",
    "RelayStatus",
    "MockRelay",
    "LinuxGPIORelay",
    "WindowsRelayAdapter",
]
