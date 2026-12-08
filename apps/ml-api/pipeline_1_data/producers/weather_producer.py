"""
pipeline_1_data/producers/weather_producer.py

Publishes ASHRAE weather_train.csv to Kafka topic: raw_weather.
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

KAFKA_BOOTSTRAP = "localhost:9092"
TOPIC = "raw_weather"
DATA_FILE = Path(__file__).parents[2] / "data" / "weather_train.csv"
CHUNK_SIZE = 2_000
REPLAY_DELAY_S = 0.001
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
            logger.warning("Kafka not ready, retry {}/5...", attempt)
            time.sleep(5)
    sys.exit(1)


def produce():
    if not DATA_FILE.exists():
        logger.error("File not found: {}", DATA_FILE)
        sys.exit(1)

    producer = make_producer()
    logger.info("Publishing weather to topic '{}'", TOPIC)

    WEATHER_COLS = [
        "site_id", "timestamp",
        "air_temperature", "cloud_coverage", "dew_temperature",
        "precip_depth_1_hr", "sea_level_pressure", "wind_direction", "wind_speed",
    ]

    total = 0
    ingestion_ts = datetime.now(timezone.utc).isoformat()

    reader = pd.read_csv(
        DATA_FILE,
        chunksize=CHUNK_SIZE,
        parse_dates=["timestamp"],
        usecols=[c for c in WEATHER_COLS if c != "wind_direction"] + ["wind_direction"]
        if "wind_direction" in pd.read_csv(DATA_FILE, nrows=0).columns else WEATHER_COLS[:-1],
    )

    for chunk_idx, chunk in enumerate(reader):
        for _, row in chunk.iterrows():
            event = {
                "site_id":            int(row["site_id"]),
                "timestamp":          row["timestamp"].isoformat(),
                "air_temperature":    float(row.get("air_temperature", 0) or 0),
                "cloud_coverage":     float(row.get("cloud_coverage", 0) or 0),
                "dew_temperature":    float(row.get("dew_temperature", 0) or 0),
                "precip_depth_1_hr":  float(row.get("precip_depth_1_hr", 0) or 0),
                "sea_level_pressure": float(row.get("sea_level_pressure", 1013) or 1013),
                "wind_speed":         float(row.get("wind_speed", 0) or 0),
                "ingestion_ts":       ingestion_ts,
                "schema_version":     SCHEMA_VERSION,
            }
            producer.send(TOPIC, key=event["site_id"], value=event)
            total += 1
            time.sleep(REPLAY_DELAY_S)

        producer.flush()
        logger.info("Chunk {:>4} | Total: {:>6,}", chunk_idx, total)

    producer.flush()
    producer.close()
    logger.success("Done. Weather events published: {:,}", total)


if __name__ == "__main__":
    produce()
