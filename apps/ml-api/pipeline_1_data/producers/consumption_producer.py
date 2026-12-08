"""
pipeline_1_data/producers/consumption_producer.py

Simulates real-time smart meter streams from ASHRAE train.csv.
Publishes electricity meter events (meter=0) to Kafka topic: raw_consumption.
"""

import json
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from kafka import KafkaProducer
from kafka.errors import KafkaConnectionError
from loguru import logger

# ── Config ────────────────────────────────────────────────────────────────────
KAFKA_BOOTSTRAP = "localhost:9092"
TOPIC = "raw_consumption"
DATA_FILE = Path(__file__).parents[2] / "data" / "train.csv"
CHUNK_SIZE = 5_000
REPLAY_DELAY_S = 0.0005   # ~2000 events/sec (adjustable)
SCHEMA_VERSION = "1.0"


def make_producer() -> KafkaProducer:
    for attempt in range(1, 6):
        try:
            return KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP,
                value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
                key_serializer=lambda k: str(k).encode("utf-8"),
                acks="all",
                retries=5,
                linger_ms=20,
                compression_type="gzip",
            )
        except KafkaConnectionError:
            logger.warning("Kafka not ready, retry {}/5 in 5s...", attempt)
            time.sleep(5)
    logger.error("Cannot connect to Kafka. Is docker-compose up?")
    sys.exit(1)


def produce():
    if not DATA_FILE.exists():
        logger.error("File not found: {}. Extract the ASHRAE zip first.", DATA_FILE)
        sys.exit(1)

    producer = make_producer()
    logger.info("Connected to Kafka. Publishing to topic '{}'", TOPIC)

    total = 0
    ingestion_ts = datetime.now(timezone.utc).isoformat()

    reader = pd.read_csv(
        DATA_FILE,
        chunksize=CHUNK_SIZE,
        dtype={"building_id": "int32", "meter": "int8", "meter_reading": "float32"},
        parse_dates=["timestamp"],
    )

    for chunk_idx, chunk in enumerate(reader):
        # Filter: electricity only (meter == 0)
        elec = chunk[chunk["meter"] == 0]

        for _, row in elec.iterrows():
            event = {
                "building_id":    int(row["building_id"]),
                "meter":          int(row["meter"]),
                "timestamp":      row["timestamp"].isoformat(),
                "meter_reading":  round(float(row["meter_reading"]), 4),
                "ingestion_ts":   ingestion_ts,
                "source_id":      "ashrae_replay_v1",
                "schema_version": SCHEMA_VERSION,
            }
            producer.send(
                TOPIC,
                key=event["building_id"],
                value=event,
            ).add_errback(lambda e: logger.error("Send error: {}", e))
            total += 1
            time.sleep(REPLAY_DELAY_S)

        producer.flush()
        logger.info("Chunk {:>4} done | Total sent: {:>8,}", chunk_idx, total)

    producer.flush()
    producer.close()
    logger.success("Done. Total events published: {:,}", total)


if __name__ == "__main__":
    produce()
