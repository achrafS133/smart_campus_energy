"""Build data/gold_export.parquet from ASHRAE CSVs for ML feature engineering."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from loguru import logger

PROJECT = Path(__file__).resolve().parents[2] / "project"
DATA = PROJECT / "data"
OUT = DATA / "gold_export.parquet"
T_REF = 18.3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-buildings", type=int, default=0, help="Limit buildings (0 = all)")
    args = parser.parse_args()

    buildings = pd.read_csv(DATA / "building_metadata.csv")
    if args.max_buildings > 0:
        keep = buildings["building_id"].head(args.max_buildings).tolist()
        buildings = buildings[buildings["building_id"].isin(keep)]
        logger.info("Sampling {} buildings", len(buildings))

    weather = pd.read_csv(DATA / "weather_train.csv", parse_dates=["timestamp"])
    weather["hour_ts"] = weather["timestamp"].dt.floor("h")

    logger.info("Reading train.csv (electricity meter=0)...")
    parts: list[pd.DataFrame] = []
    for chunk in pd.read_csv(
        DATA / "train.csv",
        chunksize=500_000,
        usecols=["building_id", "meter", "timestamp", "meter_reading"],
    ):
        elec = chunk[chunk["meter"] == 0].copy()
        if args.max_buildings > 0:
            elec = elec[elec["building_id"].isin(buildings["building_id"])]
        if len(elec):
            parts.append(elec)
    if not parts:
        logger.error("No electricity rows found in train.csv")
        sys.exit(1)

    df = pd.concat(parts, ignore_index=True)
    df["hour_ts"] = pd.to_datetime(df["timestamp"]).dt.floor("h")
    df = df.merge(buildings[["building_id", "site_id", "primary_use", "square_feet"]], on="building_id", how="left")

    logger.info("Aggregating hourly ({:,} raw rows)...", len(df))
    gold = (
        df.groupby(["building_id", "site_id", "hour_ts", "primary_use", "square_feet"], as_index=False)
        .agg(avg_kwh=("meter_reading", "sum"))
    )
    gold["hour_of_day"] = gold["hour_ts"].dt.hour
    gold["day_of_week"] = gold["hour_ts"].dt.dayofweek + 1
    gold["month_of_year"] = gold["hour_ts"].dt.month

    logger.info("Joining weather...")
    wcols = [
        "site_id", "hour_ts", "air_temperature", "cloud_coverage",
        "dew_temperature", "sea_level_pressure", "wind_speed",
    ]
    gold = gold.merge(weather[wcols], on=["site_id", "hour_ts"], how="left")
    gold["HDD"] = (T_REF - gold["air_temperature"]).clip(lower=0)
    gold["CDD"] = (gold["air_temperature"] - T_REF).clip(lower=0)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    gold.to_parquet(OUT, index=False)
    logger.success("Saved {} ({:,} rows)", OUT, len(gold))


if __name__ == "__main__":
    main()
