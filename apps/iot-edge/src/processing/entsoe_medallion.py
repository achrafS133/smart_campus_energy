"""Silver + Gold batch steps for ENTSO-E grid load (Medallion layer)."""

from __future__ import annotations

import argparse
import logging
import os

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, to_timestamp
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

logger = logging.getLogger(__name__)

DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
ENTSOE_TOPIC = os.getenv("ENTSOE_KAFKA_TOPIC", "entsoe.actual_load.raw")

ENTSOE_KAFKA_SCHEMA = StructType([
    StructField(
        "payload",
        StructType([
            StructField("domain_code", StringType(), False),
            StructField("metric_type", StringType(), False),
            StructField("document_type", StringType(), False),
            StructField("process_type", StringType(), False),
            StructField("unit", StringType(), False),
            StructField("value", DoubleType(), False),
            StructField("event_ts", StringType(), False),
            StructField("position", IntegerType(), True),
            StructField("source", StringType(), True),
        ]),
        False,
    ),
    StructField("ingestion_ts", StringType(), False),
])


def create_spark_session(app_name: str = "EntsoeMedallion") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.hadoop.fs.s3a.endpoint", os.getenv("S3_ENDPOINT", "http://localhost:9000"))
        .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )


def ingest_entsoe_bronze_batch(spark: SparkSession, max_offsets: int = 50_000) -> int:
    """Read ENTSO-E Kafka topic once and append to Delta bronze."""
    raw = (
        spark.read.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", ENTSOE_TOPIC)
        .option("startingOffsets", "earliest")
        .option("endingOffsets", "latest")
        .option("maxOffsetsPerTrigger", max_offsets)
        .load()
    )
    if raw.rdd.isEmpty():
        logger.warning("entsoe_bronze_no_kafka_messages topic=%s", ENTSOE_TOPIC)
        return 0

    parsed = (
        raw.select(from_json(col("value").cast("string"), ENTSOE_KAFKA_SCHEMA).alias("msg"))
        .select("msg.*")
        .withColumn("event_ts", to_timestamp(col("payload.event_ts")))
        .withColumn("ingestion_ts", to_timestamp(col("ingestion_ts")))
        .select(
            col("payload.domain_code").alias("domain_code"),
            col("payload.metric_type").alias("metric_type"),
            col("payload.document_type").alias("document_type"),
            col("payload.process_type").alias("process_type"),
            col("payload.unit").alias("unit"),
            col("payload.value").alias("value"),
            col("payload.position").alias("position"),
            col("event_ts"),
            col("ingestion_ts"),
        )
        .dropDuplicates(["domain_code", "event_ts", "position"])
    )

    count = parsed.count()
    parsed.write.format("delta").mode("append").save(f"{DELTA_BASE}bronze/entsoe_load_raw/")
    logger.info("entsoe_bronze_written rows=%d", count)
    return count


def build_entsoe_silver(spark: SparkSession) -> int:
    """Clean ENTSO-E bronze into schema-enforced silver with UTC alignment."""
    bronze = spark.read.format("delta").load(f"{DELTA_BASE}bronze/entsoe_load_raw/")
    silver = (
        bronze.filter(col("value").isNotNull() & (col("value") >= 0))
        .withColumn("event_ts", to_timestamp(col("event_ts")))
        .dropDuplicates(["domain_code", "event_ts"])
        .select(
            "domain_code",
            "metric_type",
            "document_type",
            "process_type",
            "unit",
            "value",
            "event_ts",
            "ingestion_ts",
        )
    )
    count = silver.count()
    silver.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}silver/entsoe_load/")
    logger.info("entsoe_silver_written rows=%d", count)
    return count


def build_campus_grid_gold(spark: SparkSession) -> int:
    """Gold correlation: campus hourly load vs national grid load."""
    entsoe = spark.read.format("delta").load(f"{DELTA_BASE}silver/entsoe_load/")
    campus_path = f"{DELTA_BASE}gold/analytics_hourly/"
    try:
        campus = spark.read.format("delta").load(campus_path)
    except Exception:
        logger.warning("campus_hourly_missing path=%s — writing ENTSO-E-only gold", campus_path)
        grid_only = entsoe.select(
            col("event_ts").alias("hour_start"),
            col("value").alias("grid_load_mw"),
            col("domain_code"),
            col("unit"),
        )
        count = grid_only.count()
        grid_only.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}gold/campus_grid_correlation/")
        return count

    campus_hourly = (
        campus.groupBy(col("hour_start"))
        .agg({"avg_value": "sum"})
        .withColumnRenamed("sum(avg_value)", "campus_load_kw")
    )
    grid_hourly = (
        entsoe.withColumn("hour_start", col("event_ts"))
        .withColumnRenamed("value", "grid_load_mw")
        .select("hour_start", "grid_load_mw", "domain_code")
    )

    joined = (
        campus_hourly.join(grid_hourly, on="hour_start", how="full_outer")
        .select("hour_start", "campus_load_kw", "grid_load_mw", "domain_code")
        .dropDuplicates(["hour_start"])
    )
    count = joined.count()
    joined.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}gold/campus_grid_correlation/")
    logger.info("campus_grid_gold_written rows=%d", count)
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="ENTSO-E medallion batch pipeline")
    parser.add_argument(
        "--step",
        choices=["bronze", "silver", "gold", "all"],
        default="all",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    spark = create_spark_session()

    if args.step in ("bronze", "all"):
        ingest_entsoe_bronze_batch(spark)
    if args.step in ("silver", "all"):
        build_entsoe_silver(spark)
    if args.step in ("gold", "all"):
        build_campus_grid_gold(spark)


if __name__ == "__main__":
    main()
