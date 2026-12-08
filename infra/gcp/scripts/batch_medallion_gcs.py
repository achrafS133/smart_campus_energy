"""Batch Medallion to GCS — Parquet via gcloud (no Spark)."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from gcloud_util import find_gcloud, upload_file  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parents[2] / "project"
TRAIN = PROJECT_DIR / "data" / "train.csv"
WEATHER = PROJECT_DIR / "data" / "weather_train.csv"
DELTA_BUCKET = "smart-eng-delta-pfe-smart-eng-achraf"


def upload_df(df: pd.DataFrame, folder: str) -> None:
    dest = f"gs://{DELTA_BUCKET}/{folder}/data.parquet"
    with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        print(f"  writing parquet ({len(df):,} rows)...")
        df.to_parquet(tmp_path, index=False)
        print(f"  uploading {dest}...")
        upload_file(tmp_path, dest)
        print("  OK")
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    print(f"Using: {find_gcloud()}")
    print(f"Delta bucket: gs://{DELTA_BUCKET}")

    if not TRAIN.exists():
        print(f"ERROR: {TRAIN} missing")
        sys.exit(1)

    print("[BRONZE] train.csv (reading - may take 1-2 min)...")
    bronze = pd.read_csv(TRAIN, usecols=["building_id", "meter", "timestamp", "meter_reading"])
    upload_df(bronze, "bronze/consumption")

    if WEATHER.exists():
        print("[BRONZE] weather_train.csv...")
        upload_df(pd.read_csv(WEATHER), "bronze/weather")

    print("[SILVER] electricity (meter==0)...")
    silver = bronze[bronze["meter"] == 0].copy()
    silver["event_ts"] = pd.to_datetime(silver["timestamp"], errors="coerce")
    silver = silver.dropna(subset=["event_ts"])
    silver["reading_kwh"] = silver["meter_reading"].astype(float)
    silver["hour"] = silver["event_ts"].dt.hour
    silver["is_weekend"] = silver["event_ts"].dt.dayofweek >= 5
    upload_df(silver, "silver/consumption")

    print("[GOLD] hourly aggregation...")
    gold = silver.groupby(["building_id", "event_ts", "hour", "is_weekend"], as_index=False)["reading_kwh"].sum()
    upload_df(gold, "gold/hourly_features")

    print("\n[DONE] Medallion complete on GCS.")


if __name__ == "__main__":
    main()
