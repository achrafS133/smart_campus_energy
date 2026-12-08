"""
pipeline_2_ai/scripts/build_drift_baseline.py

Build a data-drift baseline for the UM6P forecast service.

For a small set of monitored features (weather + load regime) we compute decile
bin edges and the expected proportion per bin from the *training* window. At
serving time the API compares the distribution of recent live inputs against
this baseline using the Population Stability Index (PSI):

    PSI < 0.10  -> no significant drift
    0.10-0.25   -> moderate drift (watch)
    PSI > 0.25  -> significant drift (retrain candidate)

Output: pipeline_2_ai/artifacts/um6p/um6p_drift_baseline.json

Run (from apps/ml-api):
  python pipeline_2_ai/scripts/build_drift_baseline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from loguru import logger

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.um6p_preprocessing import (  # noqa: E402
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
)

DATA_FILE = PROJECT / "data" / "um6p_hourly_timeline.csv"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"
OUT_FILE = ARTIFACTS / "um6p_drift_baseline.json"

# Features worth watching for drift (weather + load regime + target proxy).
MONITORED = [
    "temperature_c",
    "relative_humidity_pct",
    "load_lag_1h",
    "rolling_mean_24h",
]
N_BINS = 10


def _bin_baseline(series: pd.Series, n_bins: int = N_BINS) -> dict:
    """Decile edges + expected proportion per bin (drops constant/degenerate)."""
    values = series.dropna().to_numpy(dtype=float)
    quantiles = np.linspace(0, 1, n_bins + 1)
    edges = np.unique(np.quantile(values, quantiles))
    if edges.size < 3:  # not enough spread to bin meaningfully
        return {}
    # Open the outer edges so live values beyond training range still bucket.
    edges[0], edges[-1] = -np.inf, np.inf
    counts, _ = np.histogram(values, bins=edges)
    proportions = counts / max(counts.sum(), 1)
    return {
        "edges": [float(e) for e in edges],
        "expected": [float(p) for p in proportions],
        "mean": float(np.mean(values)),
        "std": float(np.std(values)),
    }


def main() -> int:
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    cfg = Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        drop_outage_rows=True,
        drop_all_zero_rows=True,
        use_pole_shares=True,
        keep_zero_indicator=False,
    )
    df = pd.read_csv(DATA_FILE)
    matrix, feature_cols, report = build_um6p_feature_matrix(df, cfg, for_anomaly=False)

    baseline: dict[str, dict] = {}
    for feat in MONITORED:
        if feat in matrix.columns:
            b = _bin_baseline(matrix[feat])
            if b:
                baseline[feat] = b
                logger.info("baseline[{}] mean={:.3f} std={:.3f}", feat, b["mean"], b["std"])
        else:
            logger.warning("monitored feature '{}' absent from matrix", feat)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    payload = {
        "n_bins": N_BINS,
        "n_rows_baseline": int(report.get("n_rows_after_filter", len(matrix))),
        "operational_start": cfg.operational_start,
        "monitored_features": list(baseline.keys()),
        "psi_thresholds": {"moderate": 0.10, "significant": 0.25},
        "features": baseline,
    }
    OUT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    logger.success("Saved {} ({} features)", OUT_FILE, len(baseline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
