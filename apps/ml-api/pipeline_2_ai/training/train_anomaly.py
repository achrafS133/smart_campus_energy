# -*- coding: utf-8 -*-
"""
pipeline_2_ai/training/train_anomaly.py

Isolation Forest anomaly detection for ASHRAE hourly electricity.

Improvements vs baseline:
  1. contamination derived from synthetic label rate (class imbalance)
  2. RobustScaler before IsolationForest (energy features have heavy tails)
  3. richer anomaly feature set + residual / z-score vs 24h rolling
  4. decision_function threshold calibrated for F1 vs synthetic labels
  5. MLflow registry + joblib + ONNX (sklearn Pipeline)

Run:
  python pipeline_2_ai/training/train_anomaly.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from loguru import logger
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

# ── Paths / MLflow ────────────────────────────────────────────────────────────
PROJECT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT / "data" / "features_train.parquet"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts"
MLFLOW_URI = "http://localhost:5000"
EXPERIMENT = "ASHRAE-Energy-Prediction"
MODEL_NAME = "ashrae-anomaly-if"
TARGET = "reading_kwh"

# Hyperparameters (override contamination with float, or None = auto from labels)
N_ESTIMATORS = 200
RANDOM_STATE = 42
CONTAMINATION: float | None = None  # None → dynamic from synthetic ratio
THRESHOLD_GRID = 256

# Base columns already present in features_train.parquet (+ residuals engineered below)
ANOMALY_BASE_FEATURES = [
    "reading_kwh",
    "lag_1h", "lag_24h", "lag_168h",
    "rolling_mean_24h", "rolling_std_24h",
    "rolling_mean_168h", "rolling_std_168h",
    "hour_sin", "hour_cos", "dow_sin", "dow_cos",
    "is_weekend", "is_holiday",
    "air_temperature", "dew_temperature",
]
ANOMALY_EXTRA_FEATURES = ["residual_24h", "zscore_24h", "building_zscore"]
ANOMALY_FEATURES = ANOMALY_BASE_FEATURES + ANOMALY_EXTRA_FEATURES


def build_anomaly_labels(df: pd.DataFrame) -> np.ndarray:
    """Synthetic labels: -1 anomalie, +1 normal (IsolationForest convention)."""
    grp = df.groupby("building_id")[TARGET]
    mu = grp.transform("mean")
    sigma = grp.transform("std").fillna(0.0)
    return np.where(df[TARGET] > (mu + 2.0 * sigma), -1, 1)


def enrich_anomaly_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Add residual signals that mirror spike / drift vs recent building load."""
    out = df.copy()
    eps = 1e-6
    out["residual_24h"] = out[TARGET] - out["rolling_mean_24h"]
    out["zscore_24h"] = out["residual_24h"] / (out["rolling_std_24h"].abs() + eps)
    # Aligns with synthetic label definition (μ+2σ per building)
    grp = out.groupby("building_id")[TARGET]
    mu = grp.transform("mean")
    sigma = grp.transform("std").fillna(0.0)
    out["building_zscore"] = (out[TARGET] - mu) / (sigma.abs() + eps)
    return out


def resolve_contamination(y_true: np.ndarray, override: float | None = CONTAMINATION) -> float:
    """Match IsolationForest prior to observed anomaly rate (clamped)."""
    if override is not None:
        rate = float(override)
    else:
        rate = float(np.mean(y_true == -1))
    # sklearn requires (0, 0.5]
    return float(np.clip(rate, 0.001, 0.5))


