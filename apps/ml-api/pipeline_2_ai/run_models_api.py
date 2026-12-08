# -*- coding: utf-8 -*-
"""Run models_api.ipynb logic from terminal (same steps as the notebook)."""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import holidays
import httpx
import joblib
import mlflow
import mlflow.pytorch
import mlflow.sklearn
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import xgboost as xgb
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    classification_report,
    f1_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    precision_score,
    recall_score,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler
from torch.utils.data import DataLoader, Dataset

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "data"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts"
SERVING = PROJECT / "pipeline_2_ai" / "serving"
ARTIFACTS.mkdir(parents=True, exist_ok=True)

MLFLOW_URI = "http://localhost:5000"
API_URL = "http://localhost:8000"
EXPERIMENT = "ASHRAE-Energy-Prediction"
MAX_BUILDINGS = 50
T_REF = 18.3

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
WEATHER_COLS = [
    "air_temperature", "dew_temperature", "wind_speed",
    "cloud_coverage", "sea_level_pressure",
]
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
# None → contamination = synthetic anomaly rate (~0.009)
ANOMALY_CONTAMINATION: float | None = None


def build_gold(max_buildings: int = MAX_BUILDINGS) -> pd.DataFrame:
    out = DATA / "gold_export.parquet"
    if out.exists():
        df = pd.read_parquet(out)
        print(f"[gold] cache {out} ({len(df):,} rows)")
        return df

    buildings = pd.read_csv(DATA / "building_metadata.csv")
    if max_buildings > 0:
        keep = buildings["building_id"].head(max_buildings).tolist()
        buildings = buildings[buildings["building_id"].isin(keep)]
        print(f"[gold] sample {len(buildings)} buildings")

    weather = pd.read_csv(DATA / "weather_train.csv", parse_dates=["timestamp"])
    weather["hour_ts"] = weather["timestamp"].dt.floor("h")

    parts = []
    for chunk in pd.read_csv(
        DATA / "train.csv",
        chunksize=500_000,
        usecols=["building_id", "meter", "timestamp", "meter_reading"],
    ):
        elec = chunk[chunk["meter"] == 0].copy()
        if max_buildings > 0:
            elec = elec[elec["building_id"].isin(buildings["building_id"])]
        if len(elec):
            parts.append(elec)

    df = pd.concat(parts, ignore_index=True)
    df["hour_ts"] = pd.to_datetime(df["timestamp"]).dt.floor("h")
    df = df.merge(
        buildings[["building_id", "site_id", "primary_use", "square_feet"]],
        on="building_id",
        how="left",
    )
    gold = (
        df.groupby(
            ["building_id", "site_id", "hour_ts", "primary_use", "square_feet"],
            as_index=False,
        )
        .agg(avg_kwh=("meter_reading", "sum"))
    )
    gold["hour_of_day"] = gold["hour_ts"].dt.hour
    gold["day_of_week"] = gold["hour_ts"].dt.dayofweek + 1
    gold["month_of_year"] = gold["hour_ts"].dt.month

    wcols = [
        "site_id", "hour_ts", "air_temperature", "cloud_coverage",
        "dew_temperature", "sea_level_pressure", "wind_speed",
    ]
    gold = gold.merge(weather[wcols], on=["site_id", "hour_ts"], how="left")
    gold["HDD"] = (T_REF - gold["air_temperature"]).clip(lower=0)
    gold["CDD"] = (gold["air_temperature"] - T_REF).clip(lower=0)
    gold.to_parquet(out, index=False)
    print(f"[gold] saved {out} ({len(gold):,} rows)")
    return gold


def cyclic_encode(series: pd.Series, period: float):
    angle = 2 * math.pi * series / period
    return np.sin(angle), np.cos(angle)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    out_path = DATA / "features_train.parquet"
    if out_path.exists():
        feat = pd.read_parquet(out_path)
        print(f"[features] cache {out_path} ({len(feat):,} rows)")
        return feat

    df = df.copy()
    df["hour_ts"] = pd.to_datetime(df["hour_ts"])
    df = df.sort_values(["building_id", "hour_ts"]).reset_index(drop=True)

    df["hour_sin"], df["hour_cos"] = cyclic_encode(df["hour_of_day"], 24)
    df["dow_sin"], df["dow_cos"] = cyclic_encode(df["day_of_week"], 7)
    df["month_sin"], df["month_cos"] = cyclic_encode(df["month_of_year"], 12)
    df["is_weekend"] = df["day_of_week"].isin([1, 7]).astype(int)

    us_holidays = holidays.US(years=df["hour_ts"].dt.year.unique().tolist())
    df["is_holiday"] = df["hour_ts"].dt.date.astype(str).isin(
        [str(d) for d in us_holidays]
    ).astype(int)

    grp = df.groupby("building_id")["avg_kwh"]
    df["lag_1h"] = grp.shift(1)
    df["lag_24h"] = grp.shift(24)
    df["lag_168h"] = grp.shift(168)
    df["rolling_mean_24h"] = grp.transform(lambda x: x.shift(1).rolling(24, min_periods=1).mean())
    df["rolling_std_24h"] = grp.transform(lambda x: x.shift(1).rolling(24, min_periods=1).std().fillna(0))
    df["rolling_mean_168h"] = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).mean())
    df["rolling_std_168h"] = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).std().fillna(0))

    if "site_id" in df.columns:
        for col in WEATHER_COLS:
            if col in df.columns:
                df[col] = df.groupby("site_id")[col].transform(lambda s: s.ffill().bfill())
    for col in WEATHER_COLS:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())
    df["HDD"] = (T_REF - df["air_temperature"]).clip(lower=0)
    df["CDD"] = (df["air_temperature"] - T_REF).clip(lower=0)
    df["temp_x_hour"] = df["air_temperature"] * df["hour_of_day"]
    df["reading_kwh"] = df["avg_kwh"]

    cols = ["building_id", "hour_ts"] + FEATURES + [TARGET]
    feat = df[cols].dropna(subset=["lag_1h", TARGET] + FEATURES)
    nan_left = int(feat[FEATURES].isna().sum().sum())
    if nan_left:
        print(f"[features] warning: {nan_left} NaN remaining, dropping rows")
        feat = feat.dropna(subset=FEATURES)
    feat.to_parquet(out_path, index=False)
    print(f"[features] saved {out_path} ({len(feat):,} rows)")
    return feat


