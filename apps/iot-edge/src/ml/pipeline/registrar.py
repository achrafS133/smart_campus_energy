from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
from typing import Any

import yaml

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class ModelRegistrar:
    def __init__(self, config_path: str = "config/ml/training_config.yaml") -> None:
        with open(config_path) as f:
            self.config = yaml.safe_load(f)
        self.register_cfg = self.config.get("register", {})
        self.mlflow_uri = self.register_cfg.get("mlflow_tracking_uri", "http://mlflow:5000")
        self.experiment_name = self.register_cfg.get("experiment_name", "smart-campus-energy")
        self.model_names = self.register_cfg.get("model_names", {})

    def register_model(self, model_name: str, model_path: str, metrics: dict[str, float]) -> str | None:
        try:
            import mlflow
            mlflow.set_tracking_uri(self.mlflow_uri)
            mlflow.set_experiment(self.experiment_name)

            with mlflow.start_run(run_name=f"register_{model_name}"):
                for key, value in metrics.items():
                    if isinstance(value, (int, float)):
                        mlflow.log_metric(key, value)

                mlflow.log_artifact(model_path)

                result = mlflow.register_model(
                    f"file://{model_path}",
                    model_name,
                )
                logger.info("model_registered", model_name=model_name, version=result.version)
                return result.version
        except Exception as e:
            logger.error("mlflow_registration_failed", model_name=model_name, error=str(e))
            return None

    def transition_stage(self, model_name: str, version: str, target_stage: str) -> bool:
        try:
            import mlflow
            mlflow.set_tracking_uri(self.mlflow_uri)

            client = mlflow.tracking.MlflowClient()
            client.transition_model_version_stage(
                name=model_name,
                version=version,
                stage=target_stage,
            )
            logger.info("model_stage_transitioned", model_name=model_name, version=version, stage=target_stage)
            return True
        except Exception as e:
            logger.error("stage_transition_failed", model_name=model_name, error=str(e))
            return False

    def check_and_register_all(self) -> dict[str, Any]:
        from src.ml.pipeline.evaluator import ModelEvaluator

        evaluator = ModelEvaluator(self.config.get("evaluate", {}))
        results: dict[str, Any] = {}
        metrics_dir = Path("metrics")
        models_dir = Path("models")

        model_configs = [
            ("anomaly", "anomaly_detector", "anomaly_metrics.json", "anomaly_detector.onnx"),
            ("forecast", "load_forecaster", "forecast_metrics.json", "load_forecaster.onnx"),
            ("occupancy", "occupancy_predictor", "occupancy_metrics.json", "occupancy_predictor.onnx"),
        ]

        for cfg_key, model_key, metrics_file, model_file in model_configs:
            metrics_path = metrics_dir / metrics_file
            model_path = models_dir / model_file
            model_name = self.model_names.get(cfg_key, model_key)

            if not metrics_path.exists():
                logger.warning("metrics_not_found", model=model_key, path=str(metrics_path))
                results[model_key] = {"status": "SKIPPED", "reason": "metrics_not_found"}
                continue

            metrics = json.loads(metrics_path.read_text())
            passes, reason = evaluator.check_staging_criteria(metrics, cfg_key)

            if passes and model_path.exists():
                version = self.register_model(model_name, str(model_path), metrics)
                if version:
                    self.transition_stage(model_name, version, "Staging")
                    results[model_key] = {"status": "REGISTERED_STAGING", "version": version}
                else:
                    results[model_key] = {"status": "REGISTRATION_FAILED"}
            else:
                results[model_key] = {"status": "GATE_NOT_PASSED", "reason": reason}

        status_path = Path("metrics/registration_status.json")
        status_path.parent.mkdir(parents=True, exist_ok=True)
        status_path.write_text(json.dumps(results, indent=2))
        logger.info("registration_complete", results=results)
        return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Model Registrar")
    parser.add_argument("--config", default="config/ml/training_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    registrar = ModelRegistrar(config_path=args.config)
    registrar.check_and_register_all()


if __name__ == "__main__":
    main()
