from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp, lit, when

from src.config.campus_um6p import BUILDING_METADATA, CAMPUS_NAME
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

DELTA_BASE = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")


class DimensionLoader:
    def __init__(self, spark: SparkSession) -> None:
        self.spark = spark

    def load_dim_building(self) -> None:
        data = [
            (
                bid,
                meta["building_name"],
                meta["surface_area_m2"],
                meta["orientation"],
                meta["hvac_model"],
                meta["year_built"],
            )
            for bid, meta in BUILDING_METADATA.items()
        ]
        df = self.spark.createDataFrame(
            data,
            ["building_id", "building_name", "surface_area_m2", "orientation", "hvac_model", "year_built"],
        )
        df = df.withColumn("effective_from", lit("2025-01-01")).withColumn("effective_to", lit(None).cast("string")).withColumn("is_current", lit(True))
        df.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}silver/dim/dim_building/")
        logger.info("dim_building_loaded", rows=df.count())

    def load_dim_room(self) -> None:
        data = [
            ("R101", "BLD-ENG", "F1", "lab", 40, 120.0, "LED-Panel-60W", "R101-HVAC"),
            ("R102", "BLD-ENG", "F1", "office", 10, 30.0, "LED-Panel-40W", "R102-HVAC"),
            ("R103", "BLD-ENG", "F1", "corridor", 0, 80.0, "LED-Tube-20W", None),
            ("R201", "BLD-MAIN", "F2", "classroom", 60, 90.0, "LED-Panel-60W", "R201-HVAC"),
            ("R202", "BLD-MAIN", "F2", "classroom", 60, 90.0, "LED-Panel-60W", "R202-HVAC"),
            ("R205", "BLD-MAIN", "F2", "classroom", 50, 75.0, "LED-Panel-60W", "R205-HVAC"),
            ("R301", "BLD-SCI", "F3", "lab", 30, 100.0, "LED-Panel-60W", "R301-HVAC"),
            ("R302", "BLD-SCI", "F3", "lab", 25, 85.0, "LED-Panel-60W", "R302-HVAC"),
        ]
        df = self.spark.createDataFrame(
            data,
            ["room_id", "building_id", "floor_id", "zone_type", "capacity", "room_surface_area", "lighting_fixture_id", "hvac_zone_id"],
        )
        df = df.withColumn("effective_from", lit("2025-01-01")).withColumn("effective_to", lit(None).cast("string")).withColumn("is_current", lit(True))
        df.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}silver/dim/dim_room/")
        logger.info("dim_room_loaded", rows=df.count())

    def load_dim_device(self) -> None:
        devices = []
        idx = 0
        for building in ["BLD-MAIN", "BLD-SCI", "BLD-ENG"]:
            prefix = building[4:7].lower()
            for room_num in ["101", "102", "201", "202", "205", "301", "302"]:
                for sensor_type in ["power_kwh", "temperature_c", "humidity_pct", "co2_ppm"]:
                    devices.append((
                        f"dev-{prefix}-{idx:04d}",
                        building,
                        f"R{room_num}",
                        sensor_type,
                        "1.2.0",
                        "2025-01-15",
                        True,
                    ))
                    idx += 1

        df = self.spark.createDataFrame(
            devices,
            ["device_id", "building_id", "room_id", "sensor_type", "firmware_version", "calibration_date", "is_active"],
        )
        df = df.withColumn("effective_from", lit("2025-01-01")).withColumn("effective_to", lit(None).cast("string")).withColumn("is_current", lit(True))
        df.write.format("delta").mode("overwrite").save(f"{DELTA_BASE}silver/dim/dim_device/")
        logger.info("dim_device_loaded", rows=df.count())

    def load_all(self) -> None:
        self.load_dim_building()
        self.load_dim_room()
        self.load_dim_device()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    spark = (
        SparkSession.builder.appName("DimensionLoader")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.hadoop.fs.s3a.endpoint", os.getenv("S3_ENDPOINT", "http://localhost:9000"))
        .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )

    loader = DimensionLoader(spark)
    loader.load_all()
    spark.stop()


if __name__ == "__main__":
    main()
