"""
pipeline_1_data/spark_jobs/bronze_ingest.py

Spark Structured Streaming: Kafka → Delta Lake Bronze (raw, append-only).
Run with:
  spark-submit --packages io.delta:delta-spark_2.12:3.1.0,\
    org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1 \
    pipeline_1_data/spark_jobs/bronze_ingest.py
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, current_timestamp
from pyspark.sql.types import (
    StructType, StructField,
    IntegerType, StringType, DoubleType,
)

# ── Spark Session ─────────────────────────────────────────────────────────────
spark = (
    SparkSession.builder
    .appName("SmartEng-Bronze-Ingestion")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.streaming.schemaInference", "true")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# ── Schemas ───────────────────────────────────────────────────────────────────
CONSUMPTION_SCHEMA = StructType([
    StructField("building_id",    IntegerType(), True),
    StructField("meter",          IntegerType(), True),
    StructField("timestamp",      StringType(),  True),
    StructField("meter_reading",  DoubleType(),  True),
    StructField("ingestion_ts",   StringType(),  True),
    StructField("source_id",      StringType(),  True),
    StructField("schema_version", StringType(),  True),
])

WEATHER_SCHEMA = StructType([
    StructField("site_id",            IntegerType(), True),
    StructField("timestamp",          StringType(),  True),
    StructField("air_temperature",    DoubleType(),  True),
    StructField("cloud_coverage",     DoubleType(),  True),
    StructField("dew_temperature",    DoubleType(),  True),
    StructField("precip_depth_1_hr",  DoubleType(),  True),
    StructField("sea_level_pressure", DoubleType(),  True),
    StructField("wind_speed",         DoubleType(),  True),
    StructField("ingestion_ts",       StringType(),  True),
    StructField("schema_version",     StringType(),  True),
])

KAFKA_BOOTSTRAP = "localhost:9092"
BRONZE_CONSUMPTION = "delta/bronze/consumption"
BRONZE_WEATHER     = "delta/bronze/weather"
CKPT_CONSUMPTION   = "checkpoints/bronze_consumption"
CKPT_WEATHER       = "checkpoints/bronze_weather"


def read_kafka(topic: str):
    return (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", topic)
        .option("startingOffsets", "earliest")
        .option("maxOffsetsPerTrigger", 100_000)
        .load()
    )


def parse_stream(raw_stream, schema: StructType):
    return (
        raw_stream
        .select(
            from_json(col("value").cast("string"), schema).alias("d"),
            col("offset").alias("kafka_offset"),
            col("partition").alias("kafka_partition"),
            col("timestamp").alias("kafka_ts"),
        )
        .select("d.*", "kafka_offset", "kafka_partition", "kafka_ts")
        .withColumn("spark_ingest_ts", current_timestamp())
    )


# ── Consumption Bronze ────────────────────────────────────────────────────────
q1 = (
    parse_stream(read_kafka("raw_consumption"), CONSUMPTION_SCHEMA)
    .writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", CKPT_CONSUMPTION)
    .option("mergeSchema", "true")
    .trigger(processingTime="30 seconds")
    .start(BRONZE_CONSUMPTION)
)

# ── Weather Bronze ────────────────────────────────────────────────────────────
q2 = (
    parse_stream(read_kafka("raw_weather"), WEATHER_SCHEMA)
    .writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", CKPT_WEATHER)
    .option("mergeSchema", "true")
    .trigger(processingTime="30 seconds")
    .start(BRONZE_WEATHER)
)

spark.streams.awaitAnyTermination()
