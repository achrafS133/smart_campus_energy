"""
pipeline_2_ai/training/train_um6p_anomaly.py

Isolation Forest on UM6P campus timeline after early sensor-outage filtering.

Run (from apps/ml-api):
  python pipeline_2_ai/training/train_um6p_anomaly.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from loguru import logger
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.um6p_preprocessing import (  # noqa: E402
    TARGET,
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    suggest_contamination,
    summarize_zero_load_by_month,
)

DATA_FILE = PROJECT / "data" / "um6p_hourly_timeline.csv"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"
MLFLOW_URI = "http://localhost:5000"
EXPERIMENT = "UM6P-Campus-Energy"
MODEL_NAME = "um6p-anomaly-if"
N_ESTIMATORS = 300
RANDOM_STATE = 42
# None → derive from filtered n_rows via suggest_contamination()
CONTAMINATION: float | None = None


def build_pipeline(contamination: float) -> Pipeline:
    """RobustScaler → IsolationForest (contract used by joblib + ONNX export)."""
    return Pipeline(
        steps=[
            ("scaler", RobustScaler()),
            (
                "iforest",
                IsolationForest(
                    n_estimators=N_ESTIMATORS,
                    contamination=contamination,
                    random_state=RANDOM_STATE,
                    n_jobs=-1,
                ),
            ),
        ]
    )


def train_um6p_anomaly(
    df: pd.DataFrame | None = None,
    *,
    cfg: Um6pFeatureConfig | None = None,
    contamination: float | None = CONTAMINATION,
    mlflow_uri: str = MLFLOW_URI,
    experiment: str = EXPERIMENT,
    artifacts_dir: Path = ARTIFACTS,
) -> tuple[Pipeline, dict[str, Any]]:
    """
    Train IF on cleaned operational hours only.

    Signature preserved: returns (pipeline, meta). Writes .pkl + .onnx + MLflow.
    """
    # Early filter defaults: cut before 2024-05-15 + drop load <= 1 kW
    cfg = cfg or Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        drop_outage_rows=True,
        drop_all_zero_rows=True,
        use_pole_shares=True,
        keep_zero_indicator=False,
    )
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    if df is None:
        if not DATA_FILE.exists():
            raise FileNotFoundError(DATA_FILE)
        df = pd.read_csv(DATA_FILE)

    # QC table on RAW data (shows why we drop Jan–May) — logged to MLflow
    zero_by_month = summarize_zero_load_by_month(df)

    # Feature matrix: filter → lags/rolling → anomaly columns
    matrix, feature_cols, report = build_um6p_feature_matrix(df, cfg, for_anomaly=True)
    X = matrix[feature_cols].to_numpy(dtype=np.float64)

    # Dynamic contamination from filtered size (override if caller passes a float)
    contam = (
        float(contamination)
        if contamination is not None
        else float(report.get("suggested_contamination", suggest_contamination(len(matrix))))
    )

    dropped = int(report.get("dropped_outage_rows", 0))
    logger.info(
        "UM6P IF train: {} rows | dropped_outage_rows={} | {} features | contam={:.4f}",
        report["n_rows_after_filter"],
        dropped,
        len(feature_cols),
        contam,
    )

    pipe = build_pipeline(contam)
    pipe.fit(X)
    labels = pipe.predict(X)
    scores = pipe.decision_function(X)
    n_out = int((labels == -1).sum())

    matrix = matrix.copy()
    matrix["anomaly_label"] = labels
    matrix["anomaly_score"] = scores

    meta = {
        "model_name": MODEL_NAME,
        "target": TARGET,
        "features": feature_cols,
        "contamination": contam,
        "contamination_mode": "fixed" if contamination is not None else "dynamic",
        "n_estimators": N_ESTIMATORS,
        "preprocessing": report,
        "dropped_outage_rows": dropped,
        "n_anomalies": n_out,
        "anomaly_rate": n_out / max(len(matrix), 1),
        "mean_load_normal": (
            float(matrix.loc[labels == 1, TARGET].mean()) if (labels == 1).any() else None
        ),
        "mean_load_anomaly": (
            float(matrix.loc[labels == -1, TARGET].mean()) if (labels == -1).any() else None
        ),
        "ts_min": str(matrix["event_ts"].min()),
        "ts_max": str(matrix["event_ts"].max()),
        "note": (
            "Early filter: drop event_ts < 2024-05-15 and campus_load_kw <= 1.0 kW "
            "BEFORE lags/rolling/RobustScaler. Contamination set dynamically from "
            "filtered n_rows. Pole raw kW → shares."
        ),
    }

    try:
        mlflow.set_tracking_uri(mlflow_uri)
        mlflow.set_experiment(experiment)
        with mlflow.start_run(run_name="UM6P-IsolationForest"):
            mlflow.log_params(
                {
                    "n_estimators": N_ESTIMATORS,
                    "contamination": contam,
                    "contamination_mode": meta["contamination_mode"],
                    "scaler": "RobustScaler",
                    "operational_start": cfg.operational_start,
                    "min_load_kw": cfg.min_load_kw,
                    "use_pole_shares": cfg.use_pole_shares,
                    "n_features": len(feature_cols),
                }
            )
            # Required MLOps metric + supporting QC counters
            mlflow.log_metrics(
                {
                    "dropped_outage_rows": dropped,
                    "n_dropped_before_operational_start": report.get(
                        "n_dropped_before_operational_start", 0
                    ),
                    "n_dropped_below_min_load": report.get("n_dropped_below_min_load", 0),
                    "n_rows_train": report["n_rows_after_filter"],
                    "n_anomalies": n_out,
                    "anomaly_rate": meta["anomaly_rate"],
                    "mean_load_normal": meta["mean_load_normal"] or 0.0,
                    "mean_load_anomaly": meta["mean_load_anomaly"] or 0.0,
                }
            )
            mlflow.log_dict(meta, "um6p_anomaly_meta.json")
            mlflow.log_dict(zero_by_month.to_dict(orient="list"), "zero_load_by_month.json")
            mlflow.sklearn.log_model(
                pipe,
                artifact_path="anomaly-model",
                registered_model_name=MODEL_NAME,
            )
    except Exception as exc:  # noqa: BLE001 — keep local artefacts if tracker is down
        logger.warning("MLflow logging skipped ({})", exc)
        meta["mlflow_error"] = str(exc)

    # Local artefacts — same paths / bundle shape as before (contract)
    pkl = artifacts_dir / "um6p_if_campus.pkl"
    meta_path = artifacts_dir / "um6p_if_campus_meta.json"
    joblib.dump({"pipeline": pipe, "features": feature_cols, "meta": meta}, pkl)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    logger.info("Saved {}", pkl)

    _export_onnx(pipe, len(feature_cols), artifacts_dir / "um6p_if_campus.onnx")
    return pipe, meta


def _export_onnx(pipeline: Pipeline, n_features: int, out_path: Path) -> Path:
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    onnx_model = convert_sklearn(
        pipeline,
        initial_types=[("input", FloatTensorType([None, n_features]))],
        target_opset={"": 12, "ai.onnx.ml": 3},
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = onnx_model[0] if isinstance(onnx_model, tuple) else onnx_model
    out_path.write_bytes(payload.SerializeToString())
    logger.success("ONNX {} ({} bytes)", out_path, out_path.stat().st_size)
    return out_path


if __name__ == "__main__":
    train_um6p_anomaly()
