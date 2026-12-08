from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from src.ml.pipeline.dataset_builder import DatasetBuilder
from src.ml.models.anomaly_detector import AnomalyDetector
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


def _feature_matrix(df: Any, feature_cols: list[str]) -> Any:
    available = [c for c in feature_cols if c in df.columns]
    return df[available].fillna(0).values, available


def _split_train_val_test_by_room(df: Any, builder: DatasetBuilder) -> tuple[Any, Any, Any]:
    """Temporal train/val/test split per room."""
    import pandas as pd

    train_parts, val_parts, test_parts = [], [], []
    for _, grp in df.groupby(["building_id", "room_id"], sort=False):
        grp = grp.sort_values("event_ts").reset_index(drop=True)
        train, val, test = builder.temporal_split(grp)
        if len(train):
            train_parts.append(train)
        if len(val):
            val_parts.append(val)
        if len(test):
            test_parts.append(test)
    if not train_parts:
        return builder.temporal_split(df.sort_values("event_ts"))
    return (
        pd.concat(train_parts, ignore_index=True),
        pd.concat(val_parts, ignore_index=True) if val_parts else pd.concat(test_parts, ignore_index=True),
        pd.concat(test_parts, ignore_index=True),
    )


def _split_by_room(df: Any, builder: DatasetBuilder) -> tuple[Any, Any]:
    """Temporal train/test split applied independently per room."""
    import pandas as pd

    train_parts, test_parts = [], []
    for _, grp in df.groupby(["building_id", "room_id"], sort=False):
        grp = grp.sort_values("event_ts").reset_index(drop=True)
        train, _, test = builder.temporal_split(grp)
        if len(train) and len(test):
            train_parts.append(train)
            test_parts.append(test)
    if not train_parts:
        train, _, test = builder.temporal_split(df.sort_values("event_ts"))
        return train, test
    return pd.concat(train_parts, ignore_index=True), pd.concat(test_parts, ignore_index=True)


