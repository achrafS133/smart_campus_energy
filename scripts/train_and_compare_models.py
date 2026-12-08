#!/usr/bin/env python3
"""Extended model comparison — CV temporelle, 8+ algorithmes, export métriques + modèles."""

from __future__ import annotations

import json
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    median_absolute_error,
    r2_score,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "apps" / "ml-api" / "data"
ARTIFACTS = ROOT / "apps" / "ml-api" / "pipeline_2_ai" / "artifacts"
EDA = ROOT / "platform" / "eda"
DELIV = ROOT / "deliverables" / "reports"
for p in (ARTIFACTS, EDA, DELIV):
    p.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
    "is_weekend", "is_holiday", "lag_1h", "lag_24h", "lag_168h",
    "rolling_mean_24h", "rolling_std_24h", "rolling_mean_168h", "rolling_std_168h",
    "air_temperature", "dew_temperature", "wind_speed", "cloud_coverage",
    "sea_level_pressure", "HDD", "CDD", "temp_x_hour", "square_feet",
]
TARGET = "reading_kwh"
MAX_SAMPLES = 80_000
N_SPLITS = 3
MIN_KWH = 1.0


def eval_regression(y_true, y_pred, min_kwh: float = MIN_KWH) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    medae = float(median_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    bias = float(np.mean(y_pred - y_true))
    denom = np.sum(np.abs(y_true))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom > 0 else float("nan")
    mask = y_true > min_kwh
    mape = (
        float(mean_absolute_percentage_error(y_true[mask], y_pred[mask]) * 100)
        if mask.any()
        else float("nan")
    )
    smape_denom = np.abs(y_true) + np.abs(y_pred)
    smape = float(np.mean(2 * np.abs(y_pred - y_true) / np.maximum(smape_denom, 1e-9)) * 100)
    return {
        "MAPE": round(mape, 3),
        "WAPE": round(wape, 3),
        "RMSE": round(rmse, 3),
        "MAE": round(mae, 3),
        "MedAE": round(medae, 3),
        "R2": round(r2, 4),
        "sMAPE": round(smape, 3),
        "Bias": round(bias, 3),
    }


METRIC_COLS = ["MAPE", "WAPE", "RMSE", "MAE", "MedAE", "R2", "sMAPE", "Bias"]


def baseline_lag(X_val, lag_idx: int) -> np.ndarray:
    return np.maximum(X_val[:, lag_idx], 0)


def cross_validate(name: str, train_fn, X, y) -> tuple[pd.DataFrame, dict]:
    tscv = TimeSeriesSplit(n_splits=N_SPLITS)
    folds = []
    train_secs, infer_ms = [], []
    lag_1h = FEATURES.index("lag_1h")
    lag_24h = FEATURES.index("lag_24h")
    lag_168h = FEATURES.index("lag_168h")
    roll_24 = FEATURES.index("rolling_mean_24h")

    for fold, (tr, val) in enumerate(tscv.split(X)):
        t0 = time.perf_counter()
        if train_fn is None:
            if name == "Moving Avg 24h":
                pred = np.maximum(X[val][:, roll_24], 0)
            elif name == "Seasonal Naive (168h)":
                pred = baseline_lag(X[val], lag_168h)
            else:
                pred = baseline_lag(X[val], lag_1h)
            model = None
        else:
            model, pred = train_fn(X[tr], y[tr], X[val], y[val])
        train_secs.append(time.perf_counter() - t0)

        n_infer = min(1000, len(val))
        t1 = time.perf_counter()
        if model is not None:
            _ = model.predict(X[val][:n_infer])
        infer_ms.append((time.perf_counter() - t1) / n_infer * 1000)

        met = eval_regression(y[val], pred)
        met.update({"fold": fold + 1, "model": name})
        folds.append(met)
        print(f"  {name} fold {fold+1}: MAPE={met['MAPE']}% R2={met['R2']}")

    df_folds = pd.DataFrame(folds)
    summary = {c: round(float(df_folds[c].mean()), 3) for c in METRIC_COLS}
    summary.update({
        "model": name,
        "train_time_s": round(float(np.mean(train_secs)), 2),
        "infer_latency_ms": round(float(np.mean(infer_ms)), 3),
    })
    return df_folds, summary


def train_ridge(X_tr, y_tr, X_val, y_val):
    pipe = Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0, random_state=42))])
    pipe.fit(X_tr, y_tr)
    return pipe, np.maximum(pipe.predict(X_val), 0)


