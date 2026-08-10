"""
AI Inventory Verification Pipeline

Counts medication units in cabinet bins by analyzing camera images, then compares
the counted quantity against the expected inventory from the backend.

This enables scheduled or on-demand stock verification without physical counts.

Model Architecture
-----------------
Uses a YOLO/SSD object detection model to detect and count individual pills
or pill groups within a designated bin region of interest (ROI). In mock mode,
returns simulated counts with configurable accuracy for development/testing.

Workflow
--------
1. Identify bin ROI from cabinet layout metadata
2. Capture image of bin from overhead camera
3. Run pill detection inference (pill detector ONNX model)
4. Cluster detections to estimate unit count
5. Compare against expected count from inventory service
6. Report discrepancies above threshold to backend
"""

import asyncio
import logging
import time
from dataclasses import dataclass

import cv2
import numpy as np

logger = logging.getLogger("edge.ai.inventory")


@dataclass
class InventoryVerificationResult:
    """Result of an AI-assisted inventory verification."""

    bin_id: str
    medication_id: str
    expected_count: int
    detected_count: int
    confidence: float
    discrepancy: int  # detected_count - expected_count
    discrepancy_pct: float
    is_verified: bool  # True if |discrepancy| <= tolerance
    tolerance: int
    timestamp: float
    image_captured: bool = False
    processing_time_ms: float = 0.0
    notes: str | None = None


@dataclass
class InventoryDiscrepancy:
    """A stock discrepancy detected during verification."""

    bin_id: str
    medication_id: str
    expected: int
    actual: int
    discrepancy: int
    severity: str  # "minor", "moderate", "critical"
    reported: bool = False


class PillDetector:
    """
    Pill detection via image segmentation/counting.

    In production: runs an ONNX object-detection or instance-segmentation model
    (e.g., YOLOv8-pill or RetinaNet trained on pharmacy imagery).

    In mock mode: returns simulated counts with configurable variance for
    development without a trained model.
    """

    def __init__(
        self,
        model_path: str | None = None,
        confidence_threshold: float = 0.5,
        mock_mode: bool = False,
        mock_base_count: int = 10,
        mock_variance: float = 0.05,
    ):
        """
        Args:
            model_path: Path to ONNX pill detection model.
            confidence_threshold: Minimum detection confidence to count a pill.
            mock_mode: If True, skip model loading and return simulated counts.
            mock_base_count: Base count for mock mode.
            mock_variance: Fractional variance in mock counts (e.g., 0.05 = ±5%).
        """
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.mock_mode = mock_mode
        self.mock_base_count = mock_base_count
        self.mock_variance = mock_variance

        self._session = None
        self._input_name: str | None = None
        self._output_names: list[str] = []

        if not mock_mode and model_path:
            self._load_model(model_path)

    def _load_model(self, model_path: str) -> None:
        """Load ONNX inference session."""
        try:
            import onnxruntime as ort

            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

            self._session = ort.InferenceSession(
                model_path,
                sess_options=sess_options,
                providers=["CPUExecutionProvider"],
            )

            self._input_name = self._session.get_inputs()[0].name
            self._output_names = [o.name for o in self._session.get_outputs()]

            logger.info(f"PillDetector: Loaded model from {model_path}")

        except FileNotFoundError:
            logger.warning(
                f"PillDetector: Model not found at {model_path}, falling back to mock mode"
            )
            self.mock_mode = True
        except Exception as e:
            logger.warning(f"PillDetector: Model load failed ({e}), falling back to mock mode")
            self.mock_mode = True

    def _preprocess(self, frame: np.ndarray, target_size: tuple[int, int] = (416, 416)) -> np.ndarray:
        """Preprocess image for detection model."""
        resized = cv2.resize(frame, target_size)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        normalized = rgb.astype(np.float32) / 255.0
        batched = np.expand_dims(np.transpose(normalized, (2, 0, 1)), axis=0)
        return batched

    def detect_and_count(self, frame: np.ndarray) -> tuple[int, float]:
        """
        Detect pills in a frame and return the estimated count.

        Args:
            frame: BGR image of the bin area.

        Returns:
            Tuple of (estimated_count, average_confidence).
        """
        if self.mock_mode:
            return self._mock_count()

        try:
            tensor = self._preprocess(frame)
            outputs = self._session.run(self._output_names, {self._input_name: tensor})

            # Generic detection post-processing:
            # Model output format: [batch, num_detections, 6]
            # Each detection: [x1, y1, x2, y2, confidence, class_id]
            detections = outputs[0]  # Shape: (1, N, 6)

            count = 0
            confidences = []
            for det in detections[0]:
                conf = float(det[4])
                if conf >= self.confidence_threshold:
                    count += 1
                    confidences.append(conf)

            avg_conf = float(np.mean(confidences)) if confidences else 0.0
            logger.info(f"PillDetector: Detected {count} pills (avg conf={avg_conf:.2f})")
            return count, avg_conf

        except Exception as e:
            logger.error(f"PillDetector: Detection failed ({e}), returning 0")
            return 0, 0.0

    def _mock_count(self) -> tuple[int, float]:
        """Return a simulated pill count with small random variance."""
        import random

        variance = self.mock_base_count * self.mock_variance
        count = max(0, int(self.mock_base_count + random.uniform(-variance, variance)))
        confidence = random.uniform(0.88, 0.98)
        logger.debug(f"PillDetector (mock): {count} pills @ {confidence:.2f}")
        return count, confidence


