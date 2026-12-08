from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

FEAST_SERVING_URL = os.getenv("FEAST_SERVING_URL", "http://localhost:6566")


class FeatureEngineer:
    def __init__(self, feast_serving_url: str = FEAST_SERVING_URL) -> None:
        self.feast_serving_url = feast_serving_url

    def compute_temporal_features(self, dt: datetime) -> dict[str, float]:
        hour = dt.hour + dt.minute / 60.0
        return {
            "hour_sin": np.sin(2 * np.pi * hour / 24.0),
            "hour_cos": np.cos(2 * np.pi * hour / 24.0),
            "day_of_week": dt.weekday(),
            "is_weekend": 1.0 if dt.weekday() >= 5 else 0.0,
            "is_holiday": 0.0,
            "academic_semester_week": self._semester_week(dt),
        }

    @staticmethod
    def _semester_week(dt: datetime) -> int:
        semester_start = datetime(dt.year, 9, 1, tzinfo=timezone.utc)
        if dt < semester_start:
            semester_start = datetime(dt.year, 2, 1, tzinfo=timezone.utc)
        delta = (dt - semester_start).days
        return max(1, delta // 7 + 1)

    def compute_lag_features(self, values: list[float], lag_hours: list[int]) -> dict[str, float | None]:
        features: dict[str, float | None] = {}
        for lag in lag_hours:
            idx = lag - 1
            if idx < len(values):
                features[f"t_minus_{lag}"] = values[idx]
            else:
                features[f"t_minus_{lag}"] = None
        return features

    def compute_rolling_features(self, values: list[float], window_sizes: list[int] | None = None) -> dict[str, float]:
        if window_sizes is None:
            window_sizes = [4, 12, 24]
        arr = np.array(values, dtype=np.float32)
        features: dict[str, float] = {}
        for w in window_sizes:
            if len(arr) >= w:
                window_vals = arr[-w:]
                features[f"rolling_mean_{w}h"] = float(np.mean(window_vals))
                features[f"rolling_std_{w}h"] = float(np.std(window_vals))
                features[f"rolling_min_{w}h"] = float(np.min(window_vals))
                features[f"rolling_max_{w}h"] = float(np.max(window_vals))
            else:
                features[f"rolling_mean_{w}h"] = float(np.mean(arr))
                features[f"rolling_std_{w}h"] = float(np.std(arr))
                features[f"rolling_min_{w}h"] = float(np.min(arr))
                features[f"rolling_max_{w}h"] = float(np.max(arr))
        return features

    def compute_anomaly_features(self, current_value: float, rolling_mean: float, rolling_std: float, baseline: float) -> dict[str, float]:
        std_safe = rolling_std if rolling_std > 1e-8 else 1e-8
        return {
            "zscore": (current_value - rolling_mean) / std_safe,
            "baseline_deviation_pct": ((current_value - baseline) / (baseline + 1e-8)) * 100.0,
        }

    def build_forecast_feature_vector(self, room_id: str, current_data: dict[str, float]) -> dict[str, Any]:
        dt = datetime.now(timezone.utc)
        temporal = self.compute_temporal_features(dt)
        return {
            "room_id": room_id,
            **current_data,
            **temporal,
        }

    def build_anomaly_feature_vector(self, room_id: str, sensor_values: dict[str, float]) -> dict[str, Any]:
        dt = datetime.now(timezone.utc)
        temporal = self.compute_temporal_features(dt)
        return {
            "room_id": room_id,
            **sensor_values,
            **temporal,
        }