def train_elasticnet(X_tr, y_tr, X_val, y_val):
    pipe = Pipeline([("s", StandardScaler()), ("m", ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=2000, random_state=42))])
    pipe.fit(X_tr, y_tr)
    return pipe, np.maximum(pipe.predict(X_val), 0)


def train_rf(X_tr, y_tr, X_val, y_val):
    m = RandomForestRegressor(n_estimators=80, max_depth=10, min_samples_leaf=8, random_state=42, n_jobs=-1)
    m.fit(X_tr, y_tr)
    return m, np.maximum(m.predict(X_val), 0)


def train_extratrees(X_tr, y_tr, X_val, y_val):
    m = ExtraTreesRegressor(n_estimators=80, max_depth=10, min_samples_leaf=8, random_state=42, n_jobs=-1)
    m.fit(X_tr, y_tr)
    return m, np.maximum(m.predict(X_val), 0)


def train_gbr(X_tr, y_tr, X_val, y_val):
    m = GradientBoostingRegressor(n_estimators=80, max_depth=5, learning_rate=0.08, random_state=42)
    m.fit(X_tr, y_tr)
    return m, np.maximum(m.predict(X_val), 0)


def train_xgb(X_tr, y_tr, X_val, y_val):
    m = xgb.XGBRegressor(
        n_estimators=120, max_depth=5, learning_rate=0.08, subsample=0.8,
        colsample_bytree=0.8, random_state=42, n_jobs=-1, tree_method="hist",
    )
    m.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], verbose=False)
    return m, np.maximum(m.predict(X_val), 0)


def train_lgbm(X_tr, y_tr, X_val, y_val):
    m = lgb.LGBMRegressor(
        n_estimators=120, max_depth=5, learning_rate=0.08, subsample=0.8,
        colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1,
    )
    m.fit(X_tr, y_tr, eval_set=[(X_val, y_val)])
    return m, np.maximum(m.predict(X_val), 0)


MODEL_REGISTRY = [
    ("Persistence (lag 1h)", None),
    ("Moving Avg 24h", None),
    ("Seasonal Naive (168h)", None),
    ("Ridge", train_ridge),
    ("ElasticNet", train_elasticnet),
    ("Random Forest", train_rf),
    ("Extra Trees", train_extratrees),
    ("Gradient Boosting", train_gbr),
    ("XGBoost", train_xgb),
    ("LightGBM", train_lgbm),
]


def main() -> int:
    feat = pd.read_parquet(DATA / "features_train.parquet").sort_values("hour_ts").reset_index(drop=True)
    if MAX_SAMPLES and len(feat) > MAX_SAMPLES:
        feat = feat.iloc[-MAX_SAMPLES:].reset_index(drop=True)
    X, y = feat[FEATURES].values, feat[TARGET].values
    print(f"[data] {len(feat):,} samples")

    all_folds, summaries = [], []
    for name, fn in MODEL_REGISTRY:
        print(f"\n=== {name} ===")
        folds, summary = cross_validate(name, fn, X, y)
        all_folds.append(folds)
        summaries.append(summary)

    comparison = pd.DataFrame(summaries).set_index("model").sort_values("MAPE")
    folds_df = pd.concat(all_folds, ignore_index=True)

    comparison.to_csv(EDA / "model_comparison_metrics.csv")
    comparison.to_csv(DELIV / "model_comparison_metrics.csv")
    folds_df.to_csv(EDA / "model_comparison_folds.csv")
    payload = {
        "n_samples": int(len(feat)),
        "n_splits": N_SPLITS,
        "models": comparison.reset_index().to_dict(orient="records"),
        "folds": folds_df.to_dict(orient="records"),
    }
    (EDA / "model_comparison_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Train final XGBoost for charts
    import joblib
    final_xgb = xgb.XGBRegressor(
        n_estimators=200, max_depth=6, learning_rate=0.05, random_state=42, n_jobs=-1, tree_method="hist",
    )
    final_xgb.fit(X, y, verbose=False)
    joblib.dump(final_xgb, ARTIFACTS / "xgboost_model.pkl")
    imp = pd.DataFrame({"feature": FEATURES, "importance": final_xgb.feature_importances_}).sort_values(
        "importance", ascending=False
    )
    imp.to_csv(ARTIFACTS / "feature_importance.csv", index=False)
    imp.to_csv(EDA / "feature_importance.csv", index=False)

    print(f"\n[done] {len(comparison)} models — best MAPE: {comparison['MAPE'].min():.2f}% ({comparison.index[0]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
