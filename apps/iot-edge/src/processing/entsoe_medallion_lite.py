"""Lightweight ENTSO-E medallion (Kafka → Parquet) without Spark.

Used on Windows and other environments where local PySpark is unavailable.
Writes local lake files and refreshes the Feast offline demo parquet.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

import pandas as pd
from confluent_kafka import Consumer, KafkaException

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
ENTSOE_TOPIC = os.getenv("ENTSOE_KAFKA_TOPIC", "entsoe.actual_load.raw")
LAKE_ROOT = Path(os.getenv("LAKE_LOCAL_ROOT", str(ROOT / "data" / "lake")))
FEAST_PARQUET = ROOT / "config" / "feast" / "feature_repo" / "data" / "entsoe_grid_demo.parquet"

BRONZE_PATH = LAKE_ROOT / "bronze" / "entsoe_load_raw.parquet"
SILVER_PATH = LAKE_ROOT / "silver" / "entsoe_load.parquet"
GOLD_PATH = LAKE_ROOT / "gold" / "campus_grid_correlation.parquet"


def _consume_kafka_topic(timeout_sec: float = 15.0) -> list[dict]:
    consumer = Consumer(
        {
            "bootstrap.servers": KAFKA_BOOTSTRAP,
            "group.id": f"entsoe-medallion-lite-{int(timeout_sec)}",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([ENTSOE_TOPIC])
    rows: list[dict] = []
    empty_polls = 0
    max_empty = int(timeout_sec * 10)

    try:
        while empty_polls < max_empty:
            msg = consumer.poll(0.1)
            if msg is None:
                empty_polls += 1
                continue
            if msg.error():
                raise KafkaException(msg.error())
            empty_polls = 0
            rows.append(json.loads(msg.value().decode("utf-8")))
    finally:
        consumer.close()
    return rows


def _flatten_envelope(row: dict) -> dict:
    payload = row.get("payload", {})
    return {
        "domain_code": payload.get("domain_code"),
        "metric_type": payload.get("metric_type"),
        "document_type": payload.get("document_type"),
        "process_type": payload.get("process_type"),
        "unit": payload.get("unit"),
        "value": float(payload.get("value", 0)),
        "position": payload.get("position"),
        "event_ts": payload.get("event_ts"),
        "ingestion_ts": row.get("ingestion_ts"),
    }


def ingest_bronze() -> pd.DataFrame:
    """Read ENTSO-E Kafka topic and append to local bronze Parquet."""
    rows = _consume_kafka_topic()
    if not rows:
        if BRONZE_PATH.exists():
            logger.warning("no new kafka messages — reusing existing bronze parquet")
            return pd.read_parquet(BRONZE_PATH)
        logger.warning("entsoe_bronze_no_kafka_messages topic=%s", ENTSOE_TOPIC)
        return pd.DataFrame()

    batch = pd.DataFrame([_flatten_envelope(row) for row in rows])
    BRONZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if BRONZE_PATH.exists():
        batch = pd.concat([pd.read_parquet(BRONZE_PATH), batch], ignore_index=True)
    batch = batch.drop_duplicates(subset=["domain_code", "event_ts", "position"], keep="last")
    batch.to_parquet(BRONZE_PATH, index=False)
    logger.info("entsoe_bronze_lite_written rows=%d path=%s", len(batch), BRONZE_PATH)
    return batch


def build_silver(bronze: pd.DataFrame | None = None) -> pd.DataFrame:
    """Clean bronze into schema-enforced silver."""
    if bronze is None or bronze.empty:
        if not BRONZE_PATH.exists():
            raise ValueError("bronze layer missing — run bronze step or ingest ENTSO-E to Kafka first")
        bronze = pd.read_parquet(BRONZE_PATH)

    silver = bronze.copy()
    silver["event_ts"] = pd.to_datetime(silver["event_ts"], utc=True)
    silver["ingestion_ts"] = pd.to_datetime(silver["ingestion_ts"], utc=True)
    silver = silver[silver["value"].notna() & (silver["value"] >= 0)]
    silver = silver.drop_duplicates(subset=["domain_code", "event_ts"], keep="last")

    SILVER_PATH.parent.mkdir(parents=True, exist_ok=True)
    silver.to_parquet(SILVER_PATH, index=False)
    logger.info("entsoe_silver_lite_written rows=%d path=%s", len(silver), SILVER_PATH)
    return silver


def build_gold(silver: pd.DataFrame | None = None) -> pd.DataFrame:
    """Gold grid load table + Feast offline demo parquet."""
    if silver is None or silver.empty:
        if not SILVER_PATH.exists():
            raise ValueError("silver layer missing — run silver step first")
        silver = pd.read_parquet(SILVER_PATH)

    gold = silver[["domain_code", "metric_type", "unit", "value", "event_ts"]].copy()
    gold = gold.rename(columns={"value": "grid_load_mw"})

    GOLD_PATH.parent.mkdir(parents=True, exist_ok=True)
    gold.to_parquet(GOLD_PATH, index=False)

    feast_df = gold[["domain_code", "event_ts", "grid_load_mw", "metric_type", "unit"]].copy()
    FEAST_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    feast_df.to_parquet(FEAST_PARQUET, index=False)
    logger.info(
        "entsoe_gold_lite_written rows=%d gold=%s feast=%s",
        len(gold),
        GOLD_PATH,
        FEAST_PARQUET,
    )
    return gold


def main() -> None:
    parser = argparse.ArgumentParser(description="ENTSO-E medallion (lite, no Spark)")
    parser.add_argument("--step", choices=["bronze", "silver", "gold", "all"], default="all")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    bronze = silver = None
    if args.step in ("bronze", "all"):
        bronze = ingest_bronze()
    if args.step in ("silver", "all"):
        silver = build_silver(bronze)
    if args.step in ("gold", "all"):
        build_gold(silver)


if __name__ == "__main__":
    main()
