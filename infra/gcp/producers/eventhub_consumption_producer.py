"""
Azure Event Hubs producer (Kafka protocol) — replays ASHRAE train.csv.

Usage:
  set CLOUD_PROVIDER=azure
  set KAFKA_BOOTSTRAP_SERVERS=smart-eng-eh.servicebus.windows.net:9093
  set EVENTHUB_CONNECTION_STRING=Endpoint=sb://...
  python cloud/producers/eventhub_consumption_producer.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable
from loguru import logger

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cloud"))

from config.settings import load_settings  # noqa: E402

DATA_FILE = ROOT / "data" / "train.csv"
CHUNK_SIZE = 5_000
REPLAY_DELAY_S = 0.001
SCHEMA_VERSION = "1.0"


def make_producer(cfg) -> KafkaProducer:
    conn = os.getenv("EVENTHUB_CONNECTION_STRING", "")
    kwargs: dict = {
        "bootstrap_servers": cfg.kafka_bootstrap,
        "value_serializer": lambda v: json.dumps(v, default=str).encode("utf-8"),
        "key_serializer": lambda k: str(k).encode("utf-8"),
        "acks": "all",
        "retries": 5,
        "linger_ms": 20,
        "compression_type": "gzip",
    }
    if conn:
        kwargs.update({
            "security_protocol": "SASL_SSL",
            "sasl_mechanism": "PLAIN",
            "sasl_plain_username": "$ConnectionString",
            "sasl_plain_password": conn,
        })

    for attempt in range(1, 6):
        try:
            return KafkaProducer(**kwargs)
        except NoBrokersAvailable:
            logger.warning("Event Hub not ready, retry {}/5...", attempt)
            time.sleep(5)
    logger.error("Cannot connect to Event Hubs Kafka endpoint: {}", cfg.kafka_bootstrap)
    sys.exit(1)


def main() -> None:
    cfg = load_settings()
    if cfg.provider.value != "azure":
        logger.error("Set CLOUD_PROVIDER=azure")
        sys.exit(1)

    if not DATA_FILE.exists():
        logger.error("Missing {} — extract ASHRAE zip to project/data/", DATA_FILE)
        sys.exit(1)

    producer = make_producer(cfg)
    topic = cfg.consumption_topic
    logger.info("Connected to {} topic={}", cfg.kafka_bootstrap, topic)

    total = 0
    ingestion_ts = datetime.now(timezone.utc).isoformat()

    for chunk in pd.read_csv(DATA_FILE, chunksize=CHUNK_SIZE, usecols=["building_id", "meter", "timestamp", "meter_reading"]):
        elec = chunk[chunk["meter"] == 0]
        for _, row in elec.iterrows():
            payload = {
                "building_id": int(row["building_id"]),
                "meter": int(row["meter"]),
                "timestamp": str(row["timestamp"]),
                "meter_reading": float(row["meter_reading"]),
                "ingestion_ts": ingestion_ts,
                "source_id": "ashrae-train-azure",
                "schema_version": SCHEMA_VERSION,
            }
            producer.send(topic, key=str(row["building_id"]), value=payload)
            total += 1
            if total % 10_000 == 0:
                logger.info("Published {} messages", total)
            time.sleep(REPLAY_DELAY_S)

    producer.flush()
    logger.success("Done — {} messages published to Event Hub", total)


if __name__ == "__main__":
    main()
