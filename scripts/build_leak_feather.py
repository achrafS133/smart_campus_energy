#!/usr/bin/env python3
"""Build unified leak.feather from available ASHRAE leak sources (TODO step 2)."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "leak.feather"

SCHEMA = ["building_id", "meter", "timestamp", "meter_reading"]


def load_site0_pkl(path: Path) -> pd.DataFrame:
    df = pd.read_pickle(path)
    df = df.rename(columns={"building_id": "building_id", "meter": "meter",
                            "timestamp": "timestamp", "meter_reading": "meter_reading"})
    return df[SCHEMA]


def load_csv(path: Path, building_col: str = "building_id") -> pd.DataFrame:
    df = pd.read_csv(path)
    if "meter_reading" not in df.columns and "reading" in df.columns:
        df = df.rename(columns={"reading": "meter_reading"})
    if building_col != "building_id" and building_col in df.columns:
        df = df.rename(columns={building_col: "building_id"})
    ts_col = "timestamp" if "timestamp" in df.columns else "timestamp_dt"
    if ts_col not in df.columns and "timestamp_dt" in df.columns:
        ts_col = "timestamp_dt"
    df = df.rename(columns={ts_col: "timestamp"})
    return df[SCHEMA]


def discover_sources() -> list[tuple[str, Path]]:
    candidates = [
        ("site0.pkl", DATA / "site0.pkl"),
        ("site1.pkl", DATA / "site1.pkl"),
        ("asu_2016-2018.csv", DATA / "asu-buildings-energy-consumption" / "asu_2016-2018.csv"),
        ("site4.csv", DATA / "ucb-data-leakage-site-4" / "site4.csv"),
        ("site15_leakage.csv", DATA / "ashrae-site15-cornell" / "site15_leakage.csv"),
        ("kaggle_merged", DATA / "kaggle_kernel_output" / "leak.feather"),
        ("existing", OUT),
    ]
    return [(name, p) for name, p in candidates if p.exists()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build data/leak.feather from leak sources")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    sources = discover_sources()
    if not sources:
        raise SystemExit("No leak sources found under data/")

    frames: list[pd.DataFrame] = []
    for name, path in sources:
        if path.suffix == ".feather":
            df = pd.read_feather(path)
        elif path.suffix == ".pkl":
            df = load_site0_pkl(path)
        else:
            df = load_csv(path)
        df = df[SCHEMA].copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        frames.append(df)
        print(f"[load] {name}: {len(df):,} rows")

    merged = pd.concat(frames, ignore_index=True)
    merged = merged[(merged["timestamp"] >= "2016-01-01") & (merged["timestamp"] < "2019-01-01")]
    merged = merged.drop_duplicates(subset=["building_id", "meter", "timestamp"])
    merged = merged.sort_values(["building_id", "timestamp"]).reset_index(drop=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    merged.to_feather(args.out)
    print(f"[done] {args.out} — {len(merged):,} rows, {merged['building_id'].nunique()} buildings")
    print(f"  date range: {merged['timestamp'].min()} → {merged['timestamp'].max()}")


if __name__ == "__main__":
    main()
