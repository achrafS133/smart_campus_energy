"""
pipeline_2_ai/scripts/register_um6p_anomaly.py

Register the served UM6P Isolation Forest anomaly model into MLflow
(`um6p-anomaly-if`, Production stage).

Run (MLflow server must be up):
  python pipeline_2_ai/scripts/register_um6p_anomaly.py

Exit codes:
    0  registered and promoted to Production
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT = Path(__file__).resolve().parents[2]
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
EXPERIMENT = "UM6P-Campus-Energy"
REGISTERED_NAME = os.getenv("UM6P_ANOMALY_REGISTER_NAME", "um6p-anomaly-if")
PKL_PATH = ARTIFACTS / "um6p_if_campus.pkl"
META_PATH = ARTIFACTS / "um6p_if_campus_meta.json"


def main() -> int:
    if not PKL_PATH.exists():
        raise FileNotFoundError(
            "No UM6P anomaly bundle found. Train first:\n"
            "  python pipeline_2_ai/training/train_um6p_anomaly.py\n"
            f"Expected: {PKL_PATH}"
        )

    bundle = joblib.load(PKL_PATH)
    pipeline = bundle["pipeline"] if isinstance(bundle, dict) else bundle
    features = bundle.get("features", []) if isinstance(bundle, dict) else []
    meta = bundle.get("meta", {}) if isinstance(bundle, dict) else {}
    if META_PATH.exists() and not meta:
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    print(f"[info] registering {PKL_PATH.name} -> {REGISTERED_NAME}")

    with mlflow.start_run(run_name=f"{REGISTERED_NAME}-register") as run:
        mlflow.set_tags(
            {
                "dataset": "UM6P Benguerir digital twin",
                "model_family": "IsolationForest",
                "served_artifact": PKL_PATH.name,
            }
        )
        mlflow.log_params(
            {
                "n_features": len(features),
                "contamination": meta.get("contamination"),
                "n_estimators": meta.get("n_estimators"),
            }
        )
        for key in ("anomaly_rate", "n_anomalies", "mean_load_normal", "mean_load_anomaly"):
            val = meta.get(key)
            if val is not None:
                try:
                    mlflow.log_metric(key, float(val))
                except (TypeError, ValueError):
                    pass

        mlflow.sklearn.log_model(
            sk_model=pipeline,
            artifact_path="anomaly-model",
            registered_model_name=REGISTERED_NAME,
        )
        print(f"[ok] logged model in run {run.info.run_id}")

    client = mlflow.tracking.MlflowClient()
    versions = client.search_model_versions(f"name='{REGISTERED_NAME}'")
    latest = max(versions, key=lambda mv: int(mv.version))
    client.transition_model_version_stage(
        name=REGISTERED_NAME,
        version=latest.version,
        stage="Production",
        archive_existing_versions=True,
    )
    print(f"[ok] {REGISTERED_NAME} v{latest.version} -> Production")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
