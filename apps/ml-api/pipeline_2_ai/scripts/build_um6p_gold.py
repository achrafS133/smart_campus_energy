"""
Build a local Gold feature parquet for UM6P (Pipeline V2).

Reads the campus timeline CSV (+ Benguerir weather), applies the same
outage filters as training (operational_start=2024-05-15, min_load_kw=1.0),
engineers forecast features, validates against the feature contract, and
writes:

  pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet
  pipeline_2_ai/artifacts/um6p/gold/um6p_gold_manifest.json

Run (from apps/ml-api):
  python pipeline_2_ai/scripts/build_um6p_gold.py
  python pipeline_2_ai/scripts/build_um6p_gold.py --input data/um6p_hourly_timeline.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from loguru import logger

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.feature_contract import (  # noqa: E402
    CONTRACT_VERSION,
    GOLD_KEEP_COLUMNS,
    OPERATIONAL_START,
    TARGET,
    contract_manifest,
    validate_feature_frame,
)
from features.um6p_preprocessing import (  # noqa: E402
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    merge_benguerir_weather,
)

DEFAULT_DATA = PROJECT / "data" / "um6p_hourly_timeline.csv"
DEFAULT_WEATHER = PROJECT / "data" / "weather_benguerir.csv"
DEFAULT_OUT_DIR = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p" / "gold"
GOLD_PARQUET_NAME = "um6p_gold_features.parquet"
GOLD_MANIFEST_NAME = "um6p_gold_manifest.json"


def default_cfg() -> Um6pFeatureConfig:
    return Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start=OPERATIONAL_START,
        drop_below_min_load=True,
        min_load_kw=1.0,
        drop_outage_rows=True,
        drop_all_zero_rows=True,
        use_pole_shares=False,
        keep_zero_indicator=False,
    )


def build_um6p_gold(
    *,
    input_csv: Path = DEFAULT_DATA,
    weather_csv: Path | None = DEFAULT_WEATHER,
    out_dir: Path = DEFAULT_OUT_DIR,
    cfg: Um6pFeatureConfig | None = None,
) -> dict[str, Any]:
    """Materialize the local Gold layer and return the manifest dict."""
    if not input_csv.exists():
        raise FileNotFoundError(f"Missing timeline CSV: {input_csv}")

    cfg = cfg or default_cfg()
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Loading timeline {}", input_csv)
    df = pd.read_csv(input_csv)
    wx = weather_csv if weather_csv and weather_csv.exists() else None
    if wx:
        logger.info("Merging weather {}", wx)
        df = merge_benguerir_weather(df, str(wx))
    else:
        logger.warning("Weather file missing — Gold may lack wind_speed")

    feat_df, features, report = build_um6p_feature_matrix(df, cfg, for_anomaly=False)

    # Ensure contracted forecast columns (incl. wind_speed) are present.
    keep = [c for c in GOLD_KEEP_COLUMNS if c in feat_df.columns]
    gold = feat_df[keep].copy()
    # If wind_speed was engineered but not in GOLD_KEEP due to missing weather,
    # validation will catch it; fill only when column exists partially.
    if "wind_speed" not in gold.columns and "wind_speed" in feat_df.columns:
        gold["wind_speed"] = feat_df["wind_speed"]

    validation = validate_feature_frame(gold.columns, kind="forecast", require_target=True)
    if not validation.ok:
        raise ValueError(f"Gold contract validation failed: {validation.errors}")

    parquet_path = out_dir / GOLD_PARQUET_NAME
    manifest_path = out_dir / GOLD_MANIFEST_NAME
    gold.to_parquet(parquet_path, index=False)

    manifest = contract_manifest(
        built_at=datetime.now(UTC).isoformat(),
        source_csv=str(input_csv.resolve()),
        weather_csv=str(wx.resolve()) if wx else None,
        parquet=str(parquet_path.resolve()),
        n_rows=int(len(gold)),
        n_features=len(features),
        features=list(features),
        event_ts_min=str(gold["event_ts"].min()),
        event_ts_max=str(gold["event_ts"].max()),
        preprocess_report={
            k: report[k]
            for k in (
                "n_input_rows",
                "dropped_outage_rows",
                "n_rows_after_filter",
                "n_dropped_lag_warmup",
                "operational_start",
                "min_load_kw",
                "pct_dropped",
            )
            if k in report
        },
        layer="gold",
        format="parquet",
    )
    manifest_path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")

    logger.success(
        "Gold written: {} rows | contract={} | {}",
        len(gold),
        CONTRACT_VERSION,
        parquet_path,
    )
    return manifest


def load_gold_frame(gold_dir: Path = DEFAULT_OUT_DIR) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load Gold parquet + manifest; validate contract version."""
    parquet_path = gold_dir / GOLD_PARQUET_NAME
    manifest_path = gold_dir / GOLD_MANIFEST_NAME
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Gold parquet missing: {parquet_path}. Run: python pipeline_2_ai/scripts/build_um6p_gold.py"
        )
    df = pd.read_parquet(parquet_path)
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("version") != CONTRACT_VERSION:
            logger.warning(
                "Gold contract version mismatch: gold={} current={}",
                manifest.get("version"),
                CONTRACT_VERSION,
            )
    validation = validate_feature_frame(df.columns, kind="forecast", require_target=True)
    validation.raise_if_invalid()
    if TARGET not in df.columns:
        raise ValueError(f"Gold missing target {TARGET}")
    return df, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build UM6P local Gold feature parquet")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA, help="Timeline CSV")
    parser.add_argument("--weather", type=Path, default=DEFAULT_WEATHER, help="Weather CSV")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Gold output dir")
    args = parser.parse_args()

    Path(PROJECT / "logs").mkdir(exist_ok=True)
    logger.remove()
    logger.add(
        sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )

    manifest = build_um6p_gold(
        input_csv=args.input,
        weather_csv=args.weather,
        out_dir=args.out_dir,
    )
    print(json.dumps(manifest, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
