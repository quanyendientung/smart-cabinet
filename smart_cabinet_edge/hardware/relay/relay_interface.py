"""
Relay Interface

Abstract interface for relay controllers.
"""

from abc import ABC, abstractmethod
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hardware.interfaces import IRelayController as BaseIRelayController, RelayStatus as BaseRelayStatus


class IRelayController(BaseIRelayController):
    """Relay controller interface."""
    pass


class RelayStatus(BaseRelayStatus):
    """Relay state enumeration."""
    pass
