"""
Camera Module

Camera device adapters.
"""

from hardware.camera.camera_interface import ICamera
from hardware.camera.mock_camera import MockCamera

try:
    from hardware.camera.opencv_camera import OpenCVCamera
except ImportError:
    OpenCVCamera = None

__all__ = [
    "ICamera",
    "MockCamera",
    "OpenCVCamera",
]
