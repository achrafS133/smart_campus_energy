"""
smart_campus_medallion_pipeline.py

Production-Grade Real-Time Data Pipeline
Smart Campus Energy Optimization Platform — Medallion Architecture (Bronze → Silver → Gold)

Architecture:
  ┌─────────────────────────────────────────────────────────────────────┐
  │  STREAMING LANDING DIR (simulates Kafka)                            │
  │    streaming_landing/meter/*.csv    (building meter logs)           │
  │    streaming_landing/weather/*.csv  (hourly weather updates)        │
  └────────┬────────────────────────────────────┬───────────────────────┘
           │ readStream                        │ readStream
  ┌────────▼────────┐                 ┌────────▼────────┐
  │  BRONZE LAYER   │                 │  BRONZE LAYER    │
  │  campus_raw_iot │                 │  campus_raw_iot  │
  │  (unified Delta │◄───────────────┤  (weather +      │
  │   append-only)  │  union by tag   │   meter merged)  │
  └────────┬────────┘                 └──────────────────┘
           │ readStream + foreachBatch
  ┌────────▼────────────────────────────────────────────────────────────┐
  │  SILVER LAYER: campus_enriched_iot                                  │
  │    • Lowercase + trim column names                                  │
  │    • Filter negative meter readings (corrupted data)                │
  │    • Null imputation (coalesce strategy)                            │
  │    • TIMEZONE ALIGNMENT: Site 1 (UK) UTC→local shift +8h            │
  │    • LEFT JOIN with building_metadata (square_feet, primary_use)    │
  │    • LEFT JOIN with leak ground-truth (meter_reading_leak)          │
  │    • Data quality metrics logging per micro-batch                   │
  └────────┬────────────────────────────────────────────────────────────┘
           │ readStream + foreachBatch
  ┌────────▼────────────────────────────────────────────────────────────┐
  │  GOLD LAYER:                                                        │
  │    1) campus_energy_predictions — ML inference on streaming data    │
  │       • Placeholder inference function (swap for LightGBM/XGBoost)  │
  │       • Appends (ts, building_id, meter, actual, predicted)         │
  │                                                                      │
  │    2) actuator_commands — HVAC/Lighting control logic               │
  │       • 1-hour tumbling window aggregation                          │
  │       • Night-hours filter (22:00–06:00 local)                      │
  │       • Education buildings: dynamic threshold = μ + 2σ             │
  │       • If actual > threshold → emit POWER_DOWN JSON command        │
  └──────────────────────────────────────────────────────────────────────┘

Run:
  spark-submit \
    --packages io.delta:delta-spark_2.12:3.1.0 \
    smart_campus_medallion_pipeline.py

Or with the workflow runner:
  python workflow.py --step medallion
"""

from datetime import datetime, timezone
from pathlib import Path

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import (
    col, lit, when, isnan, coalesce,
    to_timestamp, current_timestamp, hour,
    struct, to_json, avg, stddev, count, max as _max,
    window, expr, broadcast,
)
from pyspark.sql.types import (
    StructType, StructField,
    IntegerType, StringType, DoubleType, TimestampType,
)

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

PROJECT_ROOT = Path(__file__).parent

STREAMING_LANDING_METER   = str(PROJECT_ROOT / "streaming_landing" / "meter")
STREAMING_LANDING_WEATHER = str(PROJECT_ROOT / "streaming_landing" / "weather")

DELTA_BRONZE     = str(PROJECT_ROOT / "delta" / "bronze" / "campus_raw_iot")
DELTA_SILVER     = str(PROJECT_ROOT / "delta" / "silver" / "campus_enriched_iot")
DELTA_GOLD_PRED  = str(PROJECT_ROOT / "delta" / "gold" / "campus_energy_predictions")
DELTA_GOLD_ACT   = str(PROJECT_ROOT / "delta" / "gold" / "actuator_commands")

CKPT_BRONZE       = str(PROJECT_ROOT / "checkpoints" / "bronze_campus_raw_iot")
CKPT_SILVER       = str(PROJECT_ROOT / "checkpoints" / "silver_campus_enriched_iot")
CKPT_GOLD_PRED    = str(PROJECT_ROOT / "checkpoints" / "gold_predictions")
CKPT_GOLD_ACT     = str(PROJECT_ROOT / "checkpoints" / "gold_actuator")

