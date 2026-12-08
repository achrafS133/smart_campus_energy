from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


class ModelEvaluator:
    def __init__(self, evaluate_config: dict[str, Any] | None = None) -> None:
        self.config = evaluate_config or {}

    def evaluate_anomaly(self, y_true: np.ndarray, y_pred: np.ndarray, y_scores: np.ndarray | None = None) -> dict[str, float]:
        tp = int(np.sum((y_true == 1) & (y_pred == 1)))
        fp = int(np.sum((y_true == 0) & (y_pred == 1)))
        fn = int(np.sum((y_true == 1) & (y_pred == 0)))
        tn = int(np.sum((y_true == 0) & (y_pred == 0)))

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

        auroc = 0.0
        if y_scores is not None:
            try:
                from sklearn.metrics import roc_auc_score
                auroc = float(roc_auc_score(y_true, y_scores))
            except Exception:
                auroc = 0.5

        metrics = {
            "f1_score": round(f1, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "false_positive_rate": round(fpr, 4),
            "auroc": round(auroc, 4),
            "true_positives": tp,
            "false_positives": fp,
            "true_negatives": tn,
            "false_negatives": fn,
        }

        thresholds = self.config.get("anomaly", {}).get("thresholds", {})
        metrics["passes_gate"] = (
            f1 >= thresholds.get("f1_score_min", 0.75)
            and precision >= thresholds.get("precision_min", 0.80)
            and recall >= thresholds.get("recall_min", 0.70)
            and fpr <= thresholds.get("false_positive_rate_max", 0.05)
        )
        return metrics

    def evaluate_forecast(self, y_true: np.ndarray, y_pred: np.ndarray, y_lower: np.ndarray | None = None, y_upper: np.ndarray | None = None) -> dict[str, float]:
        mae = float(np.mean(np.abs(y_true - y_pred)))
        mape = float(np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))))
        wape = float(np.sum(np.abs(y_true - y_pred)) / (np.sum(np.abs(y_true)) + 1e-8))

        coverage = 0.0
        if y_lower is not None and y_upper is not None:
            within = float(np.sum((y_true >= y_lower) & (y_true <= y_upper)))
            coverage = within / len(y_true)

        metrics = {
            "mae_kwh": round(mae, 4),
            "mape": round(mape, 4),
            "wape": round(wape, 4),
            "coverage_90ci": round(coverage, 4),
            "rmse": round(float(np.sqrt(np.mean((y_true - y_pred) ** 2))), 4),
        }

        thresholds = self.config.get("forecast", {}).get("thresholds", {})
        metrics["passes_gate"] = (
            wape <= thresholds.get("wape_max", 0.08)
            and mae <= thresholds.get("mae_max_kwh", 2.5)
            and coverage >= thresholds.get("coverage_90ci_min", 0.85)
        )
        return metrics

    def evaluate_occupancy(self, y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
        mae = float(np.mean(np.abs(y_true - y_pred)))
        rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))

        direction_true = np.diff(y_true) > 0
        direction_pred = np.diff(y_pred) > 0
        directional_accuracy = float(np.mean(direction_true == direction_pred)) if len(direction_true) > 0 else 0.0

        within_tolerance = float(np.mean(np.abs(y_true - y_pred) <= 3))

        metrics = {
            "mae_persons": round(mae, 4),
            "rmse": round(rmse, 4),
            "directional_accuracy": round(directional_accuracy, 4),
            "within_3_persons_pct": round(within_tolerance, 4),
        }

        thresholds = self.config.get("occupancy", {}).get("thresholds", {})
        metrics["passes_gate"] = (
            mae <= thresholds.get("mae_max_persons", 3)
            and directional_accuracy >= thresholds.get("directional_accuracy_min", 0.80)
        )
        return metrics

    def load_metrics(self, metrics_path: str) -> dict[str, Any]:
        return json.loads(Path(metrics_path).read_text())

    def check_staging_criteria(self, metrics: dict[str, float], model_type: str) -> tuple[bool, str]:
        passes = metrics.get("passes_gate", False)
        if passes:
            return True, "ALL_CRITERIA_MET"
        return False, "CRITERIA_NOT_MET"
