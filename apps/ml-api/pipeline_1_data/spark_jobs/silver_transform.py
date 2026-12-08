"""
pipeline_1_data/spark_jobs/silver_transform.py

Spark job: Bronze → Silver.
Applies: schema enforcement, timestamp parsing, deduplication,
null handling, watermarking, join with building metadata.
"""

from pathlib import Path
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import (
    col, to_timestamp, when, isnan,
    current_timestamp, lit, coalesce,
)
from delta.tables import DeltaTable

spark = (
    SparkSession.builder
    .appName("SmartEng-Silver-Transform")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# ── Paths ─────────────────────────────────────────────────────────────────────
BRONZE_CONSUMPTION = "delta/bronze/consumption"
BRONZE_WEATHER     = "delta/bronze/weather"
SILVER_CONSUMPTION = "delta/silver/consumption"
SILVER_WEATHER     = "delta/silver/weather"
CKPT_SILVER_CONS   = "checkpoints/silver_consumption"
CKPT_SILVER_WEA    = "checkpoints/silver_weather"
META_FILE          = str(Path(__file__).parents[2] / "data" / "building_metadata.csv")

# ── Building metadata (static dimension) ────────────────────────────────────
building_meta = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "true")
    .csv(META_FILE)
    .select("building_id", "site_id", "primary_use", "square_feet",
            "year_built", "floor_count")
    .cache()
)


def quality_report(df: DataFrame, batch_id: int, layer: str):
    """Log data quality metrics for this micro-batch."""
    total = df.count()
    if total == 0:
        return
    nulls = df.filter(col("is_null_reading")).count()
    negs  = df.filter(col("is_negative_reading")).count()
    null_ratio = nulls / total
    if null_ratio > 0.05:
        print(f"[DQ ALERT] Batch {batch_id} {layer}: null_ratio={null_ratio:.2%} > 5% threshold")
    print(f"[DQ] Batch {batch_id} {layer}: total={total:,} nulls={nulls} negatives={negs} null_ratio={null_ratio:.2%}")


def write_silver(df: DataFrame, path: str, keys: list[str]):
    """Upsert into Silver Delta table."""
    if not DeltaTable.isDeltaTable(spark, path):
        df.write.format("delta").mode("overwrite").save(path)
        return
    silver = DeltaTable.forPath(spark, path)
    merge_condition = " AND ".join(f"silver.{k} = updates.{k}" for k in keys)
    (
        silver.alias("silver")
        .merge(df.alias("updates"), merge_condition)
        .whenNotMatchedInsertAll()
        .execute()
    )


# ── Consumption Silver ────────────────────────────────────────────────────────
def transform_consumption(batch_df: DataFrame, batch_id: int):
    if batch_df.count() == 0:
        return

    df = (
        batch_df
        # 1. Parse timestamp
        .withColumn("event_ts", to_timestamp("timestamp", "yyyy-MM-dd'T'HH:mm:ss"))
        # 2. Quality flags
        .withColumn("is_null_reading",
                    col("meter_reading").isNull() | isnan("meter_reading"))
        .withColumn("is_negative_reading",
                    when(col("meter_reading") < 0, True).otherwise(False))
        # 3. Impute nulls → 0, clamp negatives → 0
        .withColumn("reading_kwh",
                    when(col("is_null_reading") | col("is_negative_reading"), lit(0.0))
                    .otherwise(col("meter_reading")))
        # 4. Deduplicate
        .dropDuplicates(["building_id", "meter", "event_ts"])
        # 5. Watermark: drop events older than 2 hours
        .filter(col("event_ts") >= current_timestamp() - lit("2 hours").cast("interval"))
        # 6. Enrich with building metadata
        .join(building_meta, on="building_id", how="left")
        .withColumn("processed_ts", current_timestamp())
    )

    quality_report(df, batch_id, "consumption")
    write_silver(df, SILVER_CONSUMPTION,
                 keys=["building_id", "meter", "event_ts"])


# ── Weather Silver ────────────────────────────────────────────────────────────
def transform_weather(batch_df: DataFrame, batch_id: int):
    if batch_df.count() == 0:
        return

    df = (
        batch_df
        .withColumn("event_ts", to_timestamp("timestamp", "yyyy-MM-dd'T'HH:mm:ss"))
        .withColumn("air_temp_clean",
                    coalesce(col("air_temperature"), lit(15.0)))
        .withColumn("dew_temp_clean",
                    coalesce(col("dew_temperature"), lit(10.0)))
        .withColumn("wind_speed_clean",
                    coalesce(col("wind_speed"), lit(0.0)))
        .withColumn("cloud_coverage_clean",
                    coalesce(col("cloud_coverage"), lit(0.0)))
        .withColumn("precip_clean",
                    coalesce(col("precip_depth_1_hr"), lit(0.0)))
        .withColumn("slp_clean",
                    coalesce(col("sea_level_pressure"), lit(1013.0)))
        .dropDuplicates(["site_id", "event_ts"])
        .withColumn("processed_ts", current_timestamp())
    )

    write_silver(df, SILVER_WEATHER, keys=["site_id", "event_ts"])


# ── Launch streaming queries ──────────────────────────────────────────────────
q1 = (
    spark.readStream.format("delta")
    .option("ignoreChanges", "true")
    .load(BRONZE_CONSUMPTION)
    .writeStream
    .foreachBatch(transform_consumption)
    .option("checkpointLocation", CKPT_SILVER_CONS)
    .trigger(processingTime="60 seconds")
    .start()
)

q2 = (
    spark.readStream.format("delta")
    .option("ignoreChanges", "true")
    .load(BRONZE_WEATHER)
    .writeStream
    .foreachBatch(transform_weather)
    .option("checkpointLocation", CKPT_SILVER_WEA)
    .trigger(processingTime="60 seconds")
    .start()
)

spark.streams.awaitAnyTermination()
