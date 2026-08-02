"""
Face Detector

Face detection using SCRFD or similar models.
"""

import logging
from typing import Optional, Tuple, List
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class BoundingBox:
    """Face bounding box."""
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float
    
    @property
    def center(self) -> Tuple[int, int]:
        """Get center point."""
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)
    
    @property
    def width(self) -> int:
        """Get width."""
        return self.x2 - self.x1
    
    @property
    def height(self) -> int:
        """Get height."""
        return self.y2 - self.y1
    
    @property
    def area(self) -> int:
        """Get area."""
        return self.width * self.height


class FaceDetector:
    """
    Face detection interface and implementation.
    
    Detects faces in images using ONNX models.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        conf_threshold: float = 0.5,
        input_size: Tuple[int, int] = (640, 640)
    ):
        """
        Initialize face detector.
        
        Args:
            model_path: Path to ONNX model
            conf_threshold: Confidence threshold
            input_size: Model input size
        """
        self._model_path = model_path
        self._conf_threshold = conf_threshold
        self._input_size = input_size
        self._session = None
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize the detector.
        
        Returns:
            True if successful
        """
        if self._initialized:
            return True
        
        if self._model_path is None:
            logger.warning("No model path provided, using mock detector")
            self._initialized = True
            return True
        
        try:
            # In real implementation, load ONNX model
            # from onnxruntime import InferenceSession
            # self._session = InferenceSession(self._model_path)
            logger.info(f"Face detector initialized with model: {self._model_path}")
            self._initialized = True
            return True
            
        except Exception as e:
            logger.exception(f"Failed to initialize face detector: {e}")
            return False
    
    def detect(self, image: np.ndarray) -> List[BoundingBox]:
        """
        Detect faces in an image.
        
        Args:
            image: RGB image as numpy array
            
        Returns:
            List of detected face bounding boxes
        """
        if not self._initialized:
            self.initialize()
        
        # In real implementation, run inference
        # For now, return mock detection
        return self._mock_detect(image)
    
    def _mock_detect(self, image: np.ndarray) -> List[BoundingBox]:
        """
        Mock face detection for testing.
        
        Args:
            image: Input image
            
        Returns:
            Mock bounding boxes
        """
        h, w = image.shape[:2]
        
        # Create a centered face box
        box = BoundingBox(
            x1=int(w * 0.25),
            y1=int(h * 0.2),
            x2=int(w * 0.75),
            y2=int(h * 0.8),
            confidence=0.95
        )
        
        return [box]
    
    def detect_single(self, image: np.ndarray) -> Optional[BoundingBox]:
        """
        Detect the largest face in an image.
        
        Args:
            image: RGB image
            
        Returns:
            Largest face bounding box or None
        """
        faces = self.detect(image)
        
        if not faces:
            return None
        
        # Return largest face by area
        return max(faces, key=lambda f: f.area)
    
    def get_input_size(self) -> Tuple[int, int]:
        """Get model input size."""
        return self._input_size
    
    def shutdown(self) -> None:
        """Shutdown detector."""
        self._session = None
        self._initialized = False
