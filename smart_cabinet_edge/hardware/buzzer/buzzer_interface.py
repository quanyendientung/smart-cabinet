"""
Buzzer Interface

Abstract interface for buzzer devices.
"""

from abc import ABC, abstractmethod

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hardware.interfaces import IBuzzer as BaseIBuzzer, DeviceStatus


class IBuzzer(BaseIBuzzer):
    """Buzzer interface."""
    pass