BUILDING_META_CSV  = str(PROJECT_ROOT / "data" / "building_metadata.csv")
LEAK_GT_CSV        = str(PROJECT_ROOT / "data" / "leak_ground_truth.csv")

WATERMARK_DELAY    = "2 hours"
TRIGGER_INTERVAL   = "30 seconds"
BRONZE_TRIGGER     = "15 seconds"

NIGHT_HOUR_START   = 22
NIGHT_HOUR_END     = 6
THRESHOLD_SIGMA_K  = 2.0
SITE1_TZ_OFFSET_H  = 8

# ══════════════════════════════════════════════════════════════════════════════
# SPARK SESSION
# ══════════════════════════════════════════════════════════════════════════════

spark = (
    SparkSession.builder
    .appName("SmartCampus-Medallion-Pipeline")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.sql.streaming.schemaInference", "true")
    .config("spark.sql.streaming.forceDeleteTempCheckpointLocation", "true")
    .config("spark.delta.schema.check.writeIncompatibleChange", "false")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# ══════════════════════════════════════════════════════════════════════════════
# EXPLICIT SCHEMAS (prevents schema-inference drift across micro-batches)
# ══════════════════════════════════════════════════════════════════════════════

METER_SCHEMA = StructType([
    StructField("building_id",    IntegerType(), True),
    StructField("meter",          IntegerType(), True),
    StructField("timestamp",      StringType(),  True),
    StructField("meter_reading",  DoubleType(),  True),
    StructField("ingestion_ts",   StringType(),  True),
    StructField("source_id",      StringType(),  True),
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

BUILDING_META_SCHEMA = StructType([
    StructField("site_id",     IntegerType(), True),
    StructField("building_id", IntegerType(), True),
    StructField("primary_use", StringType(),  True),
    StructField("square_feet", DoubleType(),  True),
    StructField("year_built",  IntegerType(), True),
    StructField("floor_count", IntegerType(), True),
])

LEAK_GT_SCHEMA = StructType([
    StructField("building_id",         IntegerType(), True),
    StructField("meter",               IntegerType(), True),
    StructField("timestamp",           TimestampType(), True),
    StructField("meter_reading_leak",  DoubleType(),  True),
])

# ══════════════════════════════════════════════════════════════════════════════
# STATIC REFERENCE DATA  (broadcast for stream-static joins)
# ══════════════════════════════════════════════════════════════════════════════

building_meta_df = (
    spark.read
    .option("header", "true")
    .schema(BUILDING_META_SCHEMA)
    .csv(BUILDING_META_CSV)
    .select("building_id", "site_id", "primary_use", "square_feet",
            "year_built", "floor_count")
    .cache()
)
building_meta_df.count()

leak_gt_df = None
if Path(LEAK_GT_CSV).exists():
    leak_gt_df = (
        spark.read
        .option("header", "true")
        .schema(LEAK_GT_SCHEMA)
        .csv(LEAK_GT_CSV)
        .withColumnRenamed("timestamp", "leak_ts")
        .cache()
    )
    leak_gt_df.count()
    print(f"[INIT] Leak ground-truth loaded: {leak_gt_df.count():,} rows")
else:
    print("[INIT] Leak ground-truth not found — continuous DQ check will be skipped.")


# ══════════════════════════════════════════════════════════════════════════════
#  1. BRONZE LAYER  —  Raw Ingestion
# ══════════════════════════════════════════════════════════════════════════════
#
#  Simulates real-time streaming ingestion by reading CSV files dropped into
#  landing directories (mimicking Kafka topic partitions). Each micro-batch
#  is appended directly into the Bronze Delta table with no transformation —
#  the raw data is preserved verbatim for auditability and replay.
# ──────────────────────────────────────────────────────────────────────────────

def create_bronze_queries():
    """
    Build and return the Bronze streaming queries.

    Two independent streams (meter + weather) are unified into a single
    Bronze Delta table by normalising them into a common event schema
    tagged by `record_type` = {'meter', 'weather'}.
    """

    # ── Meter stream ───────────────────────────────────────────────────────
    meter_stream = (
        spark.readStream
        .format("csv")
        .option("header", "true")
        .option("mode", "DROPMALFORMED")
        .schema(METER_SCHEMA)
        .load(STREAMING_LANDING_METER)
        .withColumn("record_type", lit("meter"))
        .withColumn("spark_ingest_ts", current_timestamp())
    )

    # ── Weather stream ─────────────────────────────────────────────────────
    weather_stream = (
        spark.readStream
        .format("csv")
        .option("header", "true")
        .option("mode", "DROPMALFORMED")
        .schema(WEATHER_SCHEMA)
        .load(STREAMING_LANDING_WEATHER)
        .withColumn("record_type", lit("weather"))
        .withColumn("spark_ingest_ts", current_timestamp())
    )

    # ── Write meter to Bronze ──────────────────────────────────────────────
    q_meter = (
        meter_stream.writeStream
        .format("delta")
        .outputMode("append")
        .option("checkpointLocation", CKPT_BRONZE + "_meter")
        .option("mergeSchema", "true")
        .trigger(processingTime=BRONZE_TRIGGER)
        .start(DELTA_BRONZE + "_meter")
    )

    # ── Write weather to Bronze ───────────────────────────────────────────
    q_weather = (
        weather_stream.writeStream
        .format("delta")
        .outputMode("append")
        .option("checkpointLocation", CKPT_BRONZE + "_weather")
        .option("mergeSchema", "true")
        .trigger(processingTime=BRONZE_TRIGGER)
        .start(DELTA_BRONZE + "_weather")
    )

    print("[BRONZE] Streaming queries started for meter + weather landing zones.")
    return q_meter, q_weather


# ══════════════════════════════════════════════════════════════════════════════
#  2. SILVER LAYER  —  Enrichment & Quality Gate
# ══════════════════════════════════════════════════════════════════════════════
#
#  The Silver layer reads the Bronze unified stream and applies:
#    a) Column-name standardisation (lowercase, trimmed)
#    b) Null handling & negative-reading elimination
#    c) TIMEZONE ALIGNMENT for Site 1 (UK campus data):
#       ASHRAE weather timestamps for Site 1 are in UTC but building
#       meter logs are in local time (UTC+8 per competition analysis).
#       We shift the weather timestamps by +8h to align with building
#       operations for correct consumption-weather correlation.
#    d) Enrichment join with static building metadata
#    e) Optional ground-truth leak join for continuous DQ tracking
# ──────────────────────────────────────────────────────────────────────────────

def silver_transform_meter(batch_df: DataFrame, batch_id: int):
    """
    foreachBatch callback: Bronze meter → Silver enriched.

    Steps:
      1. Parse & standardise timestamps
      2. Join with building metadata to resolve site_id
      3. Apply Site 1 timezone alignment (UTC → local, +8h offset)
      4. Filter out corrupted negative meter readings
      5. Impute nulls in meter_reading → 0.0
      6. Enrich with weather data (stream-static join from Silver weather Delta)
      7. Optionally join with leak ground-truth for DQ monitoring
      8. Write to Silver Delta with merge (idempotent upsert)
    """
    from delta.tables import DeltaTable

    if batch_df.count() == 0:
        return

    df = batch_df

    # ── 1. Standardise column names ────────────────────────────────────────
    for c in df.columns:
        df = df.withColumnRenamed(c, c.strip().lower())

    # ── 2. Parse timestamp ────────────────────────────────────────────────
    df = df.withColumn("event_ts",
                       to_timestamp(col("timestamp"),
                                    "yyyy-MM-dd HH:mm:ss"))

    # ── 3. Join with building metadata to resolve site_id ──────────────────
    df = (
        df
        .join(broadcast(building_meta_df), on="building_id", how="left")
    )

    # ── 4. Site 1 timezone alignment ──────────────────────────────────────
    #    The ASHRAE competition revealed that Site 1 weather data uses UTC
    #    while the meter data uses local time (approx UTC+8). To correctly
    #    correlate weather with energy consumption we shift the meter
    #    timestamps forward by the offset so they align with weather data.
    df = (
        df
        .withColumn(
            "event_ts_aligned",
            when(col("site_id") == 1,
                 col("event_ts") + expr(f"INTERVAL {SITE1_TZ_OFFSET_H} HOURS"))
            .otherwise(col("event_ts"))
        )
    )

    # ── 5. Quality gate: null & negative handling ─────────────────────────
    df = (
        df
        .withColumn("is_null_reading",
                    col("meter_reading").isNull() | isnan("meter_reading"))
        .withColumn("is_negative_reading",
                    when(col("meter_reading") < 0, True).otherwise(False))
        .withColumn("reading_kwh",
                    when(col("is_null_reading") | col("is_negative_reading"),
                         lit(0.0))
                    .otherwise(col("meter_reading")))
    )

    # ── 6. Enrich with weather data (stream-static join) ──────────────────
    #    Read the latest version of the Silver weather Delta table which
    #    has already been timezone-aligned and null-imputed. Join on
    #    (site_id, event_ts_aligned) to attach weather features to each
    #    meter reading. This makes weather columns available downstream
    #    for Gold-layer ML inference.
    silver_weather_path = DELTA_SILVER + "_weather"
    if DeltaTable.isDeltaTable(spark, silver_weather_path):
        weather_raw = spark.read.format("delta").load(silver_weather_path)
        weather_select = []
        for c in weather_raw.columns:
            if c == "site_id":
                weather_select.append(col(c).alias("weather_site_id"))
            elif c == "event_ts_aligned":
                weather_select.append(col(c).alias("weather_ts_aligned"))
            elif c == "ingestion_ts":
                weather_select.append(col(c).alias("weather_ingestion_ts"))
            elif c == "schema_version":
                weather_select.append(col(c).alias("weather_schema_version"))
            elif c == "processed_ts":
                weather_select.append(col(c).alias("weather_processed_ts"))
            else:
                weather_select.append(col(c))
        weather_df = broadcast(weather_raw.select(weather_select))

        df = (
            df
            .join(
                weather_df,
                on=(col("site_id") == col("weather_site_id")) &
                   (col("event_ts_aligned") == col("weather_ts_aligned")),
                how="left"
            )
            .drop(col("weather_site_id"))
            .drop(col("weather_ts_aligned"))
        )

    # ── 7. Deduplicate on natural key ─────────────────────────────────────
    df = df.dropDuplicates(["building_id", "meter", "event_ts_aligned"])

    # ── 8. Ground-truth leak join (DQ monitoring) ────────────────────────
    if leak_gt_df is not None:
        leak_alias = leak_gt_df.alias("leak")
        df_alias   = df.alias("main")

        df = (
            df_alias.join(
                leak_alias,
                on=(col("main.building_id") == col("leak.building_id")) &
                   (col("main.meter") == col("leak.meter")) &
                   (col("main.event_ts_aligned") == col("leak.leak_ts")),
                how="left"
            )
            .drop(col("leak.building_id"))
            .drop(col("leak.meter"))
            .drop(col("leak.leak_ts"))
        )

    # ── 9. Processing timestamp ───────────────────────────────────────────
    df = df.withColumn("processed_ts", current_timestamp())

    # ── 10. Data quality report ───────────────────────────────────────────
    total   = df.count()
    nulls   = df.filter(col("is_null_reading")).count()
    negs    = df.filter(col("is_negative_reading")).count()
    ratio   = nulls / total if total > 0 else 0.0

    dq_status = "OK"
    if ratio > 0.05:
        dq_status = "ALERT"
    if negs > 0:
        dq_status = "ALERT"

    print(f"[SILVER DQ] Batch {batch_id} | total={total:,} "
          f"nulls={nulls} negatives={negs} null_ratio={ratio:.2%} "
          f"status={dq_status}")

    if leak_gt_df is not None and "meter_reading_leak" in df.columns:
        leak_joined = df.filter(col("meter_reading_leak").isNotNull()).count()
        print(f"[SILVER DQ] Batch {batch_id} | leak-ground-truth matches="
              f"{leak_joined:,}")

    # ── 11. Write to Silver Delta (idempotent merge) ──────────────────────
    if not DeltaTable.isDeltaTable(spark, DELTA_SILVER):
        df.write.format("delta").mode("overwrite").save(DELTA_SILVER)
    else:
        silver_tbl = DeltaTable.forPath(spark, DELTA_SILVER)
        merge_cond = (
            "silver.building_id = updates.building_id "
            "AND silver.meter = updates.meter "
            "AND silver.event_ts_aligned = updates.event_ts_aligned"
        )
        (silver_tbl.alias("silver")
         .merge(df.alias("updates"), merge_cond)
         .whenNotMatchedInsertAll()
         .execute())


def silver_transform_weather(batch_df: DataFrame, batch_id: int):
    """
    foreachBatch callback: Bronze weather → Silver enriched weather.

    Applies:
      1. Lowercase + trim column names
      2. Timestamp parsing with Site 1 timezone alignment
      3. Null imputation for weather metrics (sensible defaults)
      4. Deduplication on (site_id, event_ts)
    """
    from delta.tables import DeltaTable

    if batch_df.count() == 0:
        return

    df = batch_df

    for c in df.columns:
        df = df.withColumnRenamed(c, c.strip().lower())

    df = df.withColumn("event_ts",
                       to_timestamp(col("timestamp"),
                                    "yyyy-MM-dd HH:mm:ss"))

    # Site 1 timezone alignment: shift weather timestamps for UK campus
    df = (
        df
        .withColumn(
            "event_ts_aligned",
            when(col("site_id") == 1,
                 col("event_ts") + expr(f"INTERVAL {SITE1_TZ_OFFSET_H} HOURS"))
            .otherwise(col("event_ts"))
        )
    )

    # Null imputation with ASHRAE-aware defaults
    df = (
        df
        .withColumn("air_temperature",
                    coalesce(col("air_temperature"), lit(15.0)))
        .withColumn("dew_temperature",
                    coalesce(col("dew_temperature"), lit(10.0)))
        .withColumn("wind_speed",
                    coalesce(col("wind_speed"), lit(0.0)))
        .withColumn("cloud_coverage",
                    coalesce(col("cloud_coverage"), lit(0.0)))
        .withColumn("precip_depth_1_hr",
                    coalesce(col("precip_depth_1_hr"), lit(0.0)))
        .withColumn("sea_level_pressure",
                    coalesce(col("sea_level_pressure"), lit(1013.0)))
        .dropDuplicates(["site_id", "event_ts_aligned"])
        .withColumn("processed_ts", current_timestamp())
    )

    silver_weather_path = DELTA_SILVER + "_weather"
    if not DeltaTable.isDeltaTable(spark, silver_weather_path):
        df.write.format("delta").mode("overwrite").save(silver_weather_path)
    else:
        silver_tbl = DeltaTable.forPath(spark, silver_weather_path)
        merge_cond = ("silver.site_id = updates.site_id "
                      "AND silver.event_ts_aligned = updates.event_ts_aligned")
        (silver_tbl.alias("silver")
         .merge(df.alias("updates"), merge_cond)
         .whenNotMatchedInsertAll()
         .execute())

    total = df.count()
    print(f"[SILVER WEATHER] Batch {batch_id} | total={total:,}")


def create_silver_queries():
    """
    Build and return Silver streaming queries.

    Reads from Bronze Delta tables (meter + weather) and applies
    per-batch transformations via foreachBatch.
    """
    # ── Meter: Bronze → Silver ────────────────────────────────────────────
    bronze_meter_stream = (
        spark.readStream
        .format("delta")
        .option("ignoreChanges", "true")
        .load(DELTA_BRONZE + "_meter")
        .withWatermark("timestamp", WATERMARK_DELAY)
    )

    q_silver_meter = (
        bronze_meter_stream.writeStream
        .foreachBatch(silver_transform_meter)
        .option("checkpointLocation", CKPT_SILVER + "_meter")
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    # ── Weather: Bronze → Silver ──────────────────────────────────────────
    bronze_weather_stream = (
        spark.readStream
        .format("delta")
        .option("ignoreChanges", "true")
        .load(DELTA_BRONZE + "_weather")
        .withWatermark("timestamp", WATERMARK_DELAY)
    )

    q_silver_weather = (
        bronze_weather_stream.writeStream
        .foreachBatch(silver_transform_weather)
        .option("checkpointLocation", CKPT_SILVER + "_weather")
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    print("[SILVER] Streaming queries started for meter + weather enrichment.")
    return q_silver_meter, q_silver_weather


# ══════════════════════════════════════════════════════════════════════════════
#  3. GOLD LAYER  —  ML Inference & Actuator Control Logic
# ══════════════════════════════════════════════════════════════════════════════
#
#  The Gold layer implements two business-level streaming transformations:
#
#  3A) campus_energy_predictions:
#      Reads from silver.campus_enriched_iot, applies ML inference (placeholder
#      function that simulates a LightGBM/XGBoost model), and appends results
#      with (timestamp, building_id, meter, actual_reading, predicted_reading).
#
#  3B) actuator_commands:
#      Implements windowed aggregation (1-hour tumbling window) with
#      watermarking. For 'Education' buildings during night hours (22:00–06:00),
#      if the actual or predicted reading exceeds a dynamic threshold
#      (μ + 2σ computed over the window), a POWER_DOWN JSON command is
#      emitted to instruct HVAC/Lighting systems to reduce output.
# ──────────────────────────────────────────────────────────────────────────────

# ── 3A. ML Inference Placeholder ──────────────────────────────────────────
#
#  In production, replace `predict_energy` with a call to a loaded MLmodel
#  artifact (e.g., via mlflow.pyfunc.load_model or a pretrained LightGBM
#  Booster). The function signature remains (features_df) → predictions.
# ──────────────────────────────────────────────────────────────────────────

def predict_energy(df: DataFrame) -> DataFrame:
    """
    Placeholder ML inference function.

    Simulates a trained model (LightGBM / XGBoost) prediction by computing
    a physics-informed baseline estimate:

        predicted_kwh = base_load
                       + (square_feet / 1000) * sqft_factor
                       + HDD * hdd_factor
                       + CDD * cdd_factor
                       + hour_of_day * hour_factor
                       + noise

    This produces realistic, non-trivial predictions that vary with building
    characteristics, weather, and time-of-day — suitable for end-to-end
    pipeline validation. Replace with actual model inference in production.

    Args:
        df: Silver-enriched DataFrame with building + weather features.

    Returns:
        DataFrame with an additional `predicted_reading` column (DoubleType).
    """
    T_REF = 18.3

    return (
        df
        .withColumn("air_temperature",
                    coalesce(col("air_temperature"), lit(15.0)))
        .withColumn("wind_speed",
                    coalesce(col("wind_speed"), lit(0.0)))
        .withColumn("hdd", when(lit(T_REF) - col("air_temperature") > 0,
                                lit(T_REF) - col("air_temperature")).otherwise(lit(0.0)))
        .withColumn("cdd", when(col("air_temperature") - lit(T_REF) > 0,
                                col("air_temperature") - lit(T_REF)).otherwise(lit(0.0)))
        .withColumn("hour_of_day", hour(col("event_ts_aligned")))
        .withColumn("square_feet",
                    coalesce(col("square_feet"), lit(1000.0)))
        .withColumn("predicted_reading",
            lit(50.0)
            + (col("square_feet") / lit(1000.0)) * lit(3.5)
            + col("hdd") * lit(2.0)
            + col("cdd") * lit(1.5)
            + col("hour_of_day") * lit(0.8)
            + (col("wind_speed") * lit(0.3))
        )
    )


# ── 3A. Gold Prediction Transform ─────────────────────────────────────────

def gold_transform_predictions(batch_df: DataFrame, batch_id: int):
    """
    foreachBatch: Silver enriched → Gold predictions.

    1. Apply ML inference (predict_energy) on the streaming batch.
    2. Select business-level output columns.
    3. Append to Delta table: gold.campus_energy_predictions.
    """
    if batch_df.count() == 0:
        return

    df = predict_energy(batch_df)

    output = (
        df.select(
            col("event_ts_aligned").alias("timestamp"),
            col("building_id"),
            col("meter"),
            col("reading_kwh").alias("actual_reading"),
            col("predicted_reading"),
            col("primary_use"),
            col("site_id"),
            col("square_feet"),
            current_timestamp().alias("prediction_ts"),
        )
    )

    output.write.format("delta").mode("append").save(DELTA_GOLD_PRED)

    count = output.count()
    print(f"[GOLD PRED] Batch {batch_id} | predictions={count:,}")


# ── 3B. Actuator Control Logic Transform ─────────────────────────────────
#
#  Implements continuous watermarking + 1-hour window aggregation.
#  For each window, computes mean + stddev of actual and predicted readings.
#  If an 'Education' building's readings exceed μ + kσ during night hours
#  (22:00–06:00), generates a JSON POWER_DOWN command for HVAC/Lighting.
# ──────────────────────────────────────────────────────────────────────────

def gold_transform_actuator(batch_df: DataFrame, batch_id: int):
    """
    foreachBatch: Silver enriched → Gold actuator commands.

    1. Filter to Education buildings only.
    2. Apply 1-hour tumbling window aggregation with watermark.
    3. Compute dynamic threshold = mean + 2*stddev per building per window.
    4. If night hours (22:00–06:00) and reading exceeds threshold,
       emit POWER_DOWN actuator command.
    """
    if batch_df.count() == 0:
        return

    df = batch_df.filter(col("primary_use") == "Education")

    if df.count() == 0:
        return

    # ── Apply ML inference to get predicted_reading for actuator logic ────
    df = predict_energy(df)

    # ── Extract hour of day (from aligned timestamp) for night filter ─────
    df = df.withColumn("hour_of_day", hour(col("event_ts_aligned")))

    # ── Tumbling 1-hour window aggregation per building ────────────────────
    windowed = (
        df
        .withWatermark("event_ts_aligned", WATERMARK_DELAY)
        .groupBy(
            col("building_id"),
            col("site_id"),
            col("primary_use"),
            col("square_feet"),
            window(col("event_ts_aligned"), "1 hour"),
        )
        .agg(
            avg("reading_kwh").alias("mean_actual"),
            stddev("reading_kwh").alias("stddev_actual"),
            avg("predicted_reading").alias("mean_predicted"),
            stddev("predicted_reading").alias("stddev_predicted"),
            _max("reading_kwh").alias("max_actual"),
            _max("predicted_reading").alias("max_predicted"),
            count("*").alias("event_count"),
        )
    )

    # ── Compute dynamic thresholds ────────────────────────────────────────
    windowed = (
        windowed
        .withColumn("threshold_actual",
                    col("mean_actual") + lit(THRESHOLD_SIGMA_K) * coalesce(col("stddev_actual"), lit(0.0)))
        .withColumn("threshold_predicted",
                    col("mean_predicted") + lit(THRESHOLD_SIGMA_K) * coalesce(col("stddev_predicted"), lit(0.0)))
    )

    # ── Night hours filter: use window end to determine hour ─────────────
    #    window.end is the exclusive upper bound of the tumbling window.
    #    A window covering 22:00–23:00 has window.start=22:00, window.end=23:00.
    windowed = (
        windowed
        .withColumn("window_hour", hour(col("window.start")))
        .withColumn("is_night",
                    (col("window_hour") >= NIGHT_HOUR_START) |
                    (col("window_hour") < NIGHT_HOUR_END))
    )

    # ── Trigger conditions: actual OR predicted exceeds threshold ─────────
    violations = (
        windowed
        .filter(col("is_night"))
        .filter(
            (col("max_actual") > col("threshold_actual")) |
            (col("max_predicted") > col("threshold_predicted"))
        )
    )

    if violations.count() == 0:
        return

    # ── Build actuator command JSON payload ───────────────────────────────
    now_iso = datetime.now(timezone.utc).isoformat()

    commands = (
        violations
        .withColumn("command_id",
                    expr("uuid()"))
        .withColumn("command_type", lit("POWER_DOWN"))
        .withColumn("target_system", lit("HVAC_LIGHTING"))
        .withColumn("command_ts", lit(now_iso))
        .withColumn("payload", to_json(struct(
            col("building_id"),
            col("site_id"),
            col("command_type"),
            col("target_system"),
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            col("mean_actual"),
            col("threshold_actual"),
            col("mean_predicted"),
            col("threshold_predicted"),
            col("max_actual"),
            col("max_predicted"),
            lit("Reduce HVAC setpoint by -3°C. Dim lighting to 30%. "
                "Defer non-essential loads.").alias("action"),
            lit(now_iso).alias("issued_at"),
        )))
        .select(
            col("command_id"),
            col("building_id"),
            col("site_id"),
            col("command_type"),
            col("target_system"),
            col("window.start").alias("window_start"),
            col("window.end").alias("window_end"),
            col("mean_actual"),
            col("threshold_actual"),
            col("mean_predicted"),
            col("threshold_predicted"),
            col("payload"),
            col("command_ts"),
        )
    )

    commands.write.format("delta").mode("append").save(DELTA_GOLD_ACT)

    n = commands.count()
    print(f"[GOLD ACTUATOR] Batch {batch_id} | commands_issued={n}")


def create_gold_queries():
    """
    Build and return Gold streaming queries.

    Two Gold streams read from Silver Delta and apply:
      1) ML inference → campus_energy_predictions
      2) Actuator control logic → actuator_commands
    """
    # ── Silver enriched read (for predictions) ────────────────────────────
    silver_enriched = (
        spark.readStream
        .format("delta")
        .option("ignoreChanges", "true")
        .load(DELTA_SILVER)
        .withWatermark("event_ts_aligned", WATERMARK_DELAY)
    )

    q_gold_pred = (
        silver_enriched.writeStream
        .foreachBatch(gold_transform_predictions)
        .option("checkpointLocation", CKPT_GOLD_PRED)
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    # ── Silver enriched read (for actuator commands) ──────────────────────
    silver_enriched_act = (
        spark.readStream
        .format("delta")
        .option("ignoreChanges", "true")
        .load(DELTA_SILVER)
        .withWatermark("event_ts_aligned", WATERMARK_DELAY)
    )

    q_gold_act = (
        silver_enriched_act.writeStream
        .foreachBatch(gold_transform_actuator)
        .option("checkpointLocation", CKPT_GOLD_ACT)
        .trigger(processingTime=TRIGGER_INTERVAL)
        .start()
    )

    print("[GOLD] Streaming queries started for predictions + actuator logic.")
    return q_gold_pred, q_gold_act


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN  —  Orchestrate all three layers
# ══════════════════════════════════════════════════════════════════════════════

def main():
    """
    Launch the complete Medallion Architecture streaming pipeline.

    All three layers run concurrently as long-running Spark Structured
    Streaming queries. The driver thread blocks until any query fails
    or the process is signalled to stop.
    """
    print("=" * 72)
    print("  Smart Campus Energy Optimization — Medallion Pipeline")
    print("  Bronze (Ingestion) → Silver (Enrichment) → Gold (ML + Actuator)")
    print("=" * 72)

    # ── 1. Bronze: raw ingestion from streaming landing directories ───────
    print("\n[1/3] Starting BRONZE layer (raw ingestion)...")
    q_bronze_meter, q_bronze_weather = create_bronze_queries()

    # ── 2. Silver: enrichment + quality gate ──────────────────────────────
    print("\n[2/3] Starting SILVER layer (enrichment + DQ)...")
    q_silver_meter, q_silver_weather = create_silver_queries()

    # ── 3. Gold: ML inference + actuator control ──────────────────────────
    print("\n[3/3] Starting GOLD layer (ML inference + actuator logic)...")
    q_gold_pred, q_gold_act = create_gold_queries()

    # ── Block until any query terminates ───────────────────────────────────
    print("\n" + "=" * 72)
    print("  All 6 streaming queries active. Pipeline is running.")
    print("  Press Ctrl+C to graceful shutdown.")
    print("=" * 72 + "\n")

    spark.streams.awaitAnyTermination()


if __name__ == "__main__":
    main()
