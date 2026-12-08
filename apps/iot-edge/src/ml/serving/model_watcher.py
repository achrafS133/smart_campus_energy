from __future__ import annotations

import logging
import os
import time
from typing import Any

import yaml

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class ModelWatcher:
    def __init__(
        self,
        mlflow_tracking_uri: str = "http://mlflow:5000",
        poll_interval_seconds: int = 60,
        auto_reload: bool = True,
        reload_cooldown_seconds: int = 30,
    ) -> None:
        self.mlflow_uri = mlflow_tracking_uri
        self.poll_interval = poll_interval_seconds
        self.auto_reload = auto_reload
        self.reload_cooldown = reload_cooldown_seconds
        self.last_reload_time: float = 0.0
        self.model_versions: dict[str, str] = {}
        self.running = False

    def poll_model_stages(self) -> dict[str, dict[str, Any]]:
        try:
            import mlflow
            mlflow.set_tracking_uri(self.mlflow_uri)
            client = mlflow.tracking.MlflowClient()

            models = [
                "campus-anomaly-detector",
                "campus-load-forecaster",
                "campus-occupancy-predictor",
            ]

            results: dict[str, dict[str, Any]] = {}
            for model_name in models:
                try:
                    latest_versions = client.get_latest_versions(model_name, stages=["Production"])
                    if latest_versions:
                        version = latest_versions[0]
                        results[model_name] = {
                            "version": version.version,
                            "stage": version.current_stage,
                            "run_id": version.run_id,
                            "source": version.source,
                        }
                        old_version = self.model_versions.get(model_name)
                        if old_version and old_version != version.version:
                            logger.info("model_version_changed", model=model_name, old=old_version, new=version.version)
                            if self.auto_reload:
                                self._trigger_reload(model_name, version)
                        self.model_versions[model_name] = version.version
                except Exception as e:
                    logger.debug("model_not_found_in_registry", model=model_name, error=str(e))

            return results

        except Exception as e:
            logger.error("mlflow_poll_failed", error=str(e))
            return {}

    def _trigger_reload(self, model_name: str, version_info: dict[str, Any]) -> None:
        now = time.time()
        if now - self.last_reload_time < self.reload_cooldown:
            logger.info("reload_cooldown_active", model=model_name)
            return

        logger.info("triggering_model_reload", model=model_name, version=version_info.get("version"))
        self.last_reload_time = now

    def start_polling(self) -> None:
        self.running = True
        logger.info("model_watcher_started", poll_interval=self.poll_interval)
        while self.running:
            try:
                self.poll_model_stages()
            except Exception as e:
                logger.error("polling_error", error=str(e))
            time.sleep(self.poll_interval)

    def stop(self) -> None:
        self.running = False
        logger.info("model_watcher_stopped")

    def get_current_versions(self) -> dict[str, str]:
        return dict(self.model_versions)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    config_path = "config/ml/serving_config.yaml"
    with open(config_path) as f:
        config = yaml.safe_load(f)

    watcher_cfg = config.get("serving", config).get("model_watcher", {})
    watcher = ModelWatcher(
        mlflow_tracking_uri=watcher_cfg.get("mlflow_tracking_uri", os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5000")),
        poll_interval_seconds=watcher_cfg.get("poll_interval_seconds", 60),
        auto_reload=watcher_cfg.get("auto_reload", True),
        reload_cooldown_seconds=watcher_cfg.get("reload_cooldown_seconds", 30),
    )

    try:
        watcher.start_polling()
    except KeyboardInterrupt:
        watcher.stop()


if __name__ == "__main__":
    main()
