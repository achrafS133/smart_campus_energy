"""
pipeline_2_ai/training/train_xgboost.py

Trains XGBoost on the 23-feature matrix with MLflow tracking.
Registers best model in MLflow Model Registry under 'Production' stage.
"""

from pathlib import Path

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from loguru import logger

# ── Config ────────────────────────────────────────────────────────────────────
MLFLOW_URI     = "http://localhost:5000"
EXPERIMENT     = "ASHRAE-Energy-Prediction"
MODEL_NAME     = "ashrae-xgboost-elec"
DATA_FILE      = Path("data/features_train.parquet")
N_SPLITS       = 5

FEATURES = [
    "hour_sin", "hour_cos", "dow_sin", "dow_cos",
    "month_sin", "month_cos", "is_weekend", "is_holiday",
    "lag_1h", "lag_24h", "lag_168h",
    "rolling_mean_24h", "rolling_std_24h",
    "rolling_mean_168h", "rolling_std_168h",
    "air_temperature", "dew_temperature", "wind_speed",
    "cloud_coverage", "sea_level_pressure",
    "HDD", "CDD", "temp_x_hour", "square_feet",
]
TARGET = "reading_kwh"

PARAMS = {
    "n_estimators":     1000,
    "max_depth":        6,
    "learning_rate":    0.05,
    "subsample":        0.8,
    "colsample_bytree": 0.8,
    "reg_alpha":        0.1,
    "reg_lambda":       1.0,
    "min_child_weight": 3,
    "tree_method":      "hist",
    "random_state":     42,
    "n_jobs":           -1,
    "early_stopping_rounds": 50,
}


def metrics(y_true, y_pred, min_kwh: float = 1.0) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(np.mean(np.abs(y_true - y_pred)))
    denom = np.sum(np.abs(y_true))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom > 0 else float("nan")
    mask = y_true > min_kwh
    mape = (
        float(mean_absolute_percentage_error(y_true[mask], y_pred[mask]) * 100)
        if mask.any()
        else float("nan")
    )
    return {"MAPE": round(mape, 4), "WAPE": round(wape, 4), "RMSE": round(rmse, 4), "MAE": round(mae, 4)}


def train():
    if not DATA_FILE.exists():
        logger.error("Run feature_engineering.py first.")
        raise SystemExit(1)

    df = pd.read_parquet(DATA_FILE).sort_values("hour_ts")
    X, y = df[FEATURES].values, df[TARGET].values
    logger.info("Dataset: {:,} samples × {} features", len(df), len(FEATURES))

    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)

    fold_wapes = []
    tscv = TimeSeriesSplit(n_splits=N_SPLITS)

    with mlflow.start_run(run_name="XGBoost-baseline") as run:
        mlflow.log_params({k: v for k, v in PARAMS.items() if k != "early_stopping_rounds"})
        mlflow.log_param("n_features", len(FEATURES))
        mlflow.log_param("n_samples", len(df))

        for fold, (tr_idx, val_idx) in enumerate(tscv.split(X)):
            X_tr, X_val = X[tr_idx], X[val_idx]
            y_tr, y_val = y[tr_idx], y[val_idx]

            m = xgb.XGBRegressor(**PARAMS)
            m.fit(X_tr, y_tr,
                  eval_set=[(X_val, y_val)],
                  verbose=False)

            preds = m.predict(X_val)
            met   = metrics(y_val, preds)
            fold_wapes.append(met["WAPE"])
            mlflow.log_metrics({f"fold{fold+1}_{k}": v for k, v in met.items()})
            logger.info("Fold {} | WAPE={:.2f}% MAPE={:.2f}% RMSE={:.2f}", fold + 1, met["WAPE"], met["MAPE"], met["RMSE"])

        # Average metrics
        avg = {
            "cv_WAPE": round(float(np.mean(fold_wapes)), 4),
            "cv_WAPE_std": round(float(np.std(fold_wapes)), 4),
        }
        mlflow.log_metrics(avg)

        # Final model on all data
        final_params = {k: v for k, v in PARAMS.items() if k != "early_stopping_rounds"}
        final = xgb.XGBRegressor(**final_params)
        final.fit(X, y, verbose=False)

        sig = mlflow.models.infer_signature(pd.DataFrame(X, columns=FEATURES),
                                            final.predict(X))
        mlflow.sklearn.log_model(
            final,
            artifact_path="model",
            registered_model_name=MODEL_NAME,
            signature=sig,
        )

        # Promote to Production
        client = mlflow.tracking.MlflowClient()
        latest = client.get_latest_versions(MODEL_NAME, stages=["None"])
        if latest:
            client.transition_model_version_stage(
                name=MODEL_NAME,
                version=latest[0].version,
                stage="Production",
            )

        logger.success(
            "Run {} | cv_WAPE={:.2f}% ± {:.2f}%",
            run.info.run_id[:8], avg["cv_WAPE"], avg["cv_WAPE_std"]
        )


if __name__ == "__main__":
    train()
