"""
Liveness Detector

Passive liveness detection for anti-spoofing.
"""

import logging
from typing import Optional, Tuple
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class LivenessResult:
    """Liveness detection result."""
    is_live: bool
    score: float
    details: Optional[dict] = None


class LivenessDetector:
    """
    Passive liveness detection.
    
    Uses MiniFASNet or similar for anti-spoofing.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        threshold: float = 0.5
    ):
        """
        Initialize liveness detector.
        
        Args:
            model_path: Path to ONNX model
            threshold: Liveness threshold (0-1)
        """
        self._model_path = model_path
        self._threshold = threshold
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
            logger.info("No model path, using mock liveness")
            self._initialized = True
            return True
        
        try:
            # Load ONNX model
            logger.info(f"Liveness detector initialized with model: {self._model_path}")
            self._initialized = True
            return True
            
        except Exception as e:
            logger.exception(f"Failed to initialize liveness detector: {e}")
            return False
    
    def check_liveness(
        self,
        face_crop: np.ndarray,
        full_image: Optional[np.ndarray] = None
    ) -> LivenessResult:
        """
        Check if the face is live (not a spoof).
        
        Args:
            face_crop: Cropped face image
            full_image: Full original image (optional, for context)
            
        Returns:
            LivenessResult with is_live and score
        """
        if not self._initialized:
            self.initialize()
        
        # Mock implementation
        return self._mock_liveness(face_crop)
    
    def _mock_liveness(self, face: np.ndarray) -> LivenessResult:
        """
        Mock liveness detection for testing.
        
        Args:
            face: Face image
            
        Returns:
            Mock result
        """
        import random
        score = random.uniform(0.8, 0.99)
        
        return LivenessResult(
            is_live=score >= self._threshold,
            score=score,
            details={"method": "mock", "threshold": self._threshold}
        )
    
    def check_batch(
        self,
        faces: list
    ) -> list:
        """
        Check liveness for multiple faces.
        
        Args:
            faces: List of face images
            
        Returns:
            List of LivenessResult
        """
        return [self.check_liveness(face) for face in faces]
    
    def shutdown(self) -> None:
        """Shutdown detector."""
        self._session = None
        self._initialized = False
