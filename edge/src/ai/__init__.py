"""
Edge AI Module

Computer vision and inference pipelines for the Smart Cabinet edge controller.
Utilizes ONNX Runtime for hardware-accelerated AI inference.
"""

from .interfaces import IFaceRecognizer, IDrugVerifier, IVideoSource
from .camera import USBCameraSource
from .pipelines import OnnxFaceRecognizer, OnnxDrugVerifier

__all__ = [
    "IFaceRecognizer",
    "IDrugVerifier",
    "IVideoSource",
    "USBCameraSource",
    "OnnxFaceRecognizer",
    "OnnxDrugVerifier",
]
