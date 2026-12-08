from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class DriftDetector:
    def __init__(self, config_path: str = "config/ml/drift_config.yaml") -> None:
        with open(config_path) as f:
            self.config = yaml.safe_load(f).get("drift_detection", {})
        self.methods = self.config.get("methods", [])
        self.reference_path = self.config.get("reference_dataset_path", "")

    def kolmogorov_smirnov_test(self, reference: np.ndarray, current: np.ndarray, threshold: float = 0.15) -> dict[str, Any]:
        from scipy.stats import ks_2samp
        statistic, p_value = ks_2samp(reference, current)
        is_drift = statistic > threshold
        return {
            "method": "kolmogorov_smirnov",
            "statistic": float(statistic),
            "p_value": float(p_value),
            "threshold": threshold,
            "is_drift": bool(is_drift),
            "severity": "drift" if is_drift else "ok",
        }

    def population_stability_index(self, reference: np.ndarray, current: np.ndarray, threshold: float = 0.2, bins: int = 10) -> dict[str, Any]:
        ref_hist, bin_edges = np.histogram(reference, bins=bins, density=True)
        cur_hist, _ = np.histogram(current, bins=bin_edges, density=True)

        ref_pct = ref_hist / (ref_hist.sum() + 1e-8)
        cur_pct = cur_hist / (cur_hist.sum() + 1e-8)

        psi = float(np.sum((cur_pct - ref_pct) * np.log((cur_pct + 1e-8) / (ref_pct + 1e-8))))
        is_drift = psi > threshold
        return {
            "method": "population_stability_index",
            "psi": round(psi, 6),
            "threshold": threshold,
            "is_drift": bool(is_drift),
            "severity": "critical" if psi > 0.25 else ("drift" if is_drift else "ok"),
        }

    def ddm_test(self, errors: np.ndarray, warning_level: float = 2.0, drift_level: float = 3.0, min_samples: int = 300) -> dict[str, Any]:
        if len(errors) < min_samples:
            return {"method": "ddm", "status": "insufficient_samples", "is_drift": False, "severity": "ok"}

        n = len(errors)
        p_i = np.cumsum(errors) / np.arange(1, n + 1)
        s_i = np.sqrt(p_i * (1 - p_i) / np.arange(1, n + 1))

        mean_error = float(p_i[-1])
        std_error = float(s_i[-1]) if s_i[-1] > 0 else 1e-8

        dd_metric = mean_error + std_error

        if dd_metric > drift_level:
            severity = "drift"
        elif dd_metric > warning_level:
            severity = "warning"
        else:
            severity = "ok"

        return {
            "method": "ddm",
            "mean_error": round(mean_error, 4),
            "std_error": round(std_error, 4),
            "dd_metric": round(dd_metric, 4),
            "warning_level": warning_level,
            "drift_level": drift_level,
            "is_drift": severity in ("drift", "critical"),
            "severity": severity,
        }

    def missing_value_ratio_check(self, data: np.ndarray, threshold: float = 0.15) -> dict[str, Any]:
        if hasattr(data, "isna"):
            missing_ratio = float(data.isna().mean())
        else:
            missing_ratio = float(np.mean(np.isnan(data.astype(float))))
        is_drift = missing_ratio > threshold
        return {
            "method": "missing_value_ratio",
            "missing_ratio": round(missing_ratio, 4),
            "threshold": threshold,
            "is_drift": bool(is_drift),
            "severity": "warning" if is_drift else "ok",
        }

    def run_all_checks(self, reference_data: dict[str, np.ndarray], current_data: dict[str, np.ndarray]) -> dict[str, Any]:
        results: dict[str, Any] = {"timestamp": datetime.now(timezone.utc).isoformat(), "features": {}}
        any_drift = False
        any_warning = False

        for method_cfg in self.methods:
            method_name = method_cfg["name"]
            if not method_cfg.get("enabled", True):
                continue

            features = method_cfg.get("features", [])
            for feature_name in features:
                if feature_name == "all":
                    feature_names = list(current_data.keys())
                else:
                    feature_names = [feature_name]

                for fname in feature_names:
                    if fname not in reference_data or fname not in current_data:
                        continue

                    ref = reference_data[fname]
                    cur = current_data[fname]

                    if method_name == "kolmogorov_smirnov":
                        result = self.kolmogorov_smirnov_test(ref, cur, method_cfg.get("threshold_statistic", 0.15))
                    elif method_name == "population_stability_index":
                        result = self.population_stability_index(ref, cur, method_cfg.get("threshold_psi", 0.2), method_cfg.get("bins", 10))
                    elif method_name == "missing_value_ratio":
                        result = self.missing_value_ratio_check(cur, method_cfg.get("threshold_ratio", 0.15))
                    elif method_name == "concept_drift_ddm":
                        continue
                    else:
                        continue

                    key = f"{fname}:{method_name}"
                    results["features"][key] = result
                    if result["is_drift"]:
                        any_drift = True
                    if result.get("severity") == "warning":
                        any_warning = True

        if any_drift:
            results["overall_status"] = "drift"
        elif any_warning:
            results["overall_status"] = "warning"
        else:
            results["overall_status"] = "ok"

        return results

    def execute_actions(self, status: str) -> None:
        actions_map = self.config.get("actions", {})
        if status == "warning":
            actions = actions_map.get("on_warning", [])
        elif status == "drift":
            actions = actions_map.get("on_drift", [])
        elif status == "critical":
            actions = actions_map.get("on_critical", [])
        else:
            return

        for action in actions:
            logger.info("drift_action_executed", action=action, status=status)


def main() -> None:
    parser = argparse.ArgumentParser(description="Drift Detector")
    parser.add_argument("--config", default="config/ml/drift_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    detector = DriftDetector(config_path=args.config)

    np.random.seed(42)
    reference = {"power_kw": np.random.randn(1000) * 10 + 50, "temperature_c": np.random.randn(1000) * 2 + 22}
    current = {"power_kw": np.random.randn(500) * 12 + 55, "temperature_c": np.random.randn(500) * 2 + 22}

    results = detector.run_all_checks(reference, current)
    logger.info("drift_check_complete", status=results["overall_status"])

    metrics_path = Path("metrics/drift_report.json")
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(results, indent=2))

    detector.execute_actions(results["overall_status"])


if __name__ == "__main__":
    main()
