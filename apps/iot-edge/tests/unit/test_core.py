from __future__ import annotations

import hashlib
import hmac
from unittest.mock import MagicMock

import pytest

from src.ingestion.hmac_validator import HMACValidator


class TestHMACValidator:
    def test_valid_signature(self):
        shared_key = b"test-secret-key"
        validator = HMACValidator(redis_client=self._mock_redis_with_key(shared_key))
        payload = {"device_id": "DEV-001", "value": 23.5, "hmac_signature": ""}
        fields_for_sig = {k: v for k, v in payload.items() if k != "hmac_signature"}
        canonical = validator._canonicalize(fields_for_sig)
        signature = hmac.new(shared_key, canonical.encode(), hashlib.sha256).hexdigest()
        payload["hmac_signature"] = signature
        valid, reason = validator.validate(payload)
        assert valid is True
        assert reason == "OK"

    def test_invalid_signature(self):
        shared_key = b"test-secret-key"
        validator = HMACValidator(redis_client=self._mock_redis_with_key(shared_key))
        valid, reason = validator.validate({"device_id": "DEV-001", "value": 23.5, "hmac_signature": "badsignature"})
        assert valid is False
        assert reason == "HMAC_MISMATCH"

    def test_missing_device_key(self):
        redis_mock = MagicMock()
        redis_mock.get.return_value = None
        validator = HMACValidator(redis_client=redis_mock)
        valid, reason = validator.validate({"device_id": "DEV-UNKNOWN", "hmac_signature": "sig"})
        assert valid is False
        assert reason == "UNKNOWN_DEVICE"

    def test_empty_signature(self):
        shared_key = b"test-secret-key"
        validator = HMACValidator(redis_client=self._mock_redis_with_key(shared_key))
        valid, reason = validator.validate({"device_id": "DEV-001", "hmac_signature": ""})
        assert valid is False
        assert reason == "MISSING_HMAC_SIGNATURE"

    def test_missing_device_id(self):
        shared_key = b"test-secret-key"
        validator = HMACValidator(redis_client=self._mock_redis_with_key(shared_key))
        valid, reason = validator.validate({"hmac_signature": "somesig"})
        assert valid is False
        assert reason == "MISSING_DEVICE_ID"

    def _mock_redis_with_key(self, key: bytes) -> MagicMock:
        r = MagicMock()
        r.get.return_value = key
        return r


class TestCommandBuilder:
    def test_command_creation(self):
        from src.actuator.command_builder import Command, CommandSource, CommandType

        cmd = Command(
            actuator_id="act-mai-r101",
            building_id="BLD-MAIN",
            room_id="R101",
            command_type=CommandType.HVAC_SETPOINT,
            value=22.0,
            unit="celsius",
            confidence=0.9,
            source=CommandSource.ML_PREDICTION,
        )
        assert cmd.command_id
        assert cmd.value == 22.0
        assert cmd.source == CommandSource.ML_PREDICTION

    def test_command_id_is_uuid(self):
        from src.actuator.command_builder import Command, CommandSource, CommandType

        cmd = Command(
            actuator_id="act-mai-r101",
            building_id="BLD-MAIN",
            room_id="R101",
            command_type=CommandType.HVAC_SETPOINT,
            value=22.0,
            unit="celsius",
            confidence=0.9,
            source=CommandSource.ML_PREDICTION,
        )
        parts = cmd.command_id.split("-")
        assert len(parts) >= 4

    def test_checksum_computation(self):
        from src.actuator.command_builder import Command, CommandSource, CommandType

        cmd = Command(
            actuator_id="act-mai-r101",
            building_id="BLD-MAIN",
            room_id="R101",
            command_type=CommandType.HVAC_SETPOINT,
            value=22.0,
            unit="celsius",
            confidence=0.9,
            source=CommandSource.ML_PREDICTION,
        )
        checksum = cmd.compute_checksum(b"shared-key")
        assert len(checksum) == 64


