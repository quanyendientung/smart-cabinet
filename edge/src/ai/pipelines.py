"""
Edge Inference Pipelines

ONNX Runtime execution for lightweight AI models on edge hardware.
Supports MobileFaceNet (facial recognition) and drug verification models.
"""

import os
import logging
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from .interfaces import IFaceRecognizer, IDrugVerifier, IVideoSource
from .camera import USBCameraSource

logger = logging.getLogger(__name__)


# Model path defaults (configurable via environment)
DEFAULT_MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/opt/smart_cabinet/models"))
FACE_MODEL_PATH = DEFAULT_MODEL_DIR / "mobilefacenet.onnx"
DRUG_MODEL_PATH = DEFAULT_MODEL_DIR / "drug_net_v1.onnx"


class OnnxInferenceEngine:
    """
    ONNX Runtime inference session wrapper.
    
    Manages model loading, provider selection, and inference execution.
    Supports hardware acceleration when available (TensorRT, Coral Edge TPU, etc.).
    """
    
    def __init__(
        self,
        model_path: str,
        providers: Optional[List[str]] = None
    ):
        """
        Initialize ONNX inference session.
        
        Args:
            model_path: Path to .onnx model file
            providers: Execution providers in priority order
        """
        self.model_path = Path(model_path)
        
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        
        # Default provider priority
        if providers is None:
            providers = [
                'TensorrtExecutionProvider',  # NVIDIA GPU/TensorRT
                'CUDAExecutionProvider',      # NVIDIA GPU
                'CPUExecutionProvider',       # CPU fallback
            ]
        
        # Filter to available providers
        available = ort.get_available_providers()
        self.providers = [p for p in providers if p in available]
        
        if not self.providers:
            self.providers = ['CPUExecutionProvider']
        
        logger.info(f"ONNX: Using providers: {self.providers}")
        
        # Create inference session
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=sess_options,
            providers=self.providers
        )
        
        # Cache I/O metadata
        self.inputs = {i.name: i.shape for i in self.session.get_inputs()}
        self.outputs = {o.name: o.shape for o in self.session.get_outputs()}
        
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        
        logger.info(f"ONNX: Loaded model {self.model_path.name}")
        logger.info(f"  Input:  {self.input_name} -> {self.inputs[self.input_name]}")
        logger.info(f"  Output: {self.output_name} -> {self.outputs[self.output_name]}")
    
    def infer(self, input_tensor: np.ndarray) -> np.ndarray:
        """
        Execute inference on input tensor.
        
        Args:
            input_tensor: Preprocessed model input (NCHW format)
            
        Returns:
            Model output tensor
        """
        return self.session.run([self.output_name], {self.input_name: input_tensor})[0]
    
    def get_input_shape(self) -> Tuple[int, ...]:
        """Get model input dimensions."""
        return tuple(self.inputs[self.input_name])
    
    def get_output_shape(self) -> Tuple[int, ...]:
        """Get model output dimensions."""
        return tuple(self.outputs[self.output_name])


