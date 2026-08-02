"""
Camera Interface

Abstract interface for camera devices.
"""

from abc import ABC, abstractmethod
from typing import Optional
import numpy as np

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hardware.interfaces import ICamera as BaseICamera, DeviceStatus


class ICamera(BaseICamera):
    """
    Camera interface extending the base hardware interface.
    """
    pass
