"""
pipeline_2_ai/scripts/register_um6p_baseline.py

Log the naive Persistence baseline (predict = load_lag_1h) into MLflow so the
jury / MLOps story can compare LightGBM vs a floor reference on the *same*
UM6P operational window and temporal split as train_um6p_forecast.py.

- Experiment: UM6P-Campus-Energy
- Registered model: um6p-baseline-lag1h (stage Staging — never Production)
- Metrics: WAPE_%, RMSE, MAE, R2 (train + test)

Run (MLflow must be up):
  $env:MLFLOW_TRACKING_URI = "http://localhost:5000"
  python pipeline_2_ai/scripts/register_um6p_baseline.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import mlflow
import mlflow.pyfunc
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.um6p_preprocessing import (  # noqa: E402
    TARGET,
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    merge_benguerir_weather,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DATA_FILE = PROJECT / "data" / "um6p_hourly_timeline.csv"
WEATHER_FILE = PROJECT / "data" / "weather_benguerir.csv"

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
EXPERIMENT = "UM6P-Campus-Energy"
REGISTERED_NAME = os.getenv("UM6P_BASELINE_NAME", "um6p-baseline-lag1h")


def _eval_reg(y_true, y_pred) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0.0)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom else float("nan")
    return {
        "WAPE_%": round(wape, 3),
        "RMSE": round(rmse, 3),
        "MAE": round(mae, 3),
        "R2": round(r2, 4),
    }


class Lag1hBaselineModel(mlflow.pyfunc.PythonModel):
    """Persistence: ŷ_t = load_lag_1h (same feature used in the notebook baseline)."""

    def predict(self, context, model_input):  # noqa: ARG002
        df = model_input if isinstance(model_input, pd.DataFrame) else pd.DataFrame(model_input)
        if "load_lag_1h" not in df.columns:
            raise ValueError("Baseline requires column 'load_lag_1h'")
        return np.maximum(df["load_lag_1h"].to_numpy(dtype=float), 0.0)


def main() -> int:
    if not DATA_FILE.exists():
        print(f"[error] missing data: {DATA_FILE}")
        return 1

    cfg = Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        drop_outage_rows=True,
        drop_all_zero_rows=True,
        use_pole_shares=False,
        keep_zero_indicator=False,
    )
    df = pd.read_csv(DATA_FILE)
    df = merge_benguerir_weather(df, WEATHER_FILE if WEATHER_FILE.exists() else None)
    feat_df, features, report = build_um6p_feature_matrix(df, cfg, for_anomaly=False)

    split = int(0.8 * len(feat_df))
    train, test = feat_df.iloc[:split], feat_df.iloc[split:]
    y_tr, y_te = train[TARGET], test[TARGET]
    pred_tr = train["load_lag_1h"].to_numpy()
    pred_te = test["load_lag_1h"].to_numpy()
    met_tr = _eval_reg(y_tr, pred_tr)
    met_te = _eval_reg(y_te, pred_te)

    print(
        f"[info] Baseline lag_1h | train={len(train)} test={len(test)} "
        f"| WAPE_te={met_te['WAPE_%']}% R2={met_te['R2']}"
    )

    example = test[features].head(3)
    signature = infer_signature(example, Lag1hBaselineModel().predict(None, example))

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    with mlflow.start_run(run_name="UM6P-Baseline-lag1h") as run:
        mlflow.set_tags(
            {
                "model_family": "Baseline",
                "baseline_type": "persistence_lag_1h",
                "role": "floor_reference",
                "served": "false",
            }
        )
        mlflow.log_params(
            {
                "method": "persistence",
                "predictor": "load_lag_1h",
                "n_features_matrix": len(features),
                "operational_start": cfg.operational_start,
                "min_load_kw": cfg.min_load_kw,
                "train_rows": len(train),
                "test_rows": len(test),
                "dropped_outage_rows": report.get("dropped_outage_rows", 0),
            }
        )
        mlflow.log_metrics(
            {
                "WAPE_pct": met_te["WAPE_%"],
                "RMSE": met_te["RMSE"],
                "MAE": met_te["MAE"],
                "R2": met_te["R2"],
                "WAPE_pct_train": met_tr["WAPE_%"],
                "RMSE_train": met_tr["RMSE"],
                "R2_train": met_tr["R2"],
                "gap_WAPE_pp": round(met_te["WAPE_%"] - met_tr["WAPE_%"], 3),
            }
        )
        mlflow.log_dict(
            {
                "description": "Naive persistence: predicted_kwh = load_lag_1h",
                "metrics_test": met_te,
                "metrics_train": met_tr,
                "date_window": {
                    "start": str(feat_df["event_ts"].min()),
                    "end": str(feat_df["event_ts"].max()),
                },
                "split": {"train": len(train), "test": len(test), "ratio": 0.8},
            },
            "um6p_baseline_meta.json",
        )
        mlflow.pyfunc.log_model(
            artifact_path="baseline-model",
            python_model=Lag1hBaselineModel(),
            signature=signature,
            input_example=example,
            registered_model_name=REGISTERED_NAME,
        )
        run_id = run.info.run_id

    client = MlflowClient(TRACKING_URI)
    versions = client.search_model_versions(f"name='{REGISTERED_NAME}'")
    latest = max(versions, key=lambda mv: int(mv.version))
    # Keep Staging only — Production stays LightGBM (served API).
    if latest.current_stage != "Staging":
        client.transition_model_version_stage(
            name=REGISTERED_NAME,
            version=latest.version,
            stage="Staging",
            archive_existing_versions=False,
        )

    print(f"[ok] logged baseline run {run_id}")
    print(f"[ok] {REGISTERED_NAME} v{latest.version} -> Staging")
    print(f"     test metrics={met_te}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
