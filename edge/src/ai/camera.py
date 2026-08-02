"""
Hardware Camera Abstraction

Manages physical camera peripherals for the edge controller.
Provides buffer flushing for real-time latency requirements.
"""

import cv2
import logging
import threading
from typing import Optional, Tuple, Generator
import numpy as np

from .interfaces import IVideoSource

logger = logging.getLogger(__name__)


class USBCameraSource(IVideoSource):
    """
    USB/V4L2 camera source for standard video capture devices.
    
    Manages OpenCV VideoCapture with proper resource lifecycle.
    Implements buffer purging for minimal latency.
    """
    
    def __init__(
        self, 
        device_index: int = 0, 
        resolution: Tuple[int, int] = (640, 480),
        fps: int = 30
    ):
        """
        Initialize camera source.
        
        Args:
            device_index: V4L2 device index (0 = /dev/video0)
            resolution: (width, height) tuple
            fps: Target frames per second
        """
        self.device_index = device_index
        self.resolution = resolution
        self.fps = fps
        self._frame: Optional[np.ndarray] = None
        self._lock = threading.Lock()
        
        self.cap = cv2.VideoCapture(device_index)
        
        if not self.cap.isOpened():
            logger.critical(f"Camera HAL: Failed to bind to device {device_index}")
            raise RuntimeError(f"Camera device {device_index} unavailable")
        
        # Configure capture properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        
        # Set buffer size to 1 for minimal latency
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        actual_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        actual_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        
        logger.info(
            f"Camera HAL: Initialized device {device_index} at "
            f"{int(actual_width)}x{int(actual_height)} @ {fps}fps"
        )
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        Capture a single frame with buffer purging.
        
        Uses grab()/retrieve() pattern to discard stale frames
        and ensure real-time data acquisition.
        
        Returns:
            BGR image array or None on failure
        """
        # Purge buffer: grab and discard previous frames
        for _ in range(3):
            self.cap.grab()
        
        ret, frame = self.cap.retrieve()
        
        if not ret:
            logger.error("Camera HAL: Frame acquisition failed")
            return None
        
        return frame
    
    def capture_frames(self, max_frames: int = 10) -> Generator[np.ndarray, None, None]:
        """
        Capture multiple frames for continuous inference.
        
        Args:
            max_frames: Maximum frames to capture
            
        Yields:
            BGR image arrays
        """
        for _ in range(max_frames):
            frame = self.capture_frame()
            if frame is not None:
                yield frame
    
    def is_active(self) -> bool:
        """Check if camera is open and capturing."""
        return self.cap is not None and self.cap.isOpened()
    
    def release(self) -> None:
        """Release camera hardware resources."""
        if self.cap is not None:
            self.cap.release()
            logger.info(f"Camera HAL: Released device {self.device_index}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()


class MockVideoSource(IVideoSource):
    """
    Mock video source for testing and CI/CD environments.
    
    Generates synthetic frames without hardware dependencies.
    """
    
    def __init__(self, resolution: Tuple[int, int] = (640, 480)):
        self.resolution = resolution
        self._active = True
        self._frame_count = 0
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """Generate a synthetic test frame."""
        if not self._active:
            return None
        
        # Create synthetic image with timestamp overlay
        frame = np.zeros((self.resolution[1], self.resolution[0], 3), dtype=np.uint8)
        
        # Add visual marker for mock detection
        cv2.putText(
            frame,
            f"MOCK_FRAME_{self._frame_count}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )
        
        self._frame_count += 1
        return frame
    
    def is_active(self) -> bool:
        return self._active
    
    def release(self) -> None:
        self._active = False
