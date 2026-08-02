"""
Mock Camera Adapter

Mock camera for development and testing.
"""

import time
import numpy as np
import logging
from typing import Optional

from hardware.interfaces import DeviceStatus


logger = logging.getLogger(__name__)


class MockCamera:
    """
    Mock camera implementation for testing without hardware.
    """
    
    def __init__(
        self,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
        mock_fps: float = 1.0
    ):
        """
        Initialize mock camera.
        
        Args:
            width: Frame width
            height: Frame height
            fps: Target FPS
            mock_fps: How often to return actual frames (1.0 = every frame)
        """
        self._width = width
        self._height = height
        self._fps = fps
        self._mock_fps = mock_fps
        self._is_open = False
        self._frame_count = 0
        
        # Simulated face detection bounding box
        self._face_box = (100, 100, 440, 380)  # x1, y1, x2, y2
    
    def open(self) -> bool:
        """Open the mock camera."""
        logger.info("Opening mock camera")
        self._is_open = True
        return True
    
    def close(self) -> None:
        """Close the mock camera."""
        logger.info("Closing mock camera")
        self._is_open = False
    
    def is_open(self) -> bool:
        """Check if camera is open."""
        return self._is_open
    
    def read_frame(self) -> Optional[np.ndarray]:
        """
        Generate a mock frame.
        
        Returns a blue frame with a simulated face region.
        """
        if not self._is_open:
            return None
        
        self._frame_count += 1
        
        # Simulate frame rate
        time.sleep(1.0 / self._fps)
        
        # Create a blue-ish frame with gradient
        frame = np.zeros((self._height, self._width, 3), dtype=np.uint8)
        
        # Create gradient background
        for i in range(self._height):
            frame[i, :] = [50 + i // 4, 100 + i // 8, 150 + i // 4]
        
        # Add simulated face region (lighter area)
        x1, y1, x2, y2 = self._face_box
        frame[y1:y2, x1:x2] = [
            [200, 180, 160]  # Skin tone-ish color
            for _ in range(y2 - y1)
        ]
        
        # Add frame number overlay
        cv2 = self._get_cv2()
        if cv2:
            cv2.putText(
                frame,
                f"Mock Frame {self._frame_count}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 255, 255),
                2
            )
        
        return frame
    
    def _get_cv2(self):
        """Try to import cv2 for text overlay."""
        try:
            import cv2
            return cv2
        except ImportError:
            return None
    
    def get_resolution(self) -> tuple[int, int]:
        """Get camera resolution."""
        return (self._width, self._height)
    
    def set_resolution(self, width: int, height: int) -> bool:
        """Set camera resolution."""
        self._width = width
        self._height = height
        return True
    
    def get_fps(self) -> int:
        """Get camera FPS."""
        return self._fps
    
    def get_status(self) -> DeviceStatus:
        """Get device status."""
        if not self._is_open:
            return DeviceStatus.DISCONNECTED
        return DeviceStatus.OK
    
    def set_face_box(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Set the simulated face bounding box."""
        self._face_box = (x1, y1, x2, y2)
    
    def simulate_detection(self, detected: bool = True) -> None:
        """Simulate face detection result."""
        if detected:
            self._face_box = (100, 100, 440, 380)
        else:
            self._face_box = (0, 0, 0, 0)
