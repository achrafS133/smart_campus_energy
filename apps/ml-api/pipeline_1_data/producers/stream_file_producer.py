"""
pipeline_1_data/producers/stream_file_producer.py

Simulates a real-time Kafka-like streaming ingestion by periodically writing
mini-CSV batches into a landing directory that PySpark Structured Streaming
monitors via readStream.format("csv").

This replaces the need for a live Kafka cluster during development / demo.
Production deployments would swap this out for actual Kafka topic consumption.

Output:
  streaming_landing/meter/   → per-batch CSV files (building_id,meter,timestamp,meter_reading)
  streaming_landing/weather/ → per-batch CSV files (site_id,timestamp,air_temperature,...)

Run:
  python pipeline_1_data/producers/stream_file_producer.py
"""

import csv
import io
import time
import sys
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
from loguru import logger

DATA_DIR       = Path(__file__).parents[2] / "data"
LANDING_ROOT   = Path(__file__).parents[2] / "streaming_landing"
METER_DIR      = LANDING_ROOT / "meter"
WEATHER_DIR    = LANDING_ROOT / "weather"
LEAK_DIR       = LANDING_ROOT / "leak"

BATCH_SIZE     = 2_000
BATCH_INTERVAL = 5

METER_CSV_HEADER  = "building_id,meter,timestamp,meter_reading,ingestion_ts,source_id\n"
WEATHER_CSV_HEADER = "site_id,timestamp,air_temperature,cloud_coverage,dew_temperature,precip_depth_1_hr,sea_level_pressure,wind_speed,ingestion_ts,schema_version\n"


def _write_batch(df: pd.DataFrame, out_dir: Path, prefix: str, batch_idx: int):
    out_dir.mkdir(parents=True, exist_ok=True)
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    fname  = f"{prefix}_batch_{batch_idx:04d}_{ts_tag}.csv"
    df.to_csv(out_dir / fname, index=False)
    logger.info("  → wrote {} rows to {}", len(df), fname)


def produce_meter(stream_mode: bool = True):
    train_file = DATA_DIR / "train.csv"
    if not train_file.exists():
        logger.error("train.csv not found at {}", train_file)
        sys.exit(1)

    METER_DIR.mkdir(parents=True, exist_ok=True)

    reader = pd.read_csv(
        train_file,
        chunksize=BATCH_SIZE,
        dtype={"building_id": "int32", "meter": "int8", "meter_reading": "float32"},
        parse_dates=["timestamp"],
    )

    ingestion_ts = datetime.now(timezone.utc).isoformat()
    total = 0

    for chunk_idx, chunk in enumerate(reader):
        chunk["ingestion_ts"] = ingestion_ts
        chunk["source_id"]    = "ashrae_replay_v1"

        _write_batch(chunk, METER_DIR, "meter", chunk_idx)

        total += len(chunk)
        if stream_mode:
            time.sleep(BATCH_INTERVAL)

    logger.success("Meter: {} total rows written to {}", total, METER_DIR)


def produce_weather(stream_mode: bool = True):
    weather_file = DATA_DIR / "weather_train.csv"
    if not weather_file.exists():
        logger.error("weather_train.csv not found at {}", weather_file)
        sys.exit(1)

    WEATHER_DIR.mkdir(parents=True, exist_ok=True)

    cols = [
        "site_id", "timestamp", "air_temperature", "cloud_coverage",
        "dew_temperature", "precip_depth_1_hr", "sea_level_pressure", "wind_speed",
    ]

    reader = pd.read_csv(
        weather_file,
        chunksize=BATCH_SIZE,
        parse_dates=["timestamp"],
    )

    ingestion_ts = datetime.now(timezone.utc).isoformat()
    total = 0

    for chunk_idx, chunk in enumerate(reader):
        chunk = chunk[[c for c in cols if c in chunk.columns]].copy()
        chunk["ingestion_ts"]    = ingestion_ts
        chunk["schema_version"]  = "1.0"

        for c in ["air_temperature", "cloud_coverage", "dew_temperature",
                   "precip_depth_1_hr", "sea_level_pressure", "wind_speed"]:
            if c in chunk.columns:
                chunk[c] = chunk[c].fillna(0.0)

        _write_batch(chunk, WEATHER_DIR, "weather", chunk_idx)

        total += len(chunk)
        if stream_mode:
            time.sleep(BATCH_INTERVAL)

    logger.success("Weather: {} total rows written to {}", total, WEATHER_DIR)


def produce_leak_ground_truth():
    _root = Path(__file__).parents[4]
    leak_feather = next(
        (p for p in (
            _root / "data" / "leak.feather",
            _root / "data" / "kaggle_kernel_output" / "leak.feather",
            _root / "leak.feather",
        ) if p.exists()),
        _root / "data" / "leak.feather",
    )
    leak_csv     = DATA_DIR / "leak_ground_truth.csv"

    if leak_csv.exists():
        logger.info("Leak ground-truth already at {}", leak_csv)
        return

    if not leak_feather.exists():
        logger.warning("leak.feather not found — skipping leak ground truth production.")
        logger.warning("Run the ashrae-leak-data-station notebook first to generate leak.feather.")
        return

    leak_df = pd.read_feather(leak_feather)
    leak_df = leak_df[(leak_df["timestamp"].dt.year >= 2016) &
                       (leak_df["timestamp"].dt.year < 2019)].copy()
    leak_df.rename(columns={"meter_reading": "meter_reading_leak"}, inplace=True)
    leak_df.to_csv(leak_csv, index=False)
    logger.success("Leak ground-truth: {} rows → {}", len(leak_df), leak_csv)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="File-based streaming data producer")
    parser.add_argument("--source", choices=["meter", "weather", "leak", "all"],
                        default="all", help="Which source to produce")
    parser.add_argument("--no-wait", action="store_true",
                        help="Disable inter-batch delay (bulk load for testing)")
    args = parser.parse_args()

    wait = not args.no_wait

    if args.source in ("meter", "all"):
        logger.info("═ Producing meter stream ═")
        produce_meter(stream_mode=wait)

    if args.source in ("weather", "all"):
        logger.info("═ Producing weather stream ═")
        produce_weather(stream_mode=wait)

    if args.source in ("leak", "all"):
        logger.info("═ Producing leak ground-truth ═")
        produce_leak_ground_truth()
