from __future__ import annotations

import argparse
import logging
import os
import sys

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    current_timestamp,
    desc,
    from_json,
    struct,
    to_timestamp,
)
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
)

logger = logging.getLogger(__name__)

CHECKPOINT_BASE = os.getenv("CHECKPOINT_BASE", "s3a://smart-campus-delta/checkpoints/bronze/")
DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/bronze/")
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

SENSOR_SCHEMA = StructType([
    StructField("device_id", StringType(), False),
    StructField("event_ts", StringType(), False),
    StructField("building_id", StringType(), False),
    StructField("floor_id", StringType(), True),
    StructField("room_id", StringType(), False),
    StructField("sensor_type", StringType(), False),
    StructField("value", DoubleType(), False),
    StructField("unit", StringType(), False),
    StructField("firmware_version", StringType(), True),
    StructField("battery_pct", DoubleType(), True),
    StructField("hmac_signature", StringType(), False),
])

OCCUPANCY_SCHEMA = StructType([
    StructField("camera_id", StringType(), False),
    StructField("event_ts", StringType(), False),
    StructField("building_id", StringType(), False),
    StructField("floor_id", StringType(), True),
    StructField("room_id", StringType(), False),
    StructField("person_count", IntegerType(), False),
    StructField("detection_confidence_avg", DoubleType(), True),
    StructField("tracker_id", StringType(), True),
    StructField("frame_dropped_pct", DoubleType(), True),
    StructField("hmac_signature", StringType(), False),
])


def create_spark_session(app_name: str = "BronzeWriter") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.streaming.schemaInference", "false")
        .config("spark.hadoop.fs.s3a.endpoint", os.getenv("S3_ENDPOINT", "http://localhost:9000"))
        .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )


def build_sensor_bronze_stream(spark: SparkSession) -> None:
    raw_df = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", "campus.sensors.raw")
        .option("startingOffsets", "earliest")
        .option("maxOffsetsPerTrigger", 10000)
        .load()
    )

    parsed = (
        raw_df.select(
            col("key").cast("string").alias("kafka_key"),
            from_json(col("value").cast("string"), SENSOR_SCHEMA).alias("data"),
            col("topic").alias("kafka_topic"),
            col("partition").alias("kafka_partition"),
            col("offset").alias("kafka_offset"),
            col("timestamp").alias("kafka_timestamp"),
        )
        .select(
            "data.*",
            "kafka_key",
            "kafka_partition",
            "kafka_offset",
            "kafka_timestamp",
            current_timestamp().alias("ingestion_ts"),
        )
        .withColumn("event_ts", to_timestamp(col("event_ts")))
    )

    query = (
        parsed.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}sensors/")
        .outputMode("append")
        .trigger(processingTime="10 seconds")
        .start(f"{DELTA_BASE}sensors_raw/")
    )
    logger.info("sensor_bronze_stream_started")
    query.awaitTermination()


def build_occupancy_bronze_stream(spark: SparkSession) -> None:
    raw_df = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", "campus.occupancy.raw")
        .option("startingOffsets", "earliest")
        .option("maxOffsetsPerTrigger", 5000)
        .load()
    )

    parsed = (
        raw_df.select(
            col("key").cast("string").alias("kafka_key"),
            from_json(col("value").cast("string"), OCCUPANCY_SCHEMA).alias("data"),
            col("topic").alias("kafka_topic"),
            col("partition").alias("kafka_partition"),
            col("offset").alias("kafka_offset"),
            col("timestamp").alias("kafka_timestamp"),
        )
        .select(
            "data.*",
            "kafka_key",
            "kafka_partition",
            "kafka_offset",
            "kafka_timestamp",
            current_timestamp().alias("ingestion_ts"),
        )
        .withColumn("event_ts", to_timestamp(col("event_ts")))
    )

    query = (
        parsed.writeStream.format("delta")
        .option("checkpointLocation", f"{CHECKPOINT_BASE}occupancy/")
        .outputMode("append")
        .trigger(processingTime="10 seconds")
        .start(f"{DELTA_BASE}occupancy_raw/")
    )
    logger.info("occupancy_bronze_stream_started")
    query.awaitTermination()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bronze Layer Writer")
    parser.add_argument("--stream", choices=["sensors", "occupancy", "both"], default="both")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    spark = create_spark_session()

    if args.stream in ("sensors", "both"):
        build_sensor_bronze_stream(spark)
    if args.stream in ("occupancy", "both"):
        build_occupancy_bronze_stream(spark)


if __name__ == "__main__":
    main()
