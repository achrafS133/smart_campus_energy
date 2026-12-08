from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    col,
    count,
    expr,
    floor,
    hour,
    lit,
    max as spark_max,
    mean,
    min as spark_min,
    stddev,
    sum as spark_sum,
    to_timestamp,
    window,
)

logger = logging.getLogger(__name__)

DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")
CHECKPOINT_BASE = os.getenv("CHECKPOINT_BASE", "s3a://smart-campus-delta/checkpoints/gold/")


def create_spark_session(app_name: str = "GoldAggregator") -> SparkSession:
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


def build_streaming_gold(spark: SparkSession) -> None:
    silver_sensors = (
        spark.readStream.format("delta")
        .option("startingTimestamp", "2025-01-01T00:00:00Z")
        .load(f"{DELTA_BASE}silver/sensors_enriched/")
    )

    one_min = (
        silver_sensors
        .withWatermark("event_ts", "5 minutes")
        .groupBy(
            window(col("event_ts"), "1 minute"),
            col("building_id"),
            col("room_id"),
        )
        .agg(
            avg("value").alias("avg_power_kw"),
            spark_max("value").alias("max_value"),
            spark_min("value").alias("min_value"),
            stddev("value").alias("stddev_value"),
            count("*").alias("reading_count"),
        )
        .select(
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            "building_id",
            "room_id",
            "avg_power_kw",
            "max_value",
            "min_value",
            "stddev_value",
            "reading_count",
        )
    )

    query_1min = (
        one_min.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}realtime_1min/")
        .outputMode("append")
        .trigger(processingTime="30 seconds")
        .start(f"{DELTA_BASE}gold/realtime_metrics/1min/")
    )

    five_min = (
        silver_sensors
        .withWatermark("event_ts", "10 minutes")
        .groupBy(
            window(col("event_ts"), "5 minutes"),
            col("building_id"),
            col("room_id"),
            col("sensor_type"),
        )
        .agg(
            avg("value").alias("avg_value"),
            stddev("value").alias("stddev_value"),
            mean("value").alias("mean_value"),
        )
        .withColumn(
            "zscore",
            (col("avg_value") - col("mean_value")) / (col("stddev_value") + lit(1e-8)),
        )
        .select(
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            "building_id",
            "room_id",
            "sensor_type",
            "avg_value",
            "zscore",
        )
    )

    query_5min = (
        five_min.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}realtime_5min/")
        .outputMode("append")
        .trigger(processingTime="1 minute")
        .start(f"{DELTA_BASE}gold/realtime_metrics/5min/")
    )

    logger.info("streaming_gold_started")
    query_1min.awaitTermination()


def build_batch_gold_hourly(spark: SparkSession) -> None:
    silver_sensors = spark.read.format("delta").load(f"{DELTA_BASE}silver/sensors_enriched/")

    hourly = (
        silver_sensors
        .groupBy(
            window(col("event_ts"), "1 hour"),
            col("building_id"),
            col("room_id"),
            col("sensor_type"),
        )
        .agg(
            spark_sum("value").alias("total_value"),
            avg("value").alias("avg_value"),
            spark_max("value").alias("peak_value"),
            spark_min("value").alias("min_value"),
            count("*").alias("reading_count"),
        )
        .select(
            col("window.start").alias("hour_start"),
            col("window.end").alias("hour_end"),
            "building_id",
            "room_id",
            "sensor_type",
            "total_value",
            "avg_value",
            "peak_value",
            "min_value",
            "reading_count",
        )
    )

    hourly.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}gold/analytics_hourly/")
    logger.info("batch_gold_hourly_written")


def build_batch_gold_daily(spark: SparkSession) -> None:
    silver_sensors = spark.read.format("delta").load(f"{DELTA_BASE}silver/sensors_enriched/")

    daily = (
        silver_sensors
        .filter(col("sensor_type") == "power_kwh")
        .groupBy(
            col("building_id"),
            col("room_id"),
            expr("DATE(event_ts)").alias("date"),
        )
        .agg(
            spark_sum("value").alias("kwh_consumed"),
            spark_max("value").alias("peak_demand_kw"),
            avg("value").alias("avg_demand_kw"),
            count("*").alias("reading_count"),
        )
        .withColumn(
            "energy_use_intensity",
            col("kwh_consumed") / (lit(100.0)),
        )
    )

    daily.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}gold/analytics_daily/")
    logger.info("batch_gold_daily_written")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Gold Layer Aggregator")
    parser.add_argument("--mode", choices=["streaming", "batch-hourly", "batch-daily", "batch-all"], default="streaming")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    spark = create_spark_session()

    if args.mode == "streaming":
        build_streaming_gold(spark)
    elif args.mode == "batch-hourly":
        build_batch_gold_hourly(spark)
    elif args.mode == "batch-daily":
        build_batch_gold_daily(spark)
    elif args.mode == "batch-all":
        build_batch_gold_hourly(spark)
        build_batch_gold_daily(spark)


if __name__ == "__main__":
    main()
