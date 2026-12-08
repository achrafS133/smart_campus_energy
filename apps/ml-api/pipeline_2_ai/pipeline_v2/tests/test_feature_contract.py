"""Unit tests — Pipeline V2 feature contract + Gold builder (synthetic)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.feature_contract import (  # noqa: E402
    CONTRACT_VERSION,
    UM6P_FORECAST_FEATURES,
    validate_feature_dict,
    validate_feature_frame,
)
from features.um6p_preprocessing import (  # noqa: E402
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
)

from scripts.build_um6p_gold import build_um6p_gold  # noqa: E402


def _synthetic_timeline(n: int = 400) -> pd.DataFrame:
    """Minimal campus timeline past operational_start with weather columns."""
    rng = np.random.default_rng(42)
    start = pd.Timestamp("2024-06-01", tz="UTC")
    ts = pd.date_range(start, periods=n, freq="h")
    load = 200 + 20 * np.sin(np.arange(n) / 12) + rng.normal(0, 3, n)
    return pd.DataFrame(
        {
            "event_ts": ts,
            "campus_load_kw": np.maximum(load, 50.0),
            "gu_load_kw": np.maximum(load * 0.4, 10.0),
            "science_load_kw": np.maximum(load * 0.35, 10.0),
            "engineering_load_kw": np.maximum(load * 0.25, 10.0),
            "temperature_c": 22 + 5 * np.sin(np.arange(n) / 24),
            "relative_humidity_pct": np.clip(40 + rng.normal(0, 5, n), 10, 90),
            "wind_speed": np.clip(3 + rng.normal(0, 0.5, n), 0, 15),
            "is_weekend": (ts.dayofweek >= 5).astype(int),
            "academic_term": "term",
            "hour": ts.hour,
            "month": ts.month,
        }
    )


def test_contract_version_stable():
    assert CONTRACT_VERSION.startswith("um6p-features-")
    assert len(UM6P_FORECAST_FEATURES) == 23


def test_validate_feature_dict_ok():
    feats = {c: 1.0 for c in UM6P_FORECAST_FEATURES}
    res = validate_feature_dict(feats, kind="forecast")
    assert res.ok
    assert not res.errors


def test_validate_feature_dict_missing():
    feats = {c: 1.0 for c in UM6P_FORECAST_FEATURES[:5]}
    res = validate_feature_dict(feats, kind="forecast")
    assert not res.ok
    assert any("missing" in e for e in res.errors)


def test_validate_feature_frame():
    cols = ["event_ts", "campus_load_kw", *UM6P_FORECAST_FEATURES]
    assert validate_feature_frame(cols).ok
    assert not validate_feature_frame(["event_ts"]).ok


def test_build_gold_from_synthetic(tmp_path: Path):
    csv_path = tmp_path / "timeline.csv"
    _synthetic_timeline(500).to_csv(csv_path, index=False)
    out_dir = tmp_path / "gold"
    # Inject wind via timeline itself — no separate weather file.
    manifest = build_um6p_gold(
        input_csv=csv_path,
        weather_csv=None,
        out_dir=out_dir,
        cfg=Um6pFeatureConfig(
            apply_operational_start_cut=True,
            operational_start="2024-05-15",
            drop_below_min_load=True,
            min_load_kw=1.0,
        ),
    )
    assert manifest["version"] == CONTRACT_VERSION
    assert manifest["n_rows"] > 100
    parquet = out_dir / "um6p_gold_features.parquet"
    assert parquet.exists()
    df = pd.read_parquet(parquet)
    assert validate_feature_frame(df.columns).ok
    assert "campus_load_kw" in df.columns
    for col in UM6P_FORECAST_FEATURES:
        assert col in df.columns, col


def test_feature_matrix_respects_operational_start():
    df = _synthetic_timeline(300)
    # Prepend outage-era zeros that must be dropped.
    bad = df.iloc[:24].copy()
    bad["event_ts"] = pd.date_range("2024-01-01", periods=24, freq="h", tz="UTC")
    bad["campus_load_kw"] = 0.0
    mixed = pd.concat([bad, df], ignore_index=True)
    feat_df, features, report = build_um6p_feature_matrix(
        mixed,
        Um6pFeatureConfig(operational_start="2024-05-15", min_load_kw=1.0),
        for_anomaly=False,
    )
    assert report["dropped_outage_rows"] >= 24
    assert feat_df["event_ts"].min() >= pd.Timestamp("2024-05-15", tz="UTC")
    assert len(features) >= 20


@pytest.mark.skipif(
    not (PROJECT / "data" / "um6p_hourly_timeline.csv").exists(),
    reason="UM6P timeline CSV not present",
)
def test_build_gold_real_data(tmp_path: Path):
    from scripts.build_um6p_gold import DEFAULT_DATA, DEFAULT_WEATHER

    out_dir = tmp_path / "gold"
    manifest = build_um6p_gold(
        input_csv=DEFAULT_DATA,
        weather_csv=DEFAULT_WEATHER if DEFAULT_WEATHER.exists() else None,
        out_dir=out_dir,
    )
    assert manifest["n_rows"] > 1000
    meta = json.loads((out_dir / "um6p_gold_manifest.json").read_text(encoding="utf-8"))
    assert meta["version"] == CONTRACT_VERSION
