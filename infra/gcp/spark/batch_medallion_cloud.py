"""
Batch Medallion pipeline for cloud storage (GCP GCS or Azure ADLS).

Reads raw ASHRAE CSV from local data/ or cloud raw URI, writes Delta
Bronze → Silver → Gold to cloud-configured paths.

Run locally (tests cloud paths with env vars):
  set CLOUD_PROVIDER=gcp
  set GCS_DELTA_BUCKET=...
  python cloud/spark/batch_medallion_cloud.py

Run on GCP Dataproc:
  gcloud dataproc batches submit pyspark cloud/spark/batch_medallion_cloud.py ...

Run on Azure Synapse:
  spark-submit --packages io.delta:delta-spark_2.12:3.1.0 cloud/spark/batch_medallion_cloud.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    current_timestamp,
    hour,
    lit,
    month,
    to_timestamp,
    when,
    year,
)
from pyspark.sql.types import DoubleType, IntegerType

# Resolve cloud config
CLOUD_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CLOUD_DIR))
from config.settings import load_settings  # noqa: E402

cfg = load_settings()
PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_TRAIN = PROJECT_ROOT / "data" / "train.csv"
LOCAL_WEATHER = PROJECT_ROOT / "data" / "weather_train.csv"


def build_spark() -> SparkSession:
    builder = (
        SparkSession.builder.appName("SmartEng-Cloud-Medallion")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    )
    if cfg.provider.value == "gcp":
        builder = builder.config(
            "spark.hadoop.fs.gs.impl", "com.google.cloud.hadoop.fs.gcs.GcsFileSystem"
        )
    if cfg.provider.value == "azure":
        account = os.getenv("AZURE_STORAGE_ACCOUNT", "")
        key = os.getenv("AZURE_STORAGE_KEY", "")
        if account and key:
            builder = (
                builder
                .config(f"spark.hadoop.fs.azure.account.key.{account}.dfs.core.windows.net", key)
            )
    return builder.getOrCreate()


def bronze_layer(spark: SparkSession) -> None:
    print(f"[BRONZE] Reading train.csv from {LOCAL_TRAIN}")
    cons = (
        spark.read.option("header", True)
        .csv(str(LOCAL_TRAIN))
        .withColumn("ingestion_ts", current_timestamp())
        .withColumn("source_id", lit(f"ashrae-{cfg.provider.value}"))
    )
    cons.write.format("delta").mode("overwrite").save(cfg.bronze_consumption)
    print(f"[BRONZE] consumption → {cfg.bronze_consumption}")

    wea = (
        spark.read.option("header", True)
        .csv(str(LOCAL_WEATHER))
        .withColumn("ingestion_ts", current_timestamp())
    )
    wea.write.format("delta").mode("overwrite").save(cfg.bronze_weather)
    print(f"[BRONZE] weather → {cfg.bronze_weather}")


def silver_layer(spark: SparkSession) -> None:
    from pyspark.sql.functions import dayofweek

    cons = (
        spark.read.format("delta").load(cfg.bronze_consumption)
        .filter(col("meter") == 0)
        .withColumn("event_ts", to_timestamp(col("timestamp")))
        .filter(col("event_ts").isNotNull())
        .withColumn("reading_kwh", col("meter_reading").cast(DoubleType()))
        .withColumn("hour", hour(col("event_ts")))
        .withColumn("month", month(col("event_ts")))
        .withColumn("year", year(col("event_ts")))
        .withColumn("is_weekend", dayofweek(col("event_ts")).isin([1, 7]))
    )
    cons.write.format("delta").mode("overwrite").save(cfg.silver_consumption)
    print(f"[SILVER] consumption → {cfg.silver_consumption}")

    wea = (
        spark.read.format("delta").load(cfg.bronze_weather)
        .withColumn("event_ts", to_timestamp(col("timestamp")))
        .filter(col("event_ts").isNotNull())
    )
    wea.write.format("delta").mode("overwrite").save(cfg.silver_weather)
    print(f"[SILVER] weather → {cfg.silver_weather}")


def gold_layer(spark: SparkSession) -> None:
    cons = spark.read.format("delta").load(cfg.silver_consumption)
    wea = spark.read.format("delta").load(cfg.silver_weather)

    # Join consumption with weather via building → site (simplified: site_id=0 default)
    gold = (
        cons.groupBy("building_id", "event_ts", "hour", "month", "year", "is_weekend")
        .agg({"reading_kwh": "sum"})
        .withColumnRenamed("sum(reading_kwh)", "reading_kwh")
    )
    gold.write.format("delta").mode("overwrite").save(cfg.gold_hourly)
    print(f"[GOLD] hourly_features → {cfg.gold_hourly} rows={gold.count():,}")


def main() -> None:
    print(f"Cloud provider: {cfg.provider.value}")
    print(f"Delta base: {cfg.delta_base}")
    spark = build_spark()
    spark.sparkContext.setLogLevel("WARN")
    bronze_layer(spark)
    silver_layer(spark)
    gold_layer(spark)
    spark.stop()
    print("[DONE] Batch medallion complete.")


if __name__ == "__main__":
    main()
