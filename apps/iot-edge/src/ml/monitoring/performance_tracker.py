from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


class PerformanceTracker:
    def __init__(self, window_size: int = 1000) -> None:
        self.window_size = window_size
        self.predictions: list[dict[str, Any]] = []
        self.model_metrics: dict[str, dict[str, list[float]]] = {}

    def record_prediction(self, model_name: str, prediction: float, confidence: float, features_hash: str = "") -> None:
        entry = {
            "model_name": model_name,
            "prediction": prediction,
            "confidence": confidence,
            "features_hash": features_hash,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actual": None,
        }
        self.predictions.append(entry)
        if len(self.predictions) > self.window_size:
            self.predictions = self.predictions[-self.window_size:]

    def record_actual(self, model_name: str, features_hash: str, actual: float) -> None:
        for entry in reversed(self.predictions):
            if entry.get("model_name") == model_name and entry.get("features_hash") == features_hash and entry.get("actual") is None:
                entry["actual"] = actual
                self._update_metrics(model_name, entry["prediction"], actual)
                break

    def _update_metrics(self, model_name: str, prediction: float, actual: float) -> None:
        if model_name not in self.model_metrics:
            self.model_metrics[model_name] = {"errors": [], "abs_errors": [], "sq_errors": []}
        m = self.model_metrics[model_name]
        error = prediction - actual
        m["errors"].append(error)
        m["abs_errors"].append(abs(error))
        m["sq_errors"].append(error ** 2)
        for key in m:
            if len(m[key]) > self.window_size:
                m[key] = m[key][-self.window_size:]

    def get_model_metrics(self, model_name: str) -> dict[str, float]:
        m = self.model_metrics.get(model_name, {})
        if not m.get("errors"):
            return {"mae": 0.0, "rmse": 0.0, "bias": 0.0, "sample_count": 0}
        errors = np.array(m["errors"])
        abs_errors = np.array(m["abs_errors"])
        sq_errors = np.array(m["sq_errors"])
        return {
            "mae": round(float(np.mean(abs_errors)), 4),
            "rmse": round(float(np.sqrt(np.mean(sq_errors))), 4),
            "bias": round(float(np.mean(errors)), 4),
            "sample_count": len(errors),
        }

    def get_all_metrics(self) -> dict[str, dict[str, float]]:
        return {name: self.get_model_metrics(name) for name in self.model_metrics}

    def check_regression(self, model_name: str, baseline_mae: float, degradation_threshold_pct: float = 5.0) -> tuple[bool, str]:
        current = self.get_model_metrics(model_name)
        current_mae = current.get("mae", 0.0)
        if baseline_mae == 0:
            return False, "BASELINE_ZERO"
        degradation_pct = ((current_mae - baseline_mae) / baseline_mae) * 100
        if degradation_pct > degradation_threshold_pct:
            return True, f"REGRESSION: {degradation_pct:.1f}% degradation (MAE {current_mae:.4f} vs baseline {baseline_mae:.4f})"
        return False, "OK"
