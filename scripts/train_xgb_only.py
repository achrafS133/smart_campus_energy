#!/usr/bin/env python3
"""Build features + train XGBoost (no PyTorch/LSTM)."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import holidays
import joblib
import mlflow
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit

PROJECT = Path(__file__).resolve().parents[1] / "apps" / "ml-api"
DATA = PROJECT / "data"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts"
EDA = Path(__file__).resolve().parents[1] / "platform" / "eda"
ARTIFACTS.mkdir(parents=True, exist_ok=True)
os.chdir(PROJECT)

MLFLOW_URI = "http://localhost:5000"
MAX_BUILDINGS = 20
T_REF = 18.3
FEATURES = [
    "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
    "is_weekend", "is_holiday", "lag_1h", "lag_24h", "lag_168h",
    "rolling_mean_24h", "rolling_std_24h", "rolling_mean_168h", "rolling_std_168h",
    "air_temperature", "dew_temperature", "wind_speed", "cloud_coverage",
    "sea_level_pressure", "HDD", "CDD", "temp_x_hour", "square_feet",
]
TARGET = "reading_kwh"
WEATHER_COLS = ["air_temperature", "dew_temperature", "wind_speed", "cloud_coverage", "sea_level_pressure"]


def build_gold() -> pd.DataFrame:
    out = DATA / "gold_export.parquet"
    if out.exists():
        df = pd.read_parquet(out)
        print(f"[gold] cache {len(df):,} rows")
        return df

    buildings = pd.read_csv(DATA / "building_metadata.csv")
    keep = buildings["building_id"].head(MAX_BUILDINGS).tolist()
    buildings = buildings[buildings["building_id"].isin(keep)]
    weather = pd.read_csv(DATA / "weather_train.csv", parse_dates=["timestamp"])
    weather["hour_ts"] = weather["timestamp"].dt.floor("h")

    parts = []
    for chunk in pd.read_csv(
        DATA / "train.csv", chunksize=500_000,
        usecols=["building_id", "meter", "timestamp", "meter_reading"],
    ):
        elec = chunk[(chunk["meter"] == 0) & chunk["building_id"].isin(keep)]
        if len(elec):
            parts.append(elec)
    df = pd.concat(parts, ignore_index=True)
    df["hour_ts"] = pd.to_datetime(df["timestamp"]).dt.floor("h")
    df = df.merge(buildings[["building_id", "site_id", "primary_use", "square_feet"]], on="building_id")
    gold = df.groupby(["building_id", "site_id", "hour_ts", "primary_use", "square_feet"], as_index=False).agg(avg_kwh=("meter_reading", "sum"))
    gold["hour_of_day"] = gold["hour_ts"].dt.hour
    gold["day_of_week"] = gold["hour_ts"].dt.dayofweek + 1
    gold["month_of_year"] = gold["hour_ts"].dt.month
    wcols = ["site_id", "hour_ts", "air_temperature", "cloud_coverage", "dew_temperature", "sea_level_pressure", "wind_speed"]
    gold = gold.merge(weather[wcols], on=["site_id", "hour_ts"], how="left")
    gold["HDD"] = (T_REF - gold["air_temperature"]).clip(lower=0)
    gold["CDD"] = (gold["air_temperature"] - T_REF).clip(lower=0)
    gold.to_parquet(out, index=False)
    print(f"[gold] saved {len(gold):,} rows")
    return gold


def cyclic_encode(series: pd.Series, period: float):
    angle = 2 * math.pi * series / period
    return np.sin(angle), np.cos(angle)


def build_features(gold: pd.DataFrame) -> pd.DataFrame:
    out = DATA / "features_train.parquet"
    if out.exists():
        feat = pd.read_parquet(out)
        print(f"[features] cache {len(feat):,} rows")
        return feat

    df = gold.copy().sort_values(["building_id", "hour_ts"])
    df["hour_sin"], df["hour_cos"] = cyclic_encode(df["hour_of_day"], 24)
    df["dow_sin"], df["dow_cos"] = cyclic_encode(df["day_of_week"], 7)
    df["month_sin"], df["month_cos"] = cyclic_encode(df["month_of_year"], 12)
    df["is_weekend"] = df["day_of_week"].isin([1, 7]).astype(int)
    us_h = holidays.US(years=df["hour_ts"].dt.year.unique().tolist())
    df["is_holiday"] = df["hour_ts"].dt.date.astype(str).isin([str(d) for d in us_h]).astype(int)
    grp = df.groupby("building_id")["avg_kwh"]
    df["lag_1h"] = grp.shift(1)
    df["lag_24h"] = grp.shift(24)
    df["lag_168h"] = grp.shift(168)
    df["rolling_mean_24h"] = grp.transform(lambda x: x.shift(1).rolling(24, min_periods=1).mean())
    df["rolling_std_24h"] = grp.transform(lambda x: x.shift(1).rolling(24, min_periods=1).std().fillna(0))
    df["rolling_mean_168h"] = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).mean())
    df["rolling_std_168h"] = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).std().fillna(0))
    for col in WEATHER_COLS:
        df[col] = df.groupby("site_id")[col].transform(lambda s: s.ffill().bfill()).fillna(df[col].median())
    df["temp_x_hour"] = df["air_temperature"] * df["hour_of_day"]
    df["reading_kwh"] = df["avg_kwh"]
    feat = df[["building_id", "hour_ts"] + FEATURES + [TARGET]].dropna(subset=["lag_1h", TARGET] + FEATURES)
    feat.to_parquet(out, index=False)
    print(f"[features] saved {len(feat):,} rows")
    return feat


def eval_metrics(y_true, y_pred) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0)
    mask = y_true > 1.0
    mape = float(mean_absolute_percentage_error(y_true[mask], y_pred[mask]) * 100) if mask.any() else float("nan")
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return {"MAPE": round(mape, 2), "RMSE": round(rmse, 2)}


def train_xgb(feat: pd.DataFrame) -> xgb.XGBRegressor:
    params = {"n_estimators": 300, "max_depth": 6, "learning_rate": 0.05, "subsample": 0.8,
              "colsample_bytree": 0.8, "random_state": 42, "n_jobs": -1, "tree_method": "hist"}
    X, y = feat[FEATURES].values, feat[TARGET].values
    tscv = TimeSeriesSplit(n_splits=3)
    fold_metrics = []
    for fold, (tr, val) in enumerate(tscv.split(X)):
        m = xgb.XGBRegressor(**params)
        m.fit(X[tr], y[tr], eval_set=[(X[val], y[val])], verbose=False)
        met = eval_metrics(y[val], m.predict(X[val]))
        fold_metrics.append(met)
        print(f"  fold {fold+1}: MAPE={met['MAPE']}% RMSE={met['RMSE']}")

    final = xgb.XGBRegressor(**params)
    final.fit(X, y, verbose=False)
    joblib.dump(final, ARTIFACTS / "xgboost_model.pkl")

    imp = pd.DataFrame({"feature": FEATURES, "importance": final.feature_importances_}).sort_values("importance", ascending=False)
    imp.to_csv(ARTIFACTS / "feature_importance.csv", index=False)
    EDA.mkdir(parents=True, exist_ok=True)
    imp.to_csv(EDA / "feature_importance.csv", index=False)
    (EDA / "xgboost_eval_metrics.json").write_text(json.dumps({"folds": fold_metrics, "n_samples": len(feat)}, indent=2), encoding="utf-8")

    try:
        mlflow.set_tracking_uri(MLFLOW_URI)
        mlflow.set_experiment("ASHRAE-Energy-Prediction")
        with mlflow.start_run(run_name="XGBoost-rapport"):
            mlflow.log_params(params)
            mlflow.log_metric("MAPE_avg", float(np.mean([f["MAPE"] for f in fold_metrics])))
            mlflow.sklearn.log_model(final, "model", registered_model_name="ashrae-xgboost-elec")
        print("[mlflow] logged")
    except Exception as exc:
        print(f"[mlflow] skipped: {exc}")

    return final


def main():
    gold = build_gold()
    feat = build_features(gold)
    train_xgb(feat)
    print("[done] xgboost_model.pkl ready")


if __name__ == "__main__":
    main()