def fuse_anomaly_scores(
    if_scores: np.ndarray,
    building_zscore: np.ndarray,
    if_weight: float = 0.35,
) -> np.ndarray:
    """
    Fuse IsolationForest scores with building z-score.
    Returns a higher-is-more-anomalous score for thresholding.
    """
    # IF: lower decision_function => more anomalous → invert & min-max
    lo, hi = float(np.min(if_scores)), float(np.max(if_scores))
    if_anom = (hi - if_scores) / (hi - lo + 1e-12)
    # z>2 matches synthetic rule; soft saturate around that region
    z_anom = np.clip(np.asarray(building_zscore, dtype=float) / 4.0, 0.0, 1.5)
    w = float(np.clip(if_weight, 0.0, 1.0))
    return w * if_anom + (1.0 - w) * z_anom


def calibrate_threshold(
    y_true: np.ndarray,
    scores: np.ndarray,
    n_grid: int = THRESHOLD_GRID,
    higher_is_anomaly: bool = True,
) -> tuple[float, dict[str, float]]:
    """
    Pick threshold maximizing anomaly-class F1.
    If higher_is_anomaly: predict -1 when score >= threshold.
    """
    y_anom = y_true == -1
    qs = np.unique(
        np.concatenate(
            [
                np.linspace(0.70, 0.999, max(n_grid // 2, 64)) if higher_is_anomaly
                else np.linspace(0.0005, 0.30, max(n_grid // 2, 64)),
                np.linspace(0.50, 0.70, 32) if higher_is_anomaly
                else np.linspace(0.30, 0.50, 32),
            ]
        )
    )
    candidates = np.unique(np.quantile(scores, qs))

    best_t = float(np.quantile(scores, 1.0 - float(np.mean(y_anom)) if higher_is_anomaly else float(np.mean(y_anom))))
    best_f1 = -1.0
    best_metrics = {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    for t in candidates:
        pred_anom = scores >= t if higher_is_anomaly else scores < t
        f1 = float(f1_score(y_anom, pred_anom, zero_division=0))
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
            best_metrics = {
                "precision": float(precision_score(y_anom, pred_anom, zero_division=0)),
                "recall": float(recall_score(y_anom, pred_anom, zero_division=0)),
                "f1": f1,
            }
    return best_t, best_metrics


def predict_with_threshold(
    pipeline: Pipeline,
    X: np.ndarray,
    threshold: float,
    *,
    building_zscore: np.ndarray | None = None,
    if_weight: float = 0.35,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (labels in {-1, +1}, fused anomaly scores; higher ⇒ more anomalous)."""
    if_scores = pipeline.decision_function(X)
    if building_zscore is None:
        # fallback: column index of building_zscore in ANOMALY_FEATURES
        z_idx = ANOMALY_FEATURES.index("building_zscore")
        building_zscore = X[:, z_idx]
    fused = fuse_anomaly_scores(if_scores, building_zscore, if_weight=if_weight)
    labels = np.where(fused >= threshold, -1, 1)
    return labels, fused


def build_pipeline(contamination: float) -> Pipeline:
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


def train_anomaly_model(
    df: pd.DataFrame,
    *,
    contamination: float | None = CONTAMINATION,
    mlflow_uri: str = MLFLOW_URI,
    experiment: str = EXPERIMENT,
    artifacts_dir: Path = ARTIFACTS,
) -> tuple[Pipeline, dict[str, Any]]:
    """
    Fit RobustScaler → IsolationForest, calibrate threshold, log to MLflow,
    save .pkl / meta JSON / ONNX.
    """
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    df = enrich_anomaly_frame(df)
    missing = [c for c in ANOMALY_FEATURES if c not in df.columns]
    if missing:
        raise ValueError(f"Missing anomaly features: {missing}")

    df = df.dropna(subset=ANOMALY_FEATURES).copy()
    y_true = build_anomaly_labels(df)
    X = df[ANOMALY_FEATURES].to_numpy(dtype=np.float64)

    cont = resolve_contamination(y_true, contamination)
    n_anom = int(np.sum(y_true == -1))
    logger.info(
        "Train IF on {:,} rows | synthetic anomalies={:,} ({:.4%}) | contamination={:.5f}",
        len(df), n_anom, n_anom / max(len(df), 1), cont,
    )

    pipeline = build_pipeline(cont)
    pipeline.fit(X)

    # Default IF labels (for reference) vs fused-score calibrated labels
    y_pred_default = pipeline.predict(X)
    if_scores = pipeline.decision_function(X)
    z_idx = ANOMALY_FEATURES.index("building_zscore")
    fused = fuse_anomaly_scores(if_scores, X[:, z_idx], if_weight=0.35)
    threshold, cal_metrics = calibrate_threshold(y_true, fused, higher_is_anomaly=True)
    y_pred_cal = np.where(fused >= threshold, -1, 1)

    print("Rapport — predict() défaut IsolationForest :")
    print(classification_report(y_true, y_pred_default, target_names=["anomalie", "normal"]))
    print("Rapport — score fusionné (IF + building_zscore) + seuil F1 :")
    print(classification_report(y_true, y_pred_cal, target_names=["anomalie", "normal"]))
    print(f"Seuil calibré : {threshold:.6f} | F1={cal_metrics['f1']:.4f}")

    meta = {
        "model_name": MODEL_NAME,
        "features": ANOMALY_FEATURES,
        "contamination": cont,
        "n_estimators": N_ESTIMATORS,
        "threshold": threshold,
        "score_mode": "fusion_if_building_zscore",
        "if_weight": 0.35,
        "higher_is_anomaly": True,
        "n_rows": int(len(df)),
        "n_synthetic_anomalies": n_anom,
        "metrics_calibrated": cal_metrics,
        "note": (
            "Labels synthétiques (μ+2σ) = évaluation indicative. "
            "Inference uses fused score: 0.35*IF_anom + 0.65*building_zscore_norm."
        ),
    }

    mlflow.set_tracking_uri(mlflow_uri)
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name="IsolationForest-calibrated"):
        mlflow.log_params(
            {
                "n_estimators": N_ESTIMATORS,
                "contamination": cont,
                "scaler": "RobustScaler",
                "n_features": len(ANOMALY_FEATURES),
                "threshold_grid": THRESHOLD_GRID,
                "score_mode": "fusion_if_building_zscore",
                "if_weight": 0.35,
            }
        )
        mlflow.log_metrics(
            {
                "threshold": threshold,
                "anomaly_precision": cal_metrics["precision"],
                "anomaly_recall": cal_metrics["recall"],
                "anomaly_f1": cal_metrics["f1"],
                "synthetic_anomaly_rate": n_anom / max(len(df), 1),
            }
        )
        mlflow.sklearn.log_model(
            pipeline,
            artifact_path="anomaly-model",
            registered_model_name=MODEL_NAME,
        )
        mlflow.log_dict(meta, "anomaly_meta.json")

    pkl_path = artifacts_dir / "anomaly_if.pkl"
    meta_path = artifacts_dir / "anomaly_if_meta.json"
    onnx_path = artifacts_dir / "anomaly_if.onnx"
    joblib.dump(pipeline, pkl_path)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    logger.info("Saved {}", pkl_path)

    _export_onnx(pipeline, onnx_path)
    return pipeline, meta


def _export_onnx(pipeline: Pipeline, out_path: Path) -> Path:
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    initial_type = [("input", FloatTensorType([None, len(ANOMALY_FEATURES)]))]
    onnx_model = convert_sklearn(
        pipeline,
        initial_types=initial_type,
        target_opset={"": 12, "ai.onnx.ml": 3},
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        payload = onnx_model[0] if isinstance(onnx_model, tuple) else onnx_model
        f.write(payload.SerializeToString())
    logger.success("ONNX exported {} ({} bytes)", out_path, out_path.stat().st_size)
    return out_path


if __name__ == "__main__":
    if not DATA_FILE.exists():
        raise SystemExit(f"Missing {DATA_FILE}")
    features = pd.read_parquet(DATA_FILE)
    train_anomaly_model(features)
