from __future__ import annotations

import os
from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

CONFIDENCE_THRESHOLD = float(os.getenv("YOLO_CONFIDENCE_THRESHOLD", "0.5"))
MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "models/yolov8n.pt")


class PersonDetector:
    def __init__(self, model_path: str = MODEL_PATH, confidence_threshold: float = CONFIDENCE_THRESHOLD, device: str = "auto") -> None:
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.device = device
        self.model: Any = None
        self._load_model()

    def _load_model(self) -> None:
        try:
            from ultralytics import YOLO

            self.model = YOLO(self.model_path)
            if self.device == "auto":
                import torch
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model.to(self.device)
            logger.info("yolo_model_loaded", extra={"path": self.model_path, "device": self.device})
        except ImportError:
            logger.warning("ultralytics_not_available_using_stub")
            self.model = None
        except Exception as e:
            logger.error("yolo_model_load_failed", extra={"error": str(e)})
            self.model = None

    def detect(self, frame: np.ndarray) -> list[dict[str, Any]]:
        if self.model is None:
            return self._stub_detect(frame)

        results = self.model(frame, conf=self.confidence_threshold, classes=[0], verbose=False)
        detections: list[dict[str, Any]] = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for i in range(len(boxes)):
                x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy().tolist()
                conf = float(boxes.conf[i].cpu().numpy())
                detections.append({
                    "bbox": [x1, y1, x2, y2],
                    "confidence": conf,
                    "class_id": 0,
                    "class_name": "person",
                })
        return detections

    def _stub_detect(self, frame: np.ndarray) -> list[dict[str, Any]]:
        h, w = frame.shape[:2]
        return [
            {"bbox": [w * 0.1, h * 0.2, w * 0.3, h * 0.8], "confidence": 0.9, "class_id": 0, "class_name": "person"},
        ]

    def count_persons(self, frame: np.ndarray) -> int:
        return len(self.detect(frame))