class TestDebounceEngine:
    def test_allow_when_no_previous(self, mock_redis):
        from src.actuator.debounce_engine import DebounceEngine

        mock_redis.get.return_value = None
        engine = DebounceEngine(redis_client=mock_redis)
        allowed, reason = engine.should_allow("act-001", "hvac_setpoint")
        assert allowed is True
        assert reason == "OK"

    def test_reject_within_cooldown(self, mock_redis):
        from datetime import datetime, timezone

        from src.actuator.debounce_engine import DebounceEngine

        recent_ts = datetime.now(timezone.utc).isoformat().encode()
        mock_redis.get.side_effect = lambda key: recent_ts if "debounce:" in key else None
        engine = DebounceEngine(redis_client=mock_redis)
        allowed, reason = engine.should_allow("act-001", "hvac_setpoint")
        assert allowed is False
        assert "COOLDOWN" in reason


class TestSafetyValidator:
    def test_valid_command_passes(self, mock_redis, sample_command):
        from src.actuator.safety_validator import SafetyValidator

        mock_redis.hget.return_value = b"22.0"
        validator = SafetyValidator(redis_client=mock_redis)
        result = validator.validate(sample_command)
        assert result.reject is False

    def test_hard_limit_violation(self, mock_redis):
        import pydantic

        from src.actuator.command_builder import Command, CommandSource, CommandType
        from src.actuator.safety_validator import SafetyValidator

        with pytest.raises(pydantic.ValidationError):
            Command(
                actuator_id="act-mai-r101",
                building_id="BLD-MAIN",
                room_id="R101",
                command_type=CommandType.HVAC_SETPOINT,
                value=35.0,
                unit="celsius",
                confidence=0.9,
                source=CommandSource.ML_PREDICTION,
            )

        with pytest.raises(pydantic.ValidationError):
            Command(
                actuator_id="act-mai-r101",
                building_id="BLD-MAIN",
                room_id="R101",
                command_type=CommandType.LIGHT_DIMMING,
                value=5.0,
                unit="percent",
                confidence=0.9,
                source=CommandSource.ML_PREDICTION,
            )

        mock_redis.hget.return_value = b"16.0"
        cmd = Command(
            actuator_id="act-mai-r101",
            building_id="BLD-MAIN",
            room_id="R101",
            command_type=CommandType.HVAC_SETPOINT,
            value=29.0,
            unit="celsius",
            confidence=0.9,
            source=CommandSource.ML_PREDICTION,
        )
        validator = SafetyValidator(redis_client=mock_redis)
        result = validator.validate(cmd)
        assert result.reject is True
        assert "DELTA_TOO_LARGE" in result.reason

    def test_low_confidence_rejected(self, mock_redis):
        from src.actuator.command_builder import Command, CommandSource, CommandType
        from src.actuator.safety_validator import SafetyValidator

        cmd = Command(
            actuator_id="act-mai-r101",
            building_id="BLD-MAIN",
            room_id="R101",
            command_type=CommandType.HVAC_SETPOINT,
            value=22.0,
            unit="celsius",
            confidence=0.3,
            source=CommandSource.ML_PREDICTION,
        )
        validator = SafetyValidator(redis_client=mock_redis)
        result = validator.validate(cmd)
        assert result.reject is True
        assert "LOW_CONFIDENCE" in result.reason


class TestHysteresisBandController:
    def test_turns_on_at_upper_threshold(self):
        from src.actuator.state_manager import HysteresisBandController

        ctrl = HysteresisBandController(upper_threshold=26.0, lower_threshold=23.0, initial_state="OFF")
        assert ctrl.evaluate(26.0) == "ON"

    def test_stays_on_within_band(self):
        from src.actuator.state_manager import HysteresisBandController

        ctrl = HysteresisBandController(upper_threshold=26.0, lower_threshold=23.0, initial_state="ON")
        assert ctrl.evaluate(24.0) == "ON"

    def test_turns_off_at_lower_threshold(self):
        from src.actuator.state_manager import HysteresisBandController

        ctrl = HysteresisBandController(upper_threshold=26.0, lower_threshold=23.0, initial_state="ON")
        assert ctrl.evaluate(23.0) == "OFF"

    def test_band_width(self):
        from src.actuator.state_manager import HysteresisBandController

        ctrl = HysteresisBandController(upper_threshold=26.0, lower_threshold=23.0)
        assert ctrl.band_width() == 3.0


