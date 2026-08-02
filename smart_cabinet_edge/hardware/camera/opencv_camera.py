"""
OpenCV Camera Adapter

Real camera implementation using OpenCV.
"""

import time
import logging
from typing import Optional

try:
    import cv2
    import numpy as np
except ImportError as e:
    cv2 = None
    np = None
    OPENCV_IMPORT_ERROR = e

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)


class OpenCVCamera:
    """
    Camera implementation using OpenCV.
    
    Supports USB cameras and video files.
    """
    
    def __init__(
        self,
        device_id: int = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30
    ):
        """
        Initialize OpenCV camera.
        
        Args:
            device_id: Camera device ID (0 = first camera)
            width: Frame width
            height: Frame height
            fps: Target frames per second
        """
        if cv2 is None:
            raise RuntimeError(f"OpenCV not available: {OPENCV_IMPORT_ERROR}")
        
        self._device_id = device_id
        self._width = width
        self._height = height
        self._fps = fps
        self._cap: Optional[cv2.VideoCapture] = None
        self._is_open = False
        self._frame_count = 0
        self._error_count = 0
    
    def open(self) -> bool:
        """
        Open the camera.
        
        Returns:
            True if camera opened successfully
        """
        try:
            self._cap = cv2.VideoCapture(self._device_id)
            
            if not self._cap.isOpened():
                logger.error(f"Failed to open camera device {self._device_id}")
                return False
            
            # Set resolution
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
            
            # Try to set FPS (may not be supported by all cameras)
            self._cap.set(cv2.CAP_PROP_FPS, self._fps)
            
            # Read first frame to verify camera works
            ret, frame = self._cap.read()
            if not ret:
                logger.error("Camera opened but failed to read first frame")
                self._cap.release()
                self._cap = None
                return False
            
            self._is_open = True
            logger.info(f"Camera {self._device_id} opened successfully")
            logger.info(
                f"Resolution: {int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
                f"{int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}"
            )
            return True
            
        except Exception as e:
            logger.exception(f"Error opening camera: {e}")
            return False
    
    def close(self) -> None:
        """Close the camera."""
        if self._cap:
            self._cap.release()
            self._cap = None
        self._is_open = False
        logger.info("Camera closed")
    
    def is_open(self) -> bool:
        """Check if camera is open."""
        return self._is_open and self._cap is not None
    
    def read_frame(self) -> Optional[np.ndarray]:
        """
        Read a frame from the camera.
        
        Returns:
            RGB frame as numpy array, or None if failed
        """
        if not self.is_open():
            return None
        
        try:
            ret, frame = self._cap.read()
            if not ret:
                self._error_count += 1
                if self._error_count > 10:
                    logger.warning("Multiple frame read failures")
                return None
            
            self._error_count = 0
            self._frame_count += 1
            
            # Convert BGR to RGB
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
        except Exception as e:
            logger.exception(f"Error reading frame: {e}")
            return None
    
    def get_resolution(self) -> tuple[int, int]:
        """Get camera resolution."""
        if self._cap:
            w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            return (w, h)
        return (self._width, self._height)
    
    def set_resolution(self, width: int, height: int) -> bool:
        """Set camera resolution."""
        if not self._cap:
            return False
        
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        actual_w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        if actual_w != width or actual_h != height:
            logger.warning(
                f"Resolution change failed: requested "
                f"{width}x{height}, got {actual_w}x{actual_h}"
            )
            return False
        
        self._width = width
        self._height = height
        return True
    
    def get_fps(self) -> int:
        """Get camera FPS."""
        if self._cap:
            return int(self._cap.get(cv2.CAP_PROP_FPS))
        return self._fps
    
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        if not self._is_open:
            return DeviceStatus.DISCONNECTED
        
        if self._error_count > 5:
            return DeviceStatus.ERROR
        
        return DeviceStatus.OK
    
    def get_frame_count(self) -> int:
        """Get total frames read."""
        return self._frame_count
