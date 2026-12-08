"""Unit tests — Pipeline V2 quality gates."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.feature_contract import CONTRACT_VERSION, UM6P_FORECAST_FEATURES  # noqa: E402

from pipeline_v2.gates import (  # noqa: E402
    gate_gold_contract,
    gate_psi_baseline,
    gate_wape,
)


def test_gate_gold_contract_ok(tmp_path: Path):
    cols = ["event_ts", "campus_load_kw", *UM6P_FORECAST_FEATURES]
    df = pd.DataFrame({c: [1.0] for c in cols})
    df["event_ts"] = pd.Timestamp("2024-06-01", tz="UTC")
    gold_dir = tmp_path / "gold"
    gold_dir.mkdir()
    df.to_parquet(gold_dir / "um6p_gold_features.parquet", index=False)
    (gold_dir / "um6p_gold_manifest.json").write_text(
        json.dumps({"version": CONTRACT_VERSION, "n_rows": 1}),
        encoding="utf-8",
    )
    result = gate_gold_contract(gold_dir)
    assert result.passed, result.detail


def test_gate_gold_contract_missing(tmp_path: Path):
    result = gate_gold_contract(tmp_path / "missing")
    assert not result.passed


def test_gate_wape(tmp_path: Path):
    meta = tmp_path / "meta.json"
    meta.write_text(
        json.dumps({"best_wape": 2.1, "best_model": "LightGBM"}),
        encoding="utf-8",
    )
    assert gate_wape(meta, max_wape=3.0).passed
    assert not gate_wape(meta, max_wape=2.0).passed


def test_gate_psi_baseline_presence(tmp_path: Path):
    baseline = tmp_path / "baseline.json"
    baseline.write_text(
        json.dumps({"features": {"temperature_c": {"edges": [0, 1], "expected": [0.5, 0.5]}}}),
        encoding="utf-8",
    )
    assert gate_psi_baseline(baseline).passed
    assert not gate_psi_baseline(tmp_path / "nope.json", require_file=True).passed
