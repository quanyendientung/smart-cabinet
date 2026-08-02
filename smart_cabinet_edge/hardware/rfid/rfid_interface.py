"""
RFID Interface

Abstract interface for RFID readers.
"""

from abc import ABC, abstractmethod
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hardware.interfaces import IRFIDReader as BaseIRFIDReader


class IRFIDReader(BaseIRFIDReader):
    """
    RFID reader interface extending the base hardware interface.
    """
    pass