class OnnxFaceRecognizer(IFaceRecognizer):
    """
    MobileFaceNet-based facial recognition for biometric authentication.
    
    Extracts normalized 128-D or 512-D feature vectors for
    cosine similarity comparison against enrolled face templates.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        detection_threshold: float = 0.7
    ):
        """
        Initialize face recognizer.
        
        Args:
            model_path: Path to MobileFaceNet ONNX model
            detection_threshold: Face detection confidence threshold
        """
        if model_path is None:
            model_path = str(FACE_MODEL_PATH)
        
        try:
            self.engine = OnnxInferenceEngine(model_path)
        except FileNotFoundError:
            logger.warning(f"Face model not found at {model_path}, using mock mode")
            self.engine = None
        
        self.detection_threshold = detection_threshold
        self.input_size = (112, 112)  # MobileFaceNet standard input
        self.embedding_size = 128  # Default embedding dimension
        
        # Initialize face detection cascade
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        
        logger.info("Face Recognizer: Initialized")
    
    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocess frame for MobileFaceNet inference.
        
        Transforms input to model-expected format (NCHW, normalized [-1, 1]).
        """
        # Resize to model input size
        resized = cv2.resize(frame, self.input_size)
        
        # BGR to RGB conversion
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        
        # HWC to CHW format
        img = np.transpose(rgb, (2, 0, 1))
        
        # Add batch dimension
        img = np.expand_dims(img, axis=0).astype(np.float32)
        
        # Normalize to [-1, 1]
        img = (img - 127.5) / 127.5
        
        return img
    
    def _detect_face(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Detect and crop face region from frame.
        
        Uses Haar cascade for lightweight face detection.
        """
        # Convert to grayscale for detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.face_cascade.detectMultiScale3(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
            outputRejectLevels=True
        )
        
        rects, _, levels = faces
        
        if len(rects) == 0:
            return None
        
        # Find highest confidence detection
        max_idx = np.argmax(levels) if len(levels) > 0 else 0
        
        x, y, w, h = rects[max_idx]
        
        # Add padding around face
        pad = int(max(w, h) * 0.2)
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(frame.shape[1], x + w + pad)
        y2 = min(frame.shape[0], y + h + pad)
        
        face = frame[y1:y2, x1:x2]
        
        return face if face.size > 0 else None
    
    def extract_biometric_vector(self, frame: np.ndarray) -> Optional[List[float]]:
        """
        Extract facial feature vector from frame.
        
        Args:
            frame: BGR image from camera
            
        Returns:
            L2-normalized feature vector or None on failure
        """
        if self.engine is None:
            logger.warning("Face Recognizer: Mock mode - returning zero vector")
            return [0.0] * self.embedding_size
        
        try:
            # Detect and crop face
            face = self._detect_face(frame)
            
            if face is None:
                logger.debug("Face Recognizer: No face detected")
                return None
            
            # Preprocess for model
            tensor = self._preprocess(face)
            
            # Run inference
            embeddings = self.engine.infer(tensor)
            
            # L2 normalize for cosine similarity
            vector = embeddings[0].astype(np.float32)
            norm = np.linalg.norm(vector)
            
            if norm < 1e-10:
                return None
            
            normalized = (vector / norm).tolist()
            
            return normalized
            
        except Exception as e:
            logger.error(f"Biometric extraction failed: {e}")
            return None
    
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
            Cosine similarity in range [-1.0, 1.0]
        """
        v1 = np.array(vector1, dtype=np.float32)
        v2 = np.array(vector2, dtype=np.float32)
        
        dot_product = np.dot(v1, v2)
        
        return float(dot_product)
    
    def verify_identity(
        self,
        frame: np.ndarray,
        enrolled_template: List[float],
        threshold: float = 0.5
    ) -> Tuple[bool, float]:
        """
        Verify user identity by comparing captured face to enrolled template.
        
        Args:
            frame: Camera frame
            enrolled_template: Stored face template
            threshold: Match threshold (default 0.5 for cosine similarity)
            
        Returns:
            Tuple of (is_verified, similarity_score)
        """
        captured = self.extract_biometric_vector(frame)
        
        if captured is None:
            return False, 0.0
        
        similarity = self.compare_vectors(captured, enrolled_template)
        is_match = similarity >= threshold
        
        logger.info(f"Face Recognizer: Match score={similarity:.3f}, Verified={is_match}")
        
        return is_match, similarity


class OnnxDrugVerifier(IDrugVerifier):
    """
    Drug verification via image classification.
    
    Classifies medication images against known drug classes
    using a quantized MobileNet-style classifier.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        threshold: float = 0.85
    ):
        """
        Initialize drug verifier.
        
        Args:
            model_path: Path to drug classification ONNX model
            threshold: Minimum confidence for positive classification
        """
        if model_path is None:
            model_path = str(DRUG_MODEL_PATH)
        
        try:
            self.engine = OnnxInferenceEngine(model_path)
        except FileNotFoundError:
            logger.warning(f"Drug model not found at {model_path}, using mock mode")
            self.engine = None
        
        self.threshold = threshold
        self.input_size = (224, 224)  # Standard image classification input
        
        # Drug class mapping (configurable)
        self.class_map: Dict[int, str] = {
            0: "OXYCODONE5",
            1: "MORPHINE10", 
            2: "FENTANYL_PATCH",
            3: "HYDROMORPHONE2",
            4: "PLACEBO",
        }
        
        logger.info(f"Drug Verifier: Initialized with {len(self.class_map)} classes")
    
    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocess frame for drug classification.
        
        Normalizes to [0, 1] range.
        """
        # Resize to model input
        resized = cv2.resize(frame, self.input_size)
        
        # BGR to RGB
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        
        # Normalize to [0, 1]
        img = rgb.astype(np.float32) / 255.0
        
        # HWC to CHW
        img = np.transpose(img, (2, 0, 1))
        
        # Add batch dimension
        return np.expand_dims(img, axis=0)
    
    def _softmax(self, logits: np.ndarray) -> np.ndarray:
        """
        Compute softmax probabilities.
        
        Numerically stable implementation.
        """
        exp_logits = np.exp(logits - np.max(logits, axis=-1, keepdims=True))
        return exp_logits / np.sum(exp_logits, axis=-1, keepdims=True)
    
    def detect_medication(self, frame: np.ndarray) -> Tuple[Optional[str], float]:
        """
        Detect and classify medication in frame.
        
        Args:
            frame: BGR camera frame
            
        Returns:
            Tuple of (detected_drug_id, confidence)
        """
        if self.engine is None:
            logger.warning("Drug Verifier: Mock mode - returning PLACEBO")
            return "PLACEBO", 0.95
        
        try:
            tensor = self._preprocess(frame)
            logits = self.engine.infer(tensor)[0]
            
            # Compute probabilities
            probs = self._softmax(logits)
            
            # Get highest confidence prediction
            class_id = int(np.argmax(probs))
            confidence = float(probs[class_id])
            
            drug_id = self.class_map.get(class_id, "UNKNOWN")
            
            logger.info(f"Drug Verifier: Detected {drug_id} @ {confidence*100:.1f}%")
            
            return drug_id, confidence
            
        except Exception as e:
            logger.error(f"Drug detection failed: {e}")
            return None, 0.0
    
    def verify_medication(
        self, 
        frame: np.ndarray, 
        expected_drug_id: str
    ) -> Tuple[bool, float]:
        """
        Verify dispensed medication matches expected drug.
        
        Args:
            frame: Camera frame of dispensed medication
            expected_drug_id: Expected drug identifier
            
        Returns:
            Tuple of (is_match, confidence)
        """
        detected_id, confidence = self.detect_medication(frame)
        
        if detected_id is None:
            return False, 0.0
        
        is_match = (detected_id == expected_drug_id) and (confidence >= self.threshold)
        
        logger.info(
            f"Drug Verifier: Expected={expected_drug_id}, "
            f"Detected={detected_id}, Match={is_match}"
        )
        
        return is_match, confidence
