"""
pipeline_1_data/spark_jobs/gold_aggregate.py

Spark batch job: Silver → Gold.
Joins consumption + weather, computes hourly aggregates + KPIs.
Can be run on a schedule (e.g., every hour via cron or Airflow).
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, hour, dayofweek, month, year,
    avg, stddev, max as spark_max, min as spark_min,
    window, date_trunc, when, greatest, lit,
)

spark = (
    SparkSession.builder
    .appName("SmartEng-Gold-Aggregate")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

SILVER_CONSUMPTION = "delta/silver/consumption"
SILVER_WEATHER     = "delta/silver/weather"
GOLD_HOURLY        = "delta/gold/hourly_features"

# ── Load Silver tables ────────────────────────────────────────────────────────
cons = spark.read.format("delta").load(SILVER_CONSUMPTION)
wea  = spark.read.format("delta").load(SILVER_WEATHER)

# ── Hourly consumption aggregation ───────────────────────────────────────────
cons_hourly = (
    cons
    .withColumn("hour_ts", date_trunc("hour", col("event_ts")))
    .groupBy("building_id", "site_id", "primary_use", "square_feet",
             "year_built", "floor_count", "meter", "hour_ts")
    .agg(
        avg("reading_kwh").alias("avg_kwh"),
        spark_max("reading_kwh").alias("max_kwh"),
        spark_min("reading_kwh").alias("min_kwh"),
        stddev("reading_kwh").alias("std_kwh"),
    )
)

# ── Hourly weather aggregation ────────────────────────────────────────────────
wea_hourly = (
    wea
    .withColumn("hour_ts", date_trunc("hour", col("event_ts")))
    .groupBy("site_id", "hour_ts")
    .agg(
        avg("air_temp_clean").alias("air_temperature"),
        avg("dew_temp_clean").alias("dew_temperature"),
        avg("wind_speed_clean").alias("wind_speed"),
        avg("cloud_coverage_clean").alias("cloud_coverage"),
        avg("precip_clean").alias("precip_depth"),
        avg("slp_clean").alias("sea_level_pressure"),
    )
)

# ── Join consumption + weather on (site_id, hour_ts) ─────────────────────────
T_REF = 18.3   # Reference temperature for HDD/CDD (65°F)

gold = (
    cons_hourly
    .join(wea_hourly, on=["site_id", "hour_ts"], how="left")
    # ── Temporal features ──────────────────────────────────────────────────
    .withColumn("hour_of_day", hour("hour_ts"))
    .withColumn("day_of_week", dayofweek("hour_ts"))
    .withColumn("month_of_year", month("hour_ts"))
    .withColumn("year_val", year("hour_ts"))
    # ── Degree-days ───────────────────────────────────────────────────────
    .withColumn("HDD", greatest(lit(T_REF) - col("air_temperature"), lit(0.0)))
    .withColumn("CDD", greatest(col("air_temperature") - lit(T_REF), lit(0.0)))
    # ── Intensity (consumption per sqft) ──────────────────────────────────
    .withColumn("intensity_kwh_sqft",
                when(col("square_feet") > 0,
                     col("avg_kwh") / col("square_feet"))
                .otherwise(lit(0.0)))
)

# ── Write to Gold ─────────────────────────────────────────────────────────────
(
    gold.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .partitionBy("year_val", "month_of_year")
    .save(GOLD_HOURLY)
)

count = gold.count()
print(f"[Gold] Written {count:,} rows to {GOLD_HOURLY}")
spark.stop()