def eval_regression(y_true, y_pred, min_kwh: float = 1.0) -> dict:
    """Métriques robustes ASHRAE (zéros → MAPE classique illisible)."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    denom = np.sum(np.abs(y_true))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom > 0 else float("nan")
    mask = y_true > min_kwh
    mape = (
        float(mean_absolute_percentage_error(y_true[mask], y_pred[mask]) * 100)
        if mask.any()
        else float("nan")
    )
    return {
        "MAPE": round(mape, 4),
        "WAPE": round(wape, 4),
        "RMSE": round(rmse, 4),
        "MAE": round(mae, 4),
    }


def train_xgboost(df: pd.DataFrame) -> xgb.XGBRegressor:
    model_name = "ashrae-xgboost-elec"
    params = {
        "n_estimators": 300,
        "max_depth": 6,
        "learning_rate": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "reg_alpha": 0.1,
        "reg_lambda": 1.0,
        "min_child_weight": 3,
        "tree_method": "hist",
        "random_state": 42,
        "n_jobs": -1,
        "early_stopping_rounds": 30,
    }

    df = df.sort_values("hour_ts")
    X, y = df[FEATURES].values, df[TARGET].values
    print(f"[xgb] train {len(df):,} samples")

    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)
    tscv = TimeSeriesSplit(n_splits=3)

    with mlflow.start_run(run_name="XGBoost-notebook"):
        mlflow.log_params({k: v for k, v in params.items() if k != "early_stopping_rounds"})
        for fold, (tr, val) in enumerate(tscv.split(X)):
            m = xgb.XGBRegressor(**params)
            m.fit(X[tr], y[tr], eval_set=[(X[val], y[val])], verbose=False)
            met = eval_regression(y[val], m.predict(X[val]))
            print(f"  fold {fold+1} WAPE={met['WAPE']}% MAPE={met['MAPE']}% RMSE={met['RMSE']}")

        final = xgb.XGBRegressor(**{k: v for k, v in params.items() if k != "early_stopping_rounds"})
        final.fit(X, y, verbose=False)
        sig = mlflow.models.infer_signature(pd.DataFrame(X, columns=FEATURES), final.predict(X))
        mlflow.sklearn.log_model(final, artifact_path="model", registered_model_name=model_name, signature=sig)

        client = mlflow.tracking.MlflowClient()
        latest = client.get_latest_versions(model_name, stages=["None"])
        if latest:
            client.transition_model_version_stage(
                name=model_name, version=latest[0].version, stage="Production"
            )
            print(f"[xgb] Production v{latest[0].version}")

    joblib.dump(final, ARTIFACTS / "xgboost_model.pkl")
    return final


def enrich_anomaly_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Delegate to training.train_anomaly for a single source of truth."""
    from training.train_anomaly import enrich_anomaly_frame as _enrich

    return _enrich(df)


def predict_anomaly(pipeline: Pipeline, X: np.ndarray, threshold: float, **kwargs):
    from training.train_anomaly import predict_with_threshold

    return predict_with_threshold(pipeline, X, threshold, **kwargs)


def train_anomaly(df: pd.DataFrame) -> tuple[Pipeline, dict]:
    # Ensure imports resolve when cwd is project root
    sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))
    from training.train_anomaly import train_anomaly_model

    return train_anomaly_model(
        df,
        contamination=ANOMALY_CONTAMINATION,
        mlflow_uri=MLFLOW_URI,
        experiment=EXPERIMENT,
        artifacts_dir=ARTIFACTS,
    )


class TimeSeriesDataset(Dataset):
    def __init__(self, X, y, lookback):
        self.X, self.y, self.lookback = X, y, lookback

    def __len__(self):
        return len(self.X) - self.lookback

    def __getitem__(self, idx):
        x = self.X[idx : idx + self.lookback]
        y = self.y[idx + self.lookback]
        return torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.float32)


