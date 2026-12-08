"""
pipeline_2_ai/features/feature_engineering.py

Builds the full 23-feature matrix from the Gold Delta table.
Output: data/features_train.parquet (ready for model training).

Run standalone: python pipeline_2_ai/features/feature_engineering.py
"""

import math
from pathlib import Path

import holidays
import numpy as np
import pandas as pd
from loguru import logger

# ── Paths ─────────────────────────────────────────────────────────────────────
GOLD_PARQUET  = Path("data/gold_export.parquet")   # exported from Delta via spark.read
OUTPUT_FILE   = Path("data/features_train.parquet")
T_REF         = 18.3   # HDD/CDD reference temperature

MODEL_FEATURE_COLS = [
    "hour_sin", "hour_cos", "dow_sin", "dow_cos",
    "month_sin", "month_cos", "is_weekend", "is_holiday",
    "lag_1h", "lag_24h", "lag_168h",
    "rolling_mean_24h", "rolling_std_24h",
    "rolling_mean_168h", "rolling_std_168h",
    "air_temperature", "dew_temperature", "wind_speed",
    "cloud_coverage", "sea_level_pressure",
    "HDD", "CDD", "temp_x_hour", "square_feet",
]
WEATHER_COLS = [
    "air_temperature", "dew_temperature", "wind_speed",
    "cloud_coverage", "sea_level_pressure",
]


# ── Helper: cyclic encoding ───────────────────────────────────────────────────
def cyclic_encode(series: pd.Series, period: float) -> tuple[pd.Series, pd.Series]:
    """Return (sin, cos) cyclic encodings for a periodic variable."""
    angle = 2 * math.pi * series / period
    return np.sin(angle), np.cos(angle)


# ── Feature engineering function ─────────────────────────────────────────────
def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Input:  Gold hourly DataFrame with columns:
            building_id, site_id, hour_ts, avg_kwh, air_temperature,
            dew_temperature, wind_speed, cloud_coverage, sea_level_pressure,
            square_feet, primary_use, HDD, CDD, hour_of_day, day_of_week, month_of_year

    Output: DataFrame with 23 features + target column (reading_kwh).
    """
    df = df.copy()
    df["hour_ts"] = pd.to_datetime(df["hour_ts"])
    df = df.sort_values(["building_id", "hour_ts"]).reset_index(drop=True)

    # ── 1. Cyclic temporal features ───────────────────────────────────────────
    df["hour_sin"], df["hour_cos"] = cyclic_encode(df["hour_of_day"], 24)
    df["dow_sin"],  df["dow_cos"]  = cyclic_encode(df["day_of_week"],  7)
    df["month_sin"],df["month_cos"]= cyclic_encode(df["month_of_year"],12)

    # ── 2. Binary calendar features ───────────────────────────────────────────
    df["is_weekend"] = df["day_of_week"].isin([1, 7]).astype(int)  # Spark: 1=Sun,7=Sat

    us_holidays = holidays.US(years=df["hour_ts"].dt.year.unique().tolist())
    df["is_holiday"] = df["hour_ts"].dt.date.astype(str).isin(
        [str(d) for d in us_holidays]
    ).astype(int)

    # ── 3. Lag features (per building) ────────────────────────────────────────
    df = df.sort_values(["building_id", "hour_ts"])
    grp = df.groupby("building_id")["avg_kwh"]

    df["lag_1h"]   = grp.shift(1)
    df["lag_24h"]  = grp.shift(24)
    df["lag_168h"] = grp.shift(168)

    # ── 4. Rolling statistics ─────────────────────────────────────────────────
    df["rolling_mean_24h"]  = grp.transform(lambda x: x.shift(1).rolling(24,  min_periods=1).mean())
    df["rolling_std_24h"]   = grp.transform(lambda x: x.shift(1).rolling(24,  min_periods=1).std().fillna(0))
    df["rolling_mean_168h"] = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).mean())
    df["rolling_std_168h"]  = grp.transform(lambda x: x.shift(1).rolling(168, min_periods=1).std().fillna(0))

    # ── 5. Impute missing weather (ASHRAE join gaps) ──────────────────────────
    if "site_id" in df.columns:
        for col in WEATHER_COLS:
            if col in df.columns:
                df[col] = df.groupby("site_id")[col].transform(lambda s: s.ffill())
    for col in WEATHER_COLS:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())

    # ── 6. Degree-days (after imputation) ─────────────────────────────────────
    df["HDD"] = (T_REF - df["air_temperature"]).clip(lower=0)
    df["CDD"] = (df["air_temperature"] - T_REF).clip(lower=0)

    # ── 7. Interaction feature ────────────────────────────────────────────────
    df["temp_x_hour"] = df["air_temperature"] * df["hour_of_day"]

    # ── 8. Target ─────────────────────────────────────────────────────────────
    df["reading_kwh"] = df["avg_kwh"]

    # ── Select final feature set ──────────────────────────────────────────────
    FEATURES = [
        "building_id", "hour_ts",
        # Cyclic temporal
        "hour_sin", "hour_cos",
        "dow_sin", "dow_cos",
        "month_sin", "month_cos",
        # Binary calendar
        "is_weekend", "is_holiday",
        # Lags
        "lag_1h", "lag_24h", "lag_168h",
        # Rolling stats
        "rolling_mean_24h", "rolling_std_24h",
        "rolling_mean_168h", "rolling_std_168h",
        # Weather
        "air_temperature", "dew_temperature", "wind_speed",
        "cloud_coverage", "sea_level_pressure",
        # Degree-days
        "HDD", "CDD",
        # Interaction
        "temp_x_hour",
        # Building
        "square_feet",
        # Target
        "reading_kwh",
    ]

    df_out = df[FEATURES].dropna(subset=["lag_1h", "reading_kwh"] + MODEL_FEATURE_COLS)
    nan_left = int(df_out[MODEL_FEATURE_COLS].isna().sum().sum())
    if nan_left:
        logger.warning("Remaining NaN in features: {}", nan_left)
        df_out = df_out.dropna(subset=MODEL_FEATURE_COLS)
    logger.info("Feature matrix: {:,} rows × {} columns", len(df_out), len(df_out.columns))
    return df_out


if __name__ == "__main__":
    if not GOLD_PARQUET.exists():
        logger.error(
            "Gold parquet not found at {}.\n"
            "Export with: spark.read.format('delta').load('delta/gold/hourly_features')"
            ".write.parquet('data/gold_export.parquet')",
            GOLD_PARQUET,
        )
        raise SystemExit(1)

    logger.info("Loading Gold data from {}", GOLD_PARQUET)
    df_gold = pd.read_parquet(GOLD_PARQUET)
    logger.info("Gold shape: {:,} rows", len(df_gold))

    df_features = build_features(df_gold)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df_features.to_parquet(OUTPUT_FILE, index=False)
    logger.success("Features saved to {}", OUTPUT_FILE)
