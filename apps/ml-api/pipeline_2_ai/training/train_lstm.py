"""
pipeline_2_ai/training/train_lstm.py

Trains a 2-layer LSTM with lookback window of 168 hours (7 days).
Registered in MLflow Model Registry as 'ashrae-lstm-elec'.
"""

from pathlib import Path

import mlflow
import mlflow.pytorch
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset
from loguru import logger

# ── Config ────────────────────────────────────────────────────────────────────
MLFLOW_URI  = "http://localhost:5000"
EXPERIMENT  = "ASHRAE-Energy-Prediction"
MODEL_NAME  = "ashrae-lstm-elec"
DATA_FILE   = Path("data/features_train.parquet")

LOOKBACK    = 168   # 7 days of hourly data
BATCH_SIZE  = 512
EPOCHS      = 30
LR          = 1e-3
HIDDEN1     = 128
HIDDEN2     = 64
DROPOUT     = 0.2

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
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


# ── Dataset ───────────────────────────────────────────────────────────────────
class TimeSeriesDataset(Dataset):
    def __init__(self, X: np.ndarray, y: np.ndarray, lookback: int):
        self.X, self.y, self.lookback = X, y, lookback

    def __len__(self):
        return len(self.X) - self.lookback

    def __getitem__(self, idx):
        x_seq = self.X[idx : idx + self.lookback]
        y_val = self.y[idx + self.lookback]
        return torch.tensor(x_seq, dtype=torch.float32), torch.tensor(y_val, dtype=torch.float32)


# ── Model ─────────────────────────────────────────────────────────────────────
class LSTMPredictor(nn.Module):
    def __init__(self, input_size: int, hidden1: int, hidden2: int, dropout: float):
        super().__init__()
        self.lstm1 = nn.LSTM(input_size, hidden1, batch_first=True)
        self.drop1 = nn.Dropout(dropout)
        self.lstm2 = nn.LSTM(hidden1, hidden2, batch_first=True)
        self.drop2 = nn.Dropout(dropout)
        self.fc1   = nn.Linear(hidden2, 32)
        self.relu  = nn.ReLU()
        self.fc2   = nn.Linear(32, 1)

    def forward(self, x):
        out, _ = self.lstm1(x)
        out = self.drop1(out)
        out, _ = self.lstm2(out)
        out = self.drop2(out[:, -1, :])   # last time step
        out = self.relu(self.fc1(out))
        return self.fc2(out).squeeze(-1)


# ── Training ──────────────────────────────────────────────────────────────────
def train():
    if not DATA_FILE.exists():
        logger.error("Run feature_engineering.py first.")
        raise SystemExit(1)

    df = pd.read_parquet(DATA_FILE).sort_values("hour_ts")
    X_raw = df[FEATURES].values.astype(np.float32)
    y_raw = df[TARGET].values.astype(np.float32)

    # Train/val split (last 10% = validation)
    split = int(0.9 * len(X_raw))
    X_tr, X_val = X_raw[:split], X_raw[split:]
    y_tr, y_val = y_raw[:split], y_raw[split:]

    # Normalize features
    scaler = StandardScaler()
    X_tr  = scaler.fit_transform(X_tr)
    X_val = scaler.transform(X_val)

    train_ds = TimeSeriesDataset(X_tr, y_tr, LOOKBACK)
    val_ds   = TimeSeriesDataset(X_val, y_val, LOOKBACK)
    train_dl = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)
    val_dl   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    model = LSTMPredictor(len(FEATURES), HIDDEN1, HIDDEN2, DROPOUT).to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)
    criterion = nn.MSELoss()

    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)

    with mlflow.start_run(run_name="LSTM-advanced"):
        mlflow.log_params({
            "lookback": LOOKBACK, "hidden1": HIDDEN1, "hidden2": HIDDEN2,
            "dropout": DROPOUT, "lr": LR, "epochs": EPOCHS, "batch_size": BATCH_SIZE,
        })

        best_val_mape = float("inf")

        for epoch in range(1, EPOCHS + 1):
            # ── Train ──────────────────────────────────────────────────────
            model.train()
            train_losses = []
            for X_b, y_b in train_dl:
                X_b, y_b = X_b.to(DEVICE), y_b.to(DEVICE)
                optimizer.zero_grad()
                preds = model(X_b)
                loss = criterion(preds, y_b)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                train_losses.append(loss.item())

            # ── Validate ───────────────────────────────────────────────────
            model.eval()
            all_preds, all_true = [], []
            with torch.no_grad():
                for X_b, y_b in val_dl:
                    p = model(X_b.to(DEVICE)).cpu().numpy()
                    all_preds.extend(p)
                    all_true.extend(y_b.numpy())

            all_preds = np.array(all_preds).clip(min=0)
            all_true  = np.array(all_true)
            mape = mean_absolute_percentage_error(all_true, all_preds) * 100
            rmse = np.sqrt(mean_squared_error(all_true, all_preds))

            scheduler.step(mape)
            mlflow.log_metrics({"epoch_MAPE": mape, "epoch_RMSE": rmse}, step=epoch)

            if mape < best_val_mape:
                best_val_mape = mape
                torch.save(model.state_dict(), "data/best_lstm.pt")

            if epoch % 5 == 0 or epoch == 1:
                logger.info("Epoch {:>3}/{} | MAPE={:.2f}% | RMSE={:.2f} | LR={:.5f}",
                            epoch, EPOCHS, mape, rmse,
                            optimizer.param_groups[0]["lr"])

        # Load best weights and register
        model.load_state_dict(torch.load("data/best_lstm.pt"))
        mlflow.log_metric("best_val_MAPE", best_val_mape)
        mlflow.pytorch.log_model(
            model,
            artifact_path="lstm-model",
            registered_model_name=MODEL_NAME,
        )
        logger.success("LSTM training done. Best val MAPE = {:.2f}%", best_val_mape)


if __name__ == "__main__":
    torch.manual_seed(42)
    train()
