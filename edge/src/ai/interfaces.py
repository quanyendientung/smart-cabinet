"""
AI Interface Definitions

Abstract base classes for edge AI inference pipelines.
Enforces Dependency Inversion Principle for testability and modularity.
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Optional
import numpy as np


class IFaceRecognizer(ABC):
    """
    Interface for facial recognition/biometric extraction.
    
    Implementations should extract normalized feature vectors
    suitable for cosine similarity comparison.
    """
    
    @abstractmethod
    def extract_biometric_vector(self, frame: np.ndarray) -> Optional[List[float]]:
        """
        Detects the primary face in the frame and extracts a normalized
        N-dimensional feature vector for cryptographic verification.
        
        Args:
            frame: BGR image from camera (HWC format)
            
        Returns:
            Normalized feature vector (128-D or 512-D) or None if detection fails
        """
        pass
    
    @abstractmethod
    def compare_vectors(
        self, 
        vector1: List[float], 
        vector2: List[float]
    ) -> float:
        """
        Compute cosine similarity between two feature vectors.
        
        Args:
            vector1: First feature vector
            vector2: Second feature vector
            
        Returns:
            Cosine similarity score [-1.0 to 1.0]
        """
        pass


class IDrugVerifier(ABC):
    """
    Interface for medication verification via computer vision.
    
    Implementations analyze physical medication (pill/vial) in the
    camera field of view to verify dispensing accuracy.
    """
    
    @abstractmethod
    def verify_medication(
        self, 
        frame: np.ndarray, 
        expected_drug_id: str
    ) -> Tuple[bool, float]:
        """
        Analyzes the physical medication in the camera field of view.
        
        Args:
            frame: BGR image from camera
            expected_drug_id: Expected medication identifier (e.g., "OXYCODONE5")
            
        Returns:
            Tuple of (is_match: bool, confidence: float in [0.0, 1.0])
        """
        pass
    
    @abstractmethod
    def detect_medication(
        self, 
        frame: np.ndarray
    ) -> Tuple[Optional[str], float]:
        """
        Detects and classifies any medication in the frame.
        
        Returns:
            Tuple of (detected_drug_id, confidence)
        """
        pass


class IVideoSource(ABC):
    """
    Interface for video capture sources.
    
    Abstracts camera hardware for testability.
    """
    
    @abstractmethod
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        Captures a single frame from the video source.
        
        Returns:
            BGR image array (HWC format) or None on failure
        """
        pass
    
    @abstractmethod
    def is_active(self) -> bool:
        """Check if video source is operational."""
        pass
    
    @abstractmethod
    def release(self) -> None:
        """Release hardware resources."""
        pass


class IInferenceEngine(ABC):
    """
    Interface for ONNX Runtime inference sessions.
    
    Abstracts the model execution layer.
    """
    
    @abstractmethod
    def infer(self, input_tensor: np.ndarray) -> np.ndarray:
        """
        Execute inference on input tensor.
        
        Args:
            input_tensor: Preprocessed model input (NCHW format)
            
        Returns:
            Model output tensor
        """
        pass
    
    @abstractmethod
    def get_input_shape(self) -> Tuple[int, ...]:
        """Get model input dimensions."""
        pass
    
    @abstractmethod
    def get_output_names(self) -> List[str]:
        """Get model output tensor names."""
        pass