class InventoryVerificationPipeline:
    """
    End-to-end inventory verification using camera + AI pill detection.

    Orchestrates image capture, pill counting, and discrepancy reporting
    for scheduled or on-demand stock verification workflows.
    """

    def __init__(
        self,
        camera,
        pill_detector: PillDetector | None = None,
        default_tolerance: int = 2,
    ):
        """
        Args:
            camera: IVideoSource-compliant camera instance.
            pill_detector: PillDetector instance. Created in mock mode if None.
            default_tolerance: Default acceptable count discrepancy (units).
        """
        self.camera = camera
        self.pill_detector = pill_detector or PillDetector(mock_mode=True)
        self.default_tolerance = default_tolerance

        self._last_verification: InventoryVerificationResult | None = None
        self._pending_discrepancies: list[InventoryDiscrepancy] = []

    async def verify_bin(
        self,
        bin_id: str,
        medication_id: str,
        expected_count: int,
        tolerance: int | None = None,
        num_captures: int = 3,
    ) -> InventoryVerificationResult:
        """
        Verify the medication count in a specific bin.

        Takes multiple captures and uses the median count to reduce noise.
        Records results and queues discrepancies for backend reporting.

        Args:
            bin_id: Cabinet bin identifier (e.g., "A1").
            medication_id: Medication UUID or drug code.
            expected_count: Expected pill count from inventory.
            tolerance: Acceptable discrepancy in units. Defaults to self.default_tolerance.
            num_captures: Number of image captures to average (reduces noise).

        Returns:
            InventoryVerificationResult with count comparison.
        """
        tolerance = tolerance if tolerance is not None else self.default_tolerance
        start_time = time.time()

        # Capture multiple frames for robustness
        captures = []
        for _ in range(num_captures):
            frame = await self._capture_frame()
            if frame is not None:
                captures.append(frame)
            await asyncio.sleep(0.5)

        if not captures:
            result = InventoryVerificationResult(
                bin_id=bin_id,
                medication_id=medication_id,
                expected_count=expected_count,
                detected_count=0,
                confidence=0.0,
                discrepancy=-expected_count,
                discrepancy_pct=-100.0,
                is_verified=False,
                tolerance=tolerance,
                timestamp=time.time(),
                image_captured=False,
                processing_time_ms=(time.time() - start_time) * 1000,
                notes="No camera frames captured",
            )
            self._record_result(result)
            return result

        # Run detection on each capture, take median
        counts = []
        confidences = []
        for frame in captures:
            count, conf = self.pill_detector.detect_and_count(frame)
            counts.append(count)
            confidences.append(conf)

        # Use median to reduce outlier captures
        import statistics

        detected_count = int(statistics.median(counts))
        confidence = float(statistics.mean(confidences))

        discrepancy = detected_count - expected_count
        discrepancy_pct = (
            (discrepancy / expected_count * 100.0) if expected_count > 0 else 0.0
        )
        is_verified = abs(discrepancy) <= tolerance

        notes = None
        if not is_verified:
            if abs(discrepancy) > tolerance * 3:
                notes = f"CRITICAL: Unexpected count deviation of {discrepancy} units"
            elif discrepancy > 0:
                notes = f"Stock may be overcounted (+{discrepancy} units) or incorrect placement"
            else:
                notes = f"Potential stock shortage: {abs(discrepancy)} units missing"

        result = InventoryVerificationResult(
            bin_id=bin_id,
            medication_id=medication_id,
            expected_count=expected_count,
            detected_count=detected_count,
            confidence=confidence,
            discrepancy=discrepancy,
            discrepancy_pct=discrepancy_pct,
            is_verified=is_verified,
            tolerance=tolerance,
            timestamp=time.time(),
            image_captured=True,
            processing_time_ms=(time.time() - start_time) * 1000,
            notes=notes,
        )

        self._record_result(result)
        logger.info(
            f"InventoryVerify: bin={bin_id} expected={expected_count} "
            f"detected={detected_count} verified={is_verified} "
            f"confidence={confidence:.2f}"
        )

        return result

    async def _capture_frame(self) -> np.ndarray | None:
        """Capture a single frame from the camera in a thread pool."""
        def _capture():
            if hasattr(self.camera, "capture_frame"):
                return self.camera.capture_frame()
            return None

        try:
            return await asyncio.to_thread(_capture)
        except Exception as e:
            logger.error(f"InventoryVerify: Frame capture failed ({e})")
            return None

    def _record_result(self, result: InventoryVerificationResult) -> None:
        """Store result and queue discrepancies."""
        self._last_verification = result

        if not result.is_verified:
            severity = self._classify_discrepancy(result.discrepancy, result.expected_count)
            discrepancy = InventoryDiscrepancy(
                bin_id=result.bin_id,
                medication_id=result.medication_id,
                expected=result.expected_count,
                actual=result.detected_count,
                discrepancy=result.discrepancy,
                severity=severity,
            )
            self._pending_discrepancies.append(discrepancy)
            logger.warning(
                f"Discrepancy detected: bin={result.bin_id} "
                f"expected={result.expected_count} actual={result.detected_count} "
                f"severity={severity}"
            )

    def _classify_discrepancy(self, discrepancy: int, expected: int) -> str:
        """Classify discrepancy severity."""
        if expected == 0:
            return "critical"
        pct = abs(discrepancy) / expected
        if pct >= 0.5 or abs(discrepancy) >= 10:
            return "critical"
        if pct >= 0.2 or abs(discrepancy) >= 3:
            return "moderate"
        return "minor"

    def get_pending_discrepancies(self) -> list[InventoryDiscrepancy]:
        """Return all un-reported discrepancies."""
        return [d for d in self._pending_discrepancies if not d.reported]

    def mark_reported(self, discrepancies: list[InventoryDiscrepancy]) -> None:
        """Mark discrepancies as reported to the backend."""
        reported_ids = {d.bin_id for d in discrepancies}
        for d in self._pending_discrepancies:
            if d.bin_id in reported_ids:
                d.reported = True
        self._pending_discrepancies = [d for d in self._pending_discrepancies if not d.reported]

    @property
    def last_verification(self) -> InventoryVerificationResult | None:
        return self._last_verification
