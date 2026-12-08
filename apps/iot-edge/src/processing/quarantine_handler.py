from __future__ import annotations

import json
import logging
import os

from confluent_kafka import Producer
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp, lit

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
QUARANTINE_TOPIC = "campus.sensors.quarantine"


class QuarantineHandler:
    def __init__(self, spark: SparkSession, kafka_bootstrap: str = KAFKA_BOOTSTRAP) -> None:
        self.spark = spark
        self.kafka_producer = Producer({
            "bootstrap.servers": kafka_bootstrap,
            "client.id": "quarantine-handler",
            "compression.type": "gzip",
        })

    def publish_to_quarantine_topic(self, records: list[dict]) -> None:
        for record in records:
            try:
                self.kafka_producer.produce(
                    topic=QUARANTINE_TOPIC,
                    key=record.get("device_id", "unknown").encode(),
                    value=json.dumps(record).encode(),
                )
            except Exception as e:
                logger.error("quarantine_publish_failed", error=str(e))
        self.kafka_producer.flush()
        logger.info("quarantine_published", count=len(records))

    def scan_quarantine_table(self) -> list[dict]:
        try:
            df = self.spark.read.format("delta").load(f"{DELTA_BASE}bronze/quarantine/")
            rows = df.collect()
            return [row.asDict() for row in rows]
        except Exception as e:
            logger.warning("quarantine_table_read_failed", error=str(e))
            return []

    def reprocess_if_valid(self, records: list[dict], validator_func=None) -> tuple[int, int]:
        reprocessed = 0
        still_invalid = 0
        for record in records:
            if validator_func and validator_func(record):
                reprocessed += 1
            else:
                still_invalid += 1
        return reprocessed, still_invalid

    def get_quarantine_stats(self) -> dict[str, int]:
        records = self.scan_quarantine_table()
        stats: dict[str, int] = {}
        for record in records:
            reason = record.get("rejection_reason", "UNKNOWN")
            stats[reason] = stats.get(reason, 0) + 1
        return stats


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    spark = (
        SparkSession.builder.appName("QuarantineHandler")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.hadoop.fs.s3a.endpoint", os.getenv("S3_ENDPOINT", "http://localhost:9000"))
        .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )

    handler = QuarantineHandler(spark)
    stats = handler.get_quarantine_stats()
    logger.info("quarantine_stats", stats=stats)
    spark.stop()


if __name__ == "__main__":
    main()
