"""
GCP Pub/Sub producer — replays ASHRAE train.csv to Pub/Sub (cloud streaming ingest).

Usage:
  set CLOUD_PROVIDER=gcp
  set GCP_PROJECT_ID=pfe-smart-eng-achraf
  python cloud/producers/pubsub_consumption_producer.py
  python cloud/producers/pubsub_consumption_producer.py --max-rows 5000
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from loguru import logger

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cloud"))

from config.settings import DATA_DIR, load_settings  # noqa: E402
from scripts.gcloud_util import pubsub_publisher  # noqa: E402

DATA_FILE = DATA_DIR / "train.csv"
CHUNK_SIZE = 5_000
REPLAY_DELAY_S = 0.0
SCHEMA_VERSION = "1.0"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=0, help="Limit messages (0 = all electricity rows)")
    args = parser.parse_args()

    cfg = load_settings()
    if cfg.provider.value != "gcp":
        logger.error("Set CLOUD_PROVIDER=gcp")
        sys.exit(1)

    if not DATA_FILE.exists():
        logger.error("Missing {} — place ASHRAE CSV in project/data/", DATA_FILE)
        sys.exit(1)

    publisher = pubsub_publisher()
    topic_path = publisher.topic_path(cfg.project_id, cfg.consumption_topic)
    logger.info("Publishing to {}", topic_path)

    total = 0
    ingestion_ts = datetime.now(timezone.utc).isoformat()
    limit = args.max_rows if args.max_rows > 0 else None

    for chunk in pd.read_csv(
        DATA_FILE,
        chunksize=CHUNK_SIZE,
        usecols=["building_id", "meter", "timestamp", "meter_reading"],
    ):
        elec = chunk[chunk["meter"] == 0]
        for _, row in elec.iterrows():
            payload = {
                "building_id": int(row["building_id"]),
                "meter": int(row["meter"]),
                "timestamp": str(row["timestamp"]),
                "meter_reading": float(row["meter_reading"]),
                "ingestion_ts": ingestion_ts,
                "source_id": "ashrae-train-gcp",
                "schema_version": SCHEMA_VERSION,
            }
            publisher.publish(topic_path, json.dumps(payload).encode("utf-8"))
            total += 1
            if total % 10_000 == 0:
                logger.info("Published {} messages", total)
            if limit and total >= limit:
                logger.success("Done — {} messages published (limit {})", total, limit)
                return
            if REPLAY_DELAY_S:
                time.sleep(REPLAY_DELAY_S)

    logger.success("Done — {} messages published to Pub/Sub", total)


if __name__ == "__main__":
    main()
