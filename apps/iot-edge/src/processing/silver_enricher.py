from __future__ import annotations

import logging
import os

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    current_timestamp,
    datediff,
    expr,
    lit,
    month,
    to_timestamp,
    when,
    year,
)
from pyspark.sql.types import DoubleType

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")
CHECKPOINT_BASE = os.getenv("CHECKPOINT_BASE", "s3a://smart-campus-delta/checkpoints/silver/")

UNIT_CONVERSIONS = {
    ("power_kwh", "kwh"): lambda c: c,
    ("temperature_c", "celsius"): lambda c: c,
    ("temperature_c", "fahrenheit"): lambda c: (col(c) - 32) * 5 / 9,
    ("humidity_pct", "percent"): lambda c: c,
    ("co2_ppm", "ppm"): lambda c: c,
}


def create_spark_session(app_name: str = "SilverEnricher") -> SparkSession:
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


def load_dimension_tables(spark: SparkSession) -> dict:
    dims = {}
    for dim_name in ["dim_building", "dim_room", "dim_device"]:
        path = f"{DELTA_BASE}silver/dim/{dim_name}/"
        try:
            dims[dim_name] = spark.read.format("delta").load(path)
            logger.info("dim_loaded", dim=dim_name, rows=dims[dim_name].count())
        except Exception:
            logger.warning("dim_not_found_creating_placeholder", dim=dim_name)
            dims[dim_name] = None
    return dims


def build_sensor_silver_stream(spark: SparkSession) -> None:
    bronze_df = (
        spark.readStream.format("delta")
        .option("startingTimestamp", "2025-01-01T00:00:00Z")
        .load(f"{DELTA_BASE}bronze/sensors_raw/")
    )

    valid = bronze_df.filter(col("hmac_signature").isNotNull() & (col("hmac_signature") != ""))

    quarantined = bronze_df.filter(col("hmac_signature").isNull() | (col("hmac_signature") == ""))

    quarantine_query = (
        quarantined.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}quarantine/")
        .outputMode("append")
        .trigger(processingTime="30 seconds")
        .start(f"{DELTA_BASE}bronze/quarantine/")
    )

    deduped = (
        valid.withWatermark("event_ts", "5 minutes")
        .dropDuplicates(["device_id", "event_ts"])
    )

    dims = load_dimension_tables(spark)

    enriched = deduped
    if dims.get("dim_room") is not None:
        enriched = enriched.join(
            dims["dim_room"],
            on="room_id",
            how="left",
        )

    if dims.get("dim_building") is not None:
        enriched = enriched.join(
            dims["dim_building"],
            on="building_id",
            how="left",
        )

    if dims.get("dim_device") is not None:
        enriched = enriched.join(
            dims["dim_device"],
            on="device_id",
            how="left",
        )

    enriched = (
        enriched
        .withColumn(
            "energy_per_m2",
            when(
                (col("sensor_type") == "power_kwh") & col("room_surface_area").isNotNull(),
                col("value") / col("room_surface_area"),
            ).otherwise(lit(None).cast(DoubleType())),
        )
        .withColumn(
            "occupancy_density",
            when(
                col("room_capacity").isNotNull(),
                col("occupancy_count") / col("room_capacity"),
            ).otherwise(lit(None).cast(DoubleType())),
        )
        .withColumn(
            "thermal_delta",
            when(
                (col("sensor_type") == "temperature_c") & col("outdoor_temp").isNotNull(),
                col("value") - col("outdoor_temp"),
            ).otherwise(lit(None).cast(DoubleType())),
        )
    )

    silver_query = (
        enriched.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}sensors/")
        .outputMode("append")
        .trigger(processingTime="30 seconds")
        .option("mergeSchema", "true")
        .start(f"{DELTA_BASE}silver/sensors_enriched/")
    )

    logger.info("sensor_silver_stream_started")
    silver_query.awaitTermination()


def build_occupancy_silver_stream(spark: SparkSession) -> None:
    bronze_df = (
        spark.readStream.format("delta")
        .option("startingTimestamp", "2025-01-01T00:00:00Z")
        .load(f"{DELTA_BASE}bronze/occupancy_raw/")
    )

    valid = bronze_df.filter(col("hmac_signature").isNotNull() & (col("hmac_signature") != ""))

    deduped = (
        valid.withWatermark("event_ts", "5 minutes")
        .dropDuplicates(["camera_id", "event_ts"])
    )

    dims = load_dimension_tables(spark)
    enriched = deduped

    if dims.get("dim_room") is not None:
        enriched = enriched.join(dims["dim_room"], on="room_id", how="left")

    enriched = (
        enriched
        .withColumn(
            "occupancy_density",
            when(
                col("room_capacity").isNotNull(),
                col("person_count") / col("room_capacity"),
            ).otherwise(lit(None).cast(DoubleType())),
        )
    )

    silver_query = (
        enriched.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}occupancy/")
        .outputMode("append")
        .trigger(processingTime="30 seconds")
        .option("mergeSchema", "true")
        .start(f"{DELTA_BASE}silver/occupancy_enriched/")
    )

    logger.info("occupancy_silver_stream_started")
    silver_query.awaitTermination()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Silver Layer Enricher")
    parser.add_argument("--stream", choices=["sensors", "occupancy", "both"], default="both")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    spark = create_spark_session()

    if args.stream in ("sensors", "both"):
        build_sensor_silver_stream(spark)
    if args.stream in ("occupancy", "both"):
        build_occupancy_silver_stream(spark)


if __name__ == "__main__":
    main()
