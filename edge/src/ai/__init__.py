"""
Edge AI Module

Computer vision and inference pipelines for the Smart Cabinet edge controller.
Utilizes ONNX Runtime for hardware-accelerated AI inference.
"""

from .camera import USBCameraSource
from .interfaces import IDrugVerifier, IFaceRecognizer, IVideoSource
from .inventory_verifier import (
    InventoryDiscrepancy,
    InventoryVerificationPipeline,
    InventoryVerificationResult,
    PillDetector,
)
from .pipelines import OnnxDrugVerifier, OnnxFaceRecognizer

__all__ = [
    "IDrugVerifier",
    "IFaceRecognizer",
    "IVideoSource",
    "InventoryDiscrepancy",
    "InventoryVerificationPipeline",
    "InventoryVerificationResult",
    "OnnxDrugVerifier",
    "OnnxFaceRecognizer",
    "PillDetector",
    "USBCameraSource",
]