class LSTMPredictor(nn.Module):
    def __init__(self, input_size, hidden1=128, hidden2=64, dropout=0.2):
        super().__init__()
        self.lstm1 = nn.LSTM(input_size, hidden1, batch_first=True)
        self.drop1 = nn.Dropout(dropout)
        self.lstm2 = nn.LSTM(hidden1, hidden2, batch_first=True)
        self.drop2 = nn.Dropout(dropout)
        self.fc1 = nn.Linear(hidden2, 32)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(32, 1)

    def forward(self, x):
        out, _ = self.lstm1(x)
        out = self.drop1(out)
        out, _ = self.lstm2(out)
        out = self.drop2(out[:, -1, :])
        out = self.relu(self.fc1(out))
        return self.fc2(out).squeeze(-1)


def train_lstm(df: pd.DataFrame) -> LSTMPredictor:
    lookback, epochs, batch_size = 168, 5, 512
    device = "cuda" if torch.cuda.is_available() else "cpu"

    df = df.sort_values("hour_ts")
    X_raw = df[FEATURES].values.astype(np.float32)
    y_raw = df[TARGET].values.astype(np.float32)
    split = int(0.9 * len(X_raw))

    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X_raw[:split])
    X_val = scaler.transform(X_raw[split:])
    y_tr, y_val = y_raw[:split], y_raw[split:]

    train_dl = DataLoader(TimeSeriesDataset(X_tr, y_tr, lookback), batch_size=batch_size, shuffle=False)
    val_dl = DataLoader(TimeSeriesDataset(X_val, y_val, lookback), batch_size=batch_size, shuffle=False)

    model = LSTMPredictor(len(FEATURES)).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()

    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name="LSTM-notebook"):
        mlflow.log_params({"lookback": lookback, "epochs": epochs, "batch_size": batch_size})
        for epoch in range(1, epochs + 1):
            model.train()
            losses = []
            for xb, yb in train_dl:
                xb, yb = xb.to(device), yb.to(device)
                opt.zero_grad()
                loss = loss_fn(model(xb), yb)
                loss.backward()
                opt.step()
                losses.append(loss.item())

            model.eval()
            preds, truths = [], []
            with torch.no_grad():
                for xb, yb in val_dl:
                    p = model(xb.to(device)).cpu().numpy()
                    preds.extend(np.nan_to_num(np.maximum(p, 0), nan=0.0))
                    truths.extend(yb.numpy())
            met = eval_regression(truths, preds)
            mlflow.log_metrics({f"epoch{epoch}_WAPE": met["WAPE"], f"epoch{epoch}_RMSE": met["RMSE"]}, step=epoch)
            print(f"[lstm] epoch {epoch}/{epochs} loss={np.mean(losses):.4f} WAPE={met['WAPE']}% RMSE={met['RMSE']}")

        mlflow.pytorch.log_model(model, artifact_path="lstm-model", registered_model_name="ashrae-lstm-elec")

    torch.save(model.state_dict(), ARTIFACTS / "lstm_model.pt")
    joblib.dump(scaler, ARTIFACTS / "lstm_scaler.pkl")
    print(f"[lstm] saved {ARTIFACTS / 'lstm_model.pt'}")
    return model


def export_serving_model():
    mlflow.set_tracking_uri(MLFLOW_URI)
    out_dir = SERVING / "model"
    client = mlflow.tracking.MlflowClient()
    versions = client.get_latest_versions("ashrae-xgboost-elec", stages=["Production"])
    if not versions:
        raise RuntimeError("No Production model")
    mv = versions[0]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    loaded = mlflow.pyfunc.load_model("models:/ashrae-xgboost-elec/Production")
    mlflow.sklearn.save_model(loaded._model_impl.sklearn_model, str(out_dir))
    print(f"[export] {out_dir} v{mv.version}")


def test_api():
    client = httpx.Client(base_url=API_URL, timeout=30.0)
    print("[api] health", client.get("/health").json())
    row = pd.read_parquet(DATA / "features_train.parquet").iloc[len(pd.read_parquet(DATA / "features_train.parquet")) // 2]
    payload = {"building_id": 1, "features": {c: float(row[c]) for c in FEATURES}}
    r = client.post("/predict", json=payload)
    print("[api] predict", r.status_code, r.json() if r.status_code == 200 else r.text)


def main():
    print("PROJECT", PROJECT)
    print("Python", sys.executable)

    gold = build_gold()
    features = build_features(gold)
    xgb_model = train_xgboost(features)
    anomaly_model, anomaly_meta = train_anomaly(features)
    lstm_model = train_lstm(features)
    try:
        export_serving_model()
    except Exception as exc:
        print(f"[export] skipped: {exc}")
    try:
        test_api()
    except Exception as exc:
        print(f"[api] skipped: {exc}")

    row = features.iloc[-1]
    print(f"[infer] XGB {float(np.maximum(xgb_model.predict(row[FEATURES].values.reshape(1,-1))[0],0)):.2f} kWh")
    print("[done]")


if __name__ == "__main__":
    import os
    os.chdir(PROJECT)
    main()
