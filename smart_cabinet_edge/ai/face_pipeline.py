"""
Face Recognition Pipeline

Complete face recognition pipeline.
"""

import logging
from typing import Optional, Tuple
from dataclasses import dataclass

import numpy as np

from ai.face_detector import FaceDetector, BoundingBox
from ai.liveness_detector import LivenessDetector, LivenessResult
from ai.face_recognizer import FaceRecognizer


logger = logging.getLogger(__name__)


@dataclass
class RecognitionResult:
    """Complete recognition result."""
    success: bool
    face_detected: bool = False
    liveness_passed: bool = False
    embedding: Optional[np.ndarray] = None
    bounding_box: Optional[BoundingBox] = None
    liveness_result: Optional[LivenessResult] = None
    similarity: Optional[float] = None
    error_message: Optional[str] = None


class FacePipeline:
    """
    Complete face recognition pipeline.
    
    Orchestrates:
    1. Face detection
    2. Liveness detection
    3. Embedding extraction
    4. Matching
    """
    
    def __init__(
        self,
        detector: Optional[FaceDetector] = None,
        liveness: Optional[LivenessDetector] = None,
        recognizer: Optional[FaceRecognizer] = None,
        similarity_threshold: float = 0.58
    ):
        """
        Initialize face pipeline.
        
        Args:
            detector: Face detector
            liveness: Liveness detector
            recognizer: Face recognizer
            similarity_threshold: Threshold for face matching
        """
        self._detector = detector or FaceDetector()
        self._liveness = liveness or LivenessDetector()
        self._recognizer = recognizer or FaceRecognizer()
        self._similarity_threshold = similarity_threshold
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize all components.
        
        Returns:
            True if all components initialized
        """
        if self._initialized:
            return True
        
        success = True
        success &= self._detector.initialize()
        success &= self._liveness.initialize()
        success &= self._recognizer.initialize()
        
        self._initialized = success
        return success
    
    def process(
        self,
        image: np.ndarray,
        reference_embedding: Optional[np.ndarray] = None
    ) -> RecognitionResult:
        """
        Process an image through the complete pipeline.
        
        Args:
            image: RGB image
            reference_embedding: Reference embedding for matching
            
        Returns:
            RecognitionResult
        """
        if not self._initialized:
            if not self.initialize():
                return RecognitionResult(
                    success=False,
                    error_message="Failed to initialize pipeline"
                )
        
        try:
            # Step 1: Detect face
            face_box = self._detector.detect_single(image)
            if face_box is None:
                return RecognitionResult(
                    success=False,
                    face_detected=False,
                    error_message="No face detected"
                )
            
            # Step 2: Crop face
            face_crop = self._crop_face(image, face_box)
            
            # Step 3: Check liveness
            liveness_result = self._liveness.check_liveness(face_crop)
            if not liveness_result.is_live:
                return RecognitionResult(
                    success=False,
                    face_detected=True,
                    liveness_passed=False,
                    bounding_box=face_box,
                    liveness_result=liveness_result,
                    error_message="Liveness check failed"
                )
            
            # Step 4: Extract embedding
            embedding = self._recognizer.extract_embedding(face_crop)
            if embedding is None:
                return RecognitionResult(
                    success=False,
                    face_detected=True,
                    liveness_passed=True,
                    bounding_box=face_box,
                    liveness_result=liveness_result,
                    error_message="Failed to extract embedding"
                )
            
            # Step 5: Match if reference provided
            similarity = None
            if reference_embedding is not None:
                similarity = self._recognizer.compare_embeddings(
                    embedding, reference_embedding
                )
                
                if similarity < self._similarity_threshold:
                    return RecognitionResult(
                        success=False,
                        face_detected=True,
                        liveness_passed=True,
                        embedding=embedding,
                        bounding_box=face_box,
                        liveness_result=liveness_result,
                        similarity=similarity,
                        error_message="Face not recognized"
                    )
            
            return RecognitionResult(
                success=True,
                face_detected=True,
                liveness_passed=True,
                embedding=embedding,
                bounding_box=face_box,
                liveness_result=liveness_result,
                similarity=similarity
            )
            
        except Exception as e:
            logger.exception(f"Pipeline error: {e}")
            return RecognitionResult(
                success=False,
                error_message=str(e)
            )
    
    def _crop_face(
        self,
        image: np.ndarray,
        box: BoundingBox,
        target_size: Tuple[int, int] = (112, 112)
    ) -> np.ndarray:
        """
        Crop face region from image.
        
        Args:
            image: Full image
            box: Face bounding box
            target_size: Output size
            
        Returns:
            Cropped face image
        """
        import cv2
        
        x1, y1, x2, y2 = box.x1, box.y1, box.x2, box.y2
        
        # Ensure bounds
        h, w = image.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        
        # Crop
        face = image[y1:y2, x1:x2]
        
        # Resize
        if face.size > 0:
            face = cv2.resize(face, target_size)
        
        return face
    
    def set_similarity_threshold(self, threshold: float) -> None:
        """Set similarity threshold."""
        self._similarity_threshold = threshold
    
    def shutdown(self) -> None:
        """Shutdown all components."""
        self._detector.shutdown()
        self._liveness.shutdown()
        self._recognizer.shutdown()
        self._initialized = False
