"""Tests for Inventory Verification Pipeline."""

import pytest
import numpy as np
from unittest.mock import MagicMock, AsyncMock

from src.ai.inventory_verifier import (
    InventoryVerificationPipeline,
    InventoryVerificationResult,
    InventoryDiscrepancy,
    PillDetector,
)


class TestPillDetector:
    """Tests for PillDetector (mock and real modes)."""

    def test_mock_mode_returns_count(self):
        """Mock detector should return a count near the base value."""
        detector = PillDetector(mock_mode=True, mock_base_count=10, mock_variance=0.1)
        count, conf = detector.detect_and_count(np.zeros((480, 640, 3), dtype=np.uint8))
        assert 7 <= count <= 13  # within ±30% of 10
        assert 0.0 <= conf <= 1.0

    def test_unknown_model_path_falls_back_to_mock(self):
        """Unknown model path should silently fall back to mock mode."""
        detector = PillDetector(
            model_path="/nonexistent/model.onnx",
            mock_mode=False,
        )
        count, conf = detector.detect_and_count(np.zeros((480, 640, 3), dtype=np.uint8))
        assert isinstance(count, int)
        assert isinstance(conf, float)


class TestInventoryVerificationPipeline:
    """Tests for the end-to-end inventory verification pipeline."""

    @pytest.fixture
    def mock_camera(self):
        """Camera that returns a valid frame."""
        cam = MagicMock()
        cam.capture_frame = MagicMock(return_value=np.zeros((480, 640, 3), dtype=np.uint8))
        return cam

    @pytest.fixture
    def detector(self):
        """PillDetector in mock mode with known count."""
        return PillDetector(mock_mode=True, mock_base_count=10, mock_variance=0.01)

    @pytest.mark.asyncio
    async def test_verify_bin_matching_count(self, mock_camera, detector):
        """When detected count matches expected, result should be verified."""
        pipeline = InventoryVerificationPipeline(
            camera=mock_camera,
            pill_detector=detector,
            default_tolerance=2,
        )
        result = await pipeline.verify_bin(
            bin_id="A1",
            medication_id="med-123",
            expected_count=10,
            num_captures=1,
        )
        assert result.bin_id == "A1"
        assert result.is_verified is True
        assert result.discrepancy == result.detected_count - 10

    @pytest.mark.asyncio
    async def test_verify_bin_discrepancy_queued(self, mock_camera):
        """Discrepancy should be queued in pending_discrepancies."""
        # Mock detector that always reports 5 pills
        bad_detector = MagicMock()
        bad_detector.detect_and_count = MagicMock(return_value=(5, 0.9))

        pipeline = InventoryVerificationPipeline(
            camera=mock_camera,
            pill_detector=bad_detector,
            default_tolerance=2,
        )
        result = await pipeline.verify_bin(
            bin_id="B2",
            medication_id="med-456",
            expected_count=10,
            num_captures=1,
        )
        assert result.is_verified is False
        assert result.discrepancy == -5

        discrepancies = pipeline.get_pending_discrepancies()
        assert len(discrepancies) == 1
        assert discrepancies[0].bin_id == "B2"
        assert discrepancies[0].discrepancy == -5

    @pytest.mark.asyncio
    async def test_verify_bin_no_frames_returns_failure(self):
        """Camera returning None should produce a failure result."""
        empty_camera = MagicMock()
        empty_camera.capture_frame = MagicMock(return_value=None)

        pipeline = InventoryVerificationPipeline(
            camera=empty_camera,
            pill_detector=PillDetector(mock_mode=True),
            default_tolerance=2,
        )
        result = await pipeline.verify_bin(
            bin_id="C3",
            medication_id="med-789",
            expected_count=5,
            num_captures=3,
        )
        assert result.is_verified is False
        assert result.detected_count == 0
        assert "No camera frames captured" in (result.notes or "")

    @pytest.mark.asyncio
    async def test_verify_bin_uses_median_across_captures(self, mock_camera):
        """Median count across multiple captures should be used."""
        # Mock detector: return 3 different counts → median should be 10
        mock_detector = MagicMock()
        mock_detector.detect_and_count = MagicMock(side_effect=[
            (5, 0.9),
            (10, 0.9),
            (15, 0.9),
        ])

        pipeline = InventoryVerificationPipeline(
            camera=mock_camera,
            pill_detector=mock_detector,
            default_tolerance=2,
        )
        result = await pipeline.verify_bin(
            bin_id="D4",
            medication_id="med-abc",
            expected_count=10,
            num_captures=3,
        )
        assert result.detected_count == 10
        assert result.is_verified is True

    def test_mark_reported_removes_from_pending(self):
        """Marking discrepancies as reported should remove them from pending."""
        disc1 = InventoryDiscrepancy("A1", "m1", 10, 5, -5, "minor")
        disc2 = InventoryDiscrepancy("B2", "m2", 10, 3, -7, "moderate")

        pipeline = InventoryVerificationPipeline.__new__(InventoryVerificationPipeline)
        pipeline._pending_discrepancies = [disc1, disc2]

        pipeline.mark_reported([disc1])
        assert len(pipeline._pending_discrepancies) == 1
        assert pipeline._pending_discrepancies[0].bin_id == "B2"

    def test_discrepancy_classification_critical(self):
        """Large discrepancies should be classified as critical."""
        pipeline = InventoryVerificationPipeline.__new__(InventoryVerificationPipeline)

        severity = pipeline._classify_discrepancy(discrepancy=-15, expected=20)
        assert severity == "critical"

        severity = pipeline._classify_discrepancy(discrepancy=10, expected=15)
        assert severity == "critical"

    def test_discrepancy_classification_moderate(self):
        """Moderate discrepancies should be classified as moderate."""
        pipeline = InventoryVerificationPipeline.__new__(InventoryVerificationPipeline)

        severity = pipeline._classify_discrepancy(discrepancy=-5, expected=20)
        assert severity == "moderate"

        severity = pipeline._classify_discrepancy(discrepancy=3, expected=15)
        assert severity == "moderate"

    def test_discrepancy_classification_minor(self):
        """Small discrepancies should be classified as minor."""
        pipeline = InventoryVerificationPipeline.__new__(InventoryVerificationPipeline)

        severity = pipeline._classify_discrepancy(discrepancy=-2, expected=20)
        assert severity == "minor"
