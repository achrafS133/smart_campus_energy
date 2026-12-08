from __future__ import annotations

from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class EnsembleRouter:
    def __init__(
        self,
        horizon_threshold_hours: float = 6.0,
        confidence_threshold: float = 0.8,
        prediction_interval_width_threshold: float = 0.20,
    ) -> None:
        self.horizon_threshold = horizon_threshold_hours
        self.confidence_threshold = confidence_threshold
        self.interval_width_threshold = prediction_interval_width_threshold
        self.models: dict[str, Any] = {}
        self.model_performance: dict[str, float] = {}

    def register_model(self, name: str, model: Any, performance_score: float = 0.0) -> None:
        self.models[name] = model
        self.model_performance[name] = performance_score
        logger.info("model_registered_in_ensemble", name=name, score=performance_score)

    def select_forecast_model(self, horizon_hours: float, tft_prediction: dict | None = None) -> str:
        if horizon_hours <= self.horizon_threshold:
            selected = "tft"
            if tft_prediction is not None:
                median = tft_prediction.get("median", np.array([]))
                lower = tft_prediction.get("lower", np.array([]))
                upper = tft_prediction.get("upper", np.array([]))
                if len(median) > 0 and len(lower) > 0 and len(upper) > 0:
                    mean_val = float(np.mean(np.abs(median))) + 1e-8
                    interval_width = float(np.mean(upper - lower)) / mean_val
                    if interval_width > self.interval_width_threshold:
                        logger.info("ensemble_fallback_prophet", interval_width=interval_width)
                        return "prophet"
        else:
            selected = "patchtst"
            if self.model_performance.get("patchtst", 0) < self.model_performance.get("prophet", 0):
                selected = "prophet"

        return selected

    def select_anomaly_tier(self, room_id: str, sensor_values: dict[str, float]) -> list[str]:
        tiers = ["stl_iqr"]
        if any(v > 0 for v in sensor_values.values()):
            tiers.append("isolation_forest")
        tier2_count = sum(1 for v in sensor_values.values() if v > 1.0)
        if tier2_count >= 2:
            tiers.append("lstm_autoencoder")
        return tiers

    def select_occupancy_model(self, occupancy_regime: str = "unknown") -> str:
        if occupancy_regime == "occupied":
            return "lstm_attention"
        elif occupancy_regime == "unoccupied":
            return "xgboost_baseline"
        return "lstm_attention"

    def route_forecast(self, horizon_hours: float, predictions: dict[str, dict] | None = None) -> tuple[str, dict[str, Any]]:
        model_name = self.select_forecast_model(horizon_hours, predictions.get("tft") if predictions else None)

        if predictions and model_name in predictions:
            return model_name, predictions[model_name]

        return model_name, {"median": np.array([0.0]), "confidence": 0.0}

    def route_anomaly(self, room_id: str, sensor_values: dict[str, float], predictions: dict[str, Any] | None = None) -> dict[str, Any]:
        tiers = self.select_anomaly_tier(room_id, sensor_values)
        is_anomaly = False
        anomaly_scores: dict[str, float] = {}
        for tier in tiers:
            if predictions and tier in predictions:
                score = predictions[tier].get("anomaly_score", 0.0)
                anomaly_scores[tier] = score
                if score > 0.5:
                    is_anomaly = True
                    break

        return {
            "is_anomaly": is_anomaly,
            "detection_tiers_used": tiers,
            "scores": anomaly_scores,
            "model_name": "ensemble_cascade",
        }

    def route_occupancy(self, current_occupancy: int, predictions: dict[str, Any] | None = None) -> dict[str, Any]:
        regime = "occupied" if current_occupancy > 0 else "unoccupied"
        model_name = self.select_occupancy_model(regime)

        if predictions and model_name in predictions:
            return {
                "prediction": predictions[model_name],
                "model_name": model_name,
                "regime": regime,
            }

        return {"model_name": model_name, "regime": regime, "prediction": None}