class ModelTrainer:
    def __init__(self, config_path: str = "config/ml/training_config.yaml") -> None:
        with open(config_path) as f:
            self.config = yaml.safe_load(f)
        self.training_cfg = self.config.get("train", {})
        self.evaluate_cfg = self.config.get("evaluate", {})
        self.register_cfg = self.config.get("register", {})
        self.extract_cfg = self.config.get("extract", {})

    def train_anomaly_detector(self, data_path: str = "data/processed/training_dataset.parquet") -> dict[str, Any]:
        cfg = self.training_cfg.get("anomaly", {})
        eval_cfg = self.evaluate_cfg.get("anomaly", {})
        f1_min = float(eval_cfg.get("thresholds", {}).get("f1_score_min", 0.75))
        logger.info("training_anomaly_detector", config=cfg)

        import pandas as pd

        df = pd.read_parquet(data_path)
        feature_cols = ["value", "temperature_c", "occupancy_count", "co2_ppm", "hour_sin", "hour_cos"]

        builder = DatasetBuilder()
        builder.extract_cfg = self.extract_cfg
        train_df, test_df = _split_by_room(df, builder)

        X_train, _ = _feature_matrix(train_df, feature_cols)
        X_test, _ = _feature_matrix(test_df, feature_cols)
        y_test = test_df.get("is_anomaly")

        label_rate = float(train_df["is_anomaly"].mean()) if "is_anomaly" in train_df.columns else 0.02
        contamination_candidates = sorted(set([
            float(cfg.get("contamination", 0.02)),
            label_rate,
            0.01, 0.015, 0.02, 0.025, 0.03,
        ]))

        # Hold-out tail of train for contamination selection (no test leakage)
        import pandas as pd
        n_hold = max(5000, int(len(train_df) * 0.15))
        hold_df = train_df.groupby(["building_id", "room_id"], group_keys=False).tail(
            max(1, n_hold // max(1, train_df[["building_id", "room_id"]].drop_duplicates().shape[0]))
        )
        fit_df = train_df.drop(hold_df.index, errors="ignore")
        X_fit, _ = _feature_matrix(fit_df, feature_cols)
        X_hold, _ = _feature_matrix(hold_df, feature_cols)
        y_hold = hold_df.get("is_anomaly")

        best_detector: AnomalyDetector | None = None
        best_val_f1 = -1.0
        best_contamination = contamination_candidates[0]

        for contamination in contamination_candidates:
            detector = AnomalyDetector(
                n_estimators=cfg.get("n_estimators", 200),
                contamination=contamination,
                max_features=cfg.get("max_features", 1.0),
                bootstrap=cfg.get("bootstrap", False),
                random_state=cfg.get("random_state", 42),
            )
            detector.fit(X_fit)
            val_metrics = detector.evaluate(X_hold, y_hold, f1_min=f1_min)
            if val_metrics["f1_score"] > best_val_f1:
                best_val_f1 = val_metrics["f1_score"]
                best_detector = detector
                best_contamination = contamination

        assert best_detector is not None
        best_detector.fit(X_train)
        metrics = best_detector.evaluate(X_test, y_test, f1_min=f1_min)
        metrics["eval_split"] = "temporal_test_per_room"
        metrics["val_f1"] = round(best_val_f1, 4)
        metrics["train_rows"] = int(len(train_df))
        metrics["test_rows"] = int(len(test_df))
        metrics["contamination_used"] = best_contamination
        staging_f1 = float(self.register_cfg.get("staging_criteria", {}).get("anomaly_f1_min", 0.35))
        metrics["passes_staging"] = metrics["f1_score"] >= staging_f1

        metrics_path = Path("metrics/anomaly_metrics.json")
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_path.write_text(json.dumps(metrics, indent=2))

        model_path = Path("models/anomaly_detector.onnx")
        model_path.parent.mkdir(parents=True, exist_ok=True)
        if metrics.get("passes_gate") or metrics.get("passes_staging"):
            best_detector.export_onnx(str(model_path), opset=cfg.get("onnx_target_opset", 18))
            logger.info("anomaly_onnx_exported", staging=metrics.get("passes_staging"), production=metrics.get("passes_gate"))
        else:
            logger.warning("anomaly_gate_not_passed_skipping_onnx_export", metrics=metrics)

        logger.info("anomaly_detector_trained", metrics=metrics)
        return metrics

    def train_load_forecaster(self, data_path: str = "data/processed/training_dataset.parquet") -> dict[str, Any]:
        from src.ml.models.load_forecaster import LoadForecaster

        cfg = self.training_cfg.get("forecast", {})
        logger.info("training_load_forecaster", config=cfg)

        import pandas as pd
        df = pd.read_parquet(data_path)

        forecaster = LoadForecaster(
            hidden_size=cfg.get("hidden_size", 128),
            num_heads=cfg.get("num_heads", 4),
            num_lstm_layers=cfg.get("num_lstm_layers", 2),
            learning_rate=cfg.get("learning_rate", 0.001),
            epochs=cfg.get("epochs", 50),
            batch_size=cfg.get("batch_size", 256),
            quantiles=cfg.get("quantiles", [0.1, 0.5, 0.9]),
            input_window_hours=cfg.get("input_window_hours", 24),
            prediction_horizon_hours=cfg.get("prediction_horizon_hours", 6),
        )

        metrics = forecaster.train(df)
        metrics_path = Path("metrics/forecast_metrics.json")
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_path.write_text(json.dumps(metrics, indent=2))

        model_path = Path("models/load_forecaster.onnx")
        model_path.parent.mkdir(parents=True, exist_ok=True)
        if cfg.get("onnx_export", True):
            forecaster.export_onnx(str(model_path))

        logger.info("load_forecaster_trained", metrics=metrics)
        return metrics

    def train_occupancy_predictor(self, data_path: str = "data/processed/training_dataset.parquet") -> dict[str, Any]:
        from src.ml.models.occupancy_predictor import OccupancyPredictor

        cfg = self.training_cfg.get("occupancy", {})
        logger.info("training_occupancy_predictor", config=cfg)

        import pandas as pd
        df = pd.read_parquet(data_path)

        predictor = OccupancyPredictor(
            hidden_size=cfg.get("hidden_size", 64),
            num_layers=cfg.get("num_layers", 2),
            dropout=cfg.get("dropout", 0.2),
            learning_rate=cfg.get("learning_rate", 0.0005),
            epochs=cfg.get("epochs", 40),
            batch_size=cfg.get("batch_size", 128),
            sequence_length_hours=cfg.get("sequence_length_hours", 4),
            prediction_horizon_minutes=cfg.get("prediction_horizon_minutes", 15),
        )

        metrics = predictor.train(df)
        metrics_path = Path("metrics/occupancy_metrics.json")
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        metrics_path.write_text(json.dumps(metrics, indent=2))

        model_path = Path("models/occupancy_predictor.onnx")
        model_path.parent.mkdir(parents=True, exist_ok=True)
        predictor.export_onnx(str(model_path))

        logger.info("occupancy_predictor_trained", metrics=metrics)
        return metrics


def main() -> None:
    import argparse
    import logging
    import sys

    parser = argparse.ArgumentParser(description="Model Trainer")
    parser.add_argument("--model", choices=["anomaly_detector", "load_forecaster", "occupancy_predictor"], required=True)
    parser.add_argument("--config", default="config/ml/training_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    trainer = ModelTrainer(config_path=args.config)

    if args.model == "anomaly_detector":
        trainer.train_anomaly_detector()
    elif args.model == "load_forecaster":
        trainer.train_load_forecaster()
    elif args.model == "occupancy_predictor":
        trainer.train_occupancy_predictor()


if __name__ == "__main__":
    main()
