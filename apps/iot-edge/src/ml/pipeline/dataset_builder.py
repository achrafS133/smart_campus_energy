from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

from src.config.repo_paths import leak_feather_candidates


class DatasetBuilder:
    def __init__(self, config_path: str = "config/ml/training_config.yaml") -> None:
        with open(config_path) as f:
            self.config = yaml.safe_load(f)
        self.extract_cfg = self.config["extract"]

    # ------------------------------------------------------------------ #
    # Source selection
    # ------------------------------------------------------------------ #
    def build(self, source: str = "ashrae", spark_session: Any = None) -> "DatasetBuilder":
        if source == "delta":
            return self.extract_from_delta(spark_session=spark_session)
        return self.build_from_ashrae()

    def extract_from_delta(self, spark_session=None) -> "DatasetBuilder":
        logger.info("extracting_training_data", start=self.extract_cfg["start_date"], end=self.extract_cfg["end_date"])
        delta_base = os.getenv("DELTA_BASE", "s3a://smart-campus-delta/")
        if spark_session is None:
            from pyspark.sql import SparkSession
            spark_session = (
                SparkSession.builder.appName("DatasetBuilder")
                .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
                .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
                .config("spark.hadoop.fs.s3a.endpoint", os.getenv("S3_ENDPOINT", "http://localhost:9000"))
                .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
                .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin"))
                .config("spark.hadoop.fs.s3a.path.style.access", "true")
                .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
                .getOrCreate()
            )

        target_rooms = self.extract_cfg["target_rooms"]
        start_date = self.extract_cfg["start_date"]
        end_date = self.extract_cfg["end_date"]

        try:
            from functools import reduce

            from pyspark.sql.functions import col, lit

            sensors_df = spark_session.read.format("delta").load(f"{delta_base}silver/sensors_enriched/")
            sensors_df = (
                sensors_df
                .filter(col("event_ts") >= lit(start_date))
                .filter(col("event_ts") <= lit(end_date))
            )

            room_filters = [col("room_id") == r.split("/")[1] for r in target_rooms]
            sensors_df = sensors_df.filter(reduce(lambda a, b: a | b, room_filters))

            sensors_df.write.mode("overwrite").parquet("data/processed/training_dataset.parquet")
            logger.info("training_data_extracted", path="data/processed/training_dataset.parquet")

        except Exception as e:
            logger.warning("delta_extraction_failed_falling_back_to_ashrae", error=str(e))
            self.build_from_ashrae()

        return self

    # ------------------------------------------------------------------ #
    # ASHRAE-backed dataset
    # ------------------------------------------------------------------ #
    def _resolve_leak_path(self) -> Path | None:
        for cand in leak_feather_candidates():
            if not cand:
                continue
            p = Path(cand)
            if p.exists():
                return p
        return None

    def build_from_ashrae(self) -> "DatasetBuilder":
        """Build a campus-shaped training dataset from real ASHRAE meter readings.

        Each target room is mapped to a distinct ASHRAE building. The building's
        hourly electricity series is kept in temporal order (required by the
        sequence models), scaled to a plausible room-level kW range, and enriched
        with correlated occupancy / CO2 / temperature and calendar features.
        """
        import pandas as pd

        leak_path = self._resolve_leak_path()
        output_dir = Path("data/processed")
        output_dir.mkdir(parents=True, exist_ok=True)

        if leak_path is None:
            logger.warning("ashrae_leak_not_found_generating_synthetic_fallback")
            return self._generate_synthetic_fallback()

        logger.info("loading_ashrae_leak", path=str(leak_path))
        leak_df = pd.read_feather(str(leak_path))

        # Electricity meter only (meter == 0). Fall back to all meters if empty.
        elec = leak_df[leak_df["meter"] == 0.0]
        if len(elec) == 0:
            elec = leak_df
        elec = elec.dropna(subset=["meter_reading", "timestamp"])
        elec = elec[elec["meter_reading"] >= 0.0]

        target_rooms = self.extract_cfg["target_rooms"]
        max_rows_per_room = int(self.extract_cfg.get("max_rows_per_room", 20000))

        # Pick the buildings with the richest continuous electricity history,
        # one per target room, preferring those that actually vary over time.
        stats = (
            elec.groupby("building_id")["meter_reading"]
            .agg(["count", "std", "mean"])
            .query("count > 1000 and std > 0")
            .sort_values("count", ascending=False)
        )
        if len(stats) < len(target_rooms):
            stats = (
                elec.groupby("building_id")["meter_reading"]
                .agg(["count", "std", "mean"])
                .sort_values("count", ascending=False)
            )
        chosen_buildings = list(stats.index[: len(target_rooms)])
        logger.info("ashrae_buildings_selected", buildings=[int(b) for b in chosen_buildings])

        frames = []
        for room, bld in zip(target_rooms, chosen_buildings):
            building, room_id = room.split("/")
            b = (
                elec[elec["building_id"] == bld]
                .sort_values("timestamp")
                .drop_duplicates(subset="timestamp")
            )
            if max_rows_per_room and len(b) > max_rows_per_room:
                b = b.iloc[:max_rows_per_room]

            frames.append(self._room_frame(building, room_id, b, pd))

        df = pd.concat(frames, ignore_index=True)
        out_path = output_dir / "training_dataset.parquet"
        df.to_parquet(str(out_path), index=False)
        logger.info(
            "ashrae_dataset_written",
            path=str(out_path),
            rows=len(df),
            rooms=len(target_rooms),
            anomalies=int(df["is_anomaly"].sum()),
        )
        return self

    def _room_frame(self, building: str, room_id: str, b: Any, pd: Any) -> Any:
        ts = pd.to_datetime(b["timestamp"]).reset_index(drop=True)
        reading = b["meter_reading"].astype(float).to_numpy()

        # Scale building-level kWh to a plausible room-level range using the
        # building's own typical (median) load so every room is comparable.
        positive = reading[reading > 0]
        median = float(np.median(positive)) if positive.size else 1.0
        scale = (10.0 / median) if median > 0 else 1.0
        power = np.clip(reading * scale, 0.0, None).astype(np.float32)

        hour = ts.dt.hour.to_numpy()
        dow = ts.dt.dayofweek.to_numpy()
        is_weekend = (dow >= 5).astype(np.float32)

        rng = np.random.default_rng(abs(hash((building, room_id))) % (2**32))

        # Occupancy correlates with power; CO2 with occupancy; temp with hour.
        occupancy = np.clip(
            (power * 2.0 + rng.normal(0, 2, size=power.shape)).round(), 0, 60
        ).astype(np.float32)
        co2 = np.clip(
            400.0 + occupancy * 15.0 + rng.normal(0, 30, size=power.shape), 400.0, 2500.0
        ).astype(np.float32)
        temperature = (
            20.0 + 4.0 * np.sin(np.pi * hour / 12.0) + rng.normal(0, 0.5, size=power.shape)
        ).astype(np.float32)

        # Realistic anomaly labels: robust (median/MAD) outliers on the real
        # power series, so the IsolationForest evaluation is meaningful.
        is_anomaly = self._robust_outlier_flags(power)

        return pd.DataFrame({
            "building_id": building,
            "room_id": room_id,
            "event_ts": ts.dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sensor_type": "power_kwh",
            "value": power,
            "power_kw": power,
            "temperature_c": temperature,
            "occupancy_count": occupancy,
            "co2_ppm": co2,
            "hour_sin": np.sin(2 * np.pi * hour / 24.0).astype(np.float32),
            "hour_cos": np.cos(2 * np.pi * hour / 24.0).astype(np.float32),
            "day_of_week": dow.astype(np.float32),
            "is_weekend": is_weekend,
            "is_anomaly": is_anomaly,
        })

    @staticmethod
    def _robust_outlier_flags(values: np.ndarray, window: int = 168, k: float = 4.0) -> np.ndarray:
        import pandas as pd

        s = pd.Series(values)
        # Causal window only (no center=True) to avoid future leakage in labels.
        med = s.rolling(window, min_periods=24).median()
        med = med.ffill().fillna(s.median())
        abs_dev = (s - med).abs()
        mad = abs_dev.rolling(window, min_periods=24).median()
        mad = mad.ffill().replace(0, np.nan)
        global_mad = float(abs_dev.median()) or 1.0
        mad = mad.fillna(global_mad)
        robust_z = 0.6745 * (s - med) / mad
        return (robust_z.abs() > k).astype(int).to_numpy()

    def _generate_synthetic_fallback(self) -> "DatasetBuilder":
        np.random.seed(42)
        import pandas as pd

        target_rooms = self.extract_cfg["target_rooms"]
        output_dir = Path("data/processed")
        output_dir.mkdir(parents=True, exist_ok=True)

        n_samples = 10000
        records = []
        for i in range(n_samples):
            room = target_rooms[i % len(target_rooms)]
            building, room_id = room.split("/")
            hour = i % 24
            base_power = 5.0 + 10.0 * np.sin(np.pi * hour / 12.0) + np.random.normal(0, 1)
            records.append({
                "building_id": building,
                "room_id": room_id,
                "event_ts": f"2025-01-01T{hour:02d}:00:00Z",
                "sensor_type": "power_kwh",
                "value": max(0.0, base_power),
                "power_kw": max(0.0, base_power),
                "temperature_c": 20.0 + 5.0 * np.sin(np.pi * hour / 12.0) + np.random.normal(0, 0.5),
                "occupancy_count": max(0, int(20 * np.sin(np.pi * hour / 12.0) + np.random.normal(0, 3))),
                "co2_ppm": 400.0 + 200.0 * np.sin(np.pi * hour / 12.0) + np.random.normal(0, 20),
                "hour_sin": np.sin(2 * np.pi * hour / 24.0),
                "hour_cos": np.cos(2 * np.pi * hour / 24.0),
                "day_of_week": float((i // 24) % 7),
                "is_weekend": 1.0 if ((i // 24) % 7) >= 5 else 0.0,
                "is_anomaly": 1 if np.random.random() < 0.02 else 0,
            })

        df = pd.DataFrame(records)
        df.to_parquet(str(output_dir / "training_dataset.parquet"), index=False)
        logger.info("synthetic_fallback_written", rows=len(records))
        return self

    # Backwards-compatible alias for older callers/tests.
    def _generate_synthetic_data(self) -> None:
        self.build_from_ashrae()

    def temporal_split(self, df: Any, train_ratio: float = 0.7, val_ratio: float = 0.15, gap_hours: int = 24) -> tuple[Any, Any, Any]:
        if hasattr(df, "sort_values"):
            df = df.sort_values("event_ts").reset_index(drop=True)
        n = len(df)
        train_end = int(n * train_ratio)
        val_end = int(n * (train_ratio + val_ratio))
        gap = int(gap_hours * 4)
        train = df.iloc[:train_end]
        val = df.iloc[train_end + gap:val_end + gap]
        test = df.iloc[val_end + 2 * gap:]
        logger.info("temporal_split_done", train=len(train), val=len(val), test=len(test))
        return train, val, test


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Training Dataset")
    parser.add_argument("--config", default="config/ml/training_config.yaml")
    parser.add_argument(
        "--source",
        choices=["ashrae", "delta"],
        default=os.getenv("DATASET_SOURCE", "ashrae"),
        help="Data source: 'ashrae' (leak.feather, default) or 'delta' (live Spark/Delta lake).",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    builder = DatasetBuilder(config_path=args.config)
    builder.build(source=args.source)


if __name__ == "__main__":
    main()