class TestByteTracker:
    def test_new_detection_creates_track(self):
        from src.cv.tracker import ByteTracker

        tracker = ByteTracker()
        detections = [{"bbox": [10, 20, 50, 80], "confidence": 0.9, "class_id": 0, "class_name": "person"}]
        tracks = tracker.update(detections)
        assert len(tracks) == 1
        assert tracks[0]["track_id"] == 1

    def test_matched_detection_updates_track(self):
        from src.cv.tracker import ByteTracker

        tracker = ByteTracker()
        d1 = [{"bbox": [10.0, 20.0, 50.0, 80.0], "confidence": 0.9, "class_id": 0, "class_name": "person"}]
        tracker.update(d1)
        d2 = [{"bbox": [12.0, 22.0, 52.0, 82.0], "confidence": 0.85, "class_id": 0, "class_name": "person"}]
        tracks = tracker.update(d2)
        assert len(tracks) == 1
        assert tracks[0]["track_id"] == 1

    def test_empty_detections_marks_missed(self):
        from src.cv.tracker import ByteTracker

        tracker = ByteTracker(track_expiry_frames=2)
        tracker.update([{"bbox": [10.0, 20.0, 50.0, 80.0], "confidence": 0.9, "class_id": 0, "class_name": "person"}])
        for _ in range(4):
            tracker.update([])
        assert tracker.get_active_count() == 0

    def test_reset(self):
        from src.cv.tracker import ByteTracker

        tracker = ByteTracker()
        tracker.update([{"bbox": [10, 20, 50, 80], "confidence": 0.9, "class_id": 0, "class_name": "person"}])
        tracker.reset()
        assert tracker.get_active_count() == 0


class TestPersonDetector:
    def test_stub_detection(self):
        import numpy as np

        from src.cv.detector import PersonDetector

        detector = PersonDetector.__new__(PersonDetector)
        detector.model_path = "nonexistent.pt"
        detector.confidence_threshold = 0.5
        detector.device = "cpu"
        detector.model = None
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        detections = detector.detect(frame)
        assert isinstance(detections, list)
        assert len(detections) >= 1

    def test_count_persons(self):
        import numpy as np

        from src.cv.detector import PersonDetector

        detector = PersonDetector.__new__(PersonDetector)
        detector.model_path = "nonexistent.pt"
        detector.confidence_threshold = 0.5
        detector.device = "cpu"
        detector.model = None
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        count = detector.count_persons(frame)
        assert count >= 0


class TestPerformanceTracker:
    def test_record_and_get_metrics(self):
        from src.ml.monitoring.performance_tracker import PerformanceTracker

        tracker = PerformanceTracker()
        tracker.record_prediction("tft", 10.0, 0.9, features_hash="h1")
        tracker.record_actual("tft", "h1", 11.0)
        metrics = tracker.get_model_metrics("tft")
        assert metrics["mae"] == 1.0
        assert metrics["bias"] == -1.0
        assert metrics["sample_count"] == 1

    def test_regression_detection(self):
        from src.ml.monitoring.performance_tracker import PerformanceTracker

        tracker = PerformanceTracker()
        for i in range(5):
            tracker.record_prediction("tft", float(i), 0.9, features_hash=f"h{i}")
            tracker.record_actual("tft", f"h{i}", float(i) + 5.0)
        is_regression, msg = tracker.check_regression("tft", baseline_mae=1.0, degradation_threshold_pct=5.0)
        assert is_regression is True

    def test_no_regression(self):
        from src.ml.monitoring.performance_tracker import PerformanceTracker

        tracker = PerformanceTracker()
        tracker.record_prediction("tft", 10.0, 0.9, features_hash="h1")
        tracker.record_actual("tft", "h1", 10.5)
        is_regression, msg = tracker.check_regression("tft", baseline_mae=1.0, degradation_threshold_pct=100.0)
        assert is_regression is False
