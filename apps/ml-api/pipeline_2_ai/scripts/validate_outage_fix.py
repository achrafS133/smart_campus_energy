"""Quick before/after check that the Jan-May outage filter fixed IsolationForest."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.um6p_preprocessing import (  # noqa: E402
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    summarize_zero_load_by_month,
)


def fit_if(df: pd.DataFrame, cfg: Um6pFeatureConfig, label: str) -> None:
    matrix, cols, rep = build_um6p_feature_matrix(df, cfg, for_anomaly=True)
    pipe = Pipeline(
        [
            ("scaler", RobustScaler()),
            (
                "iforest",
                IsolationForest(
                    n_estimators=200,
                    contamination=0.01,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    labels = pipe.fit_predict(matrix[cols].to_numpy(dtype=float))
    anom = matrix.loc[labels == -1, "campus_load_kw"]
    normal = matrix.loc[labels == 1, "campus_load_kw"]
    n_low = int((anom <= 1.0).sum())
    print(f"\n=== {label} ===")
    print(
        f"rows={len(matrix):,} | dropped_outage_rows={rep.get('dropped_outage_rows', 'n/a')} "
        f"| ts_min={matrix['event_ts'].min()}"
    )
    print(
        f"anomalies={(labels == -1).sum()} | mean_normal={normal.mean():.1f} kW "
        f"| mean_anom={anom.mean():.1f} kW"
    )
    print(
        f"anomalies with load<=1 kW: {n_low} "
        f"({100 * n_low / max(len(anom), 1):.1f}%)  <-- must be ~0 after fix"
    )
    print(
        f"anom load p10/p50/p90: "
        f"{anom.quantile(0.1):.1f} / {anom.median():.1f} / {anom.quantile(0.9):.1f} kW"
    )


def main() -> None:
    df = pd.read_csv(PROJECT / "data" / "um6p_hourly_timeline.csv")
    print("=== 1) RAW QC (why we filtered) ===")
    print(summarize_zero_load_by_month(df).head(6).to_string(index=False))
    n_zero = int((df["campus_load_kw"].fillna(0) <= 0).sum())
    print(f"Total zeros: {n_zero:,} / {len(df):,}")

    cfg_bad = Um6pFeatureConfig(
        apply_operational_start_cut=False,
        drop_below_min_load=False,
        drop_outage_rows=False,
        drop_all_zero_rows=False,
        keep_zero_indicator=True,
        use_pole_shares=True,
    )
    fit_if(df, cfg_bad, "BEFORE (broken: zeros kept)")

    cfg_ok = Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        use_pole_shares=True,
        keep_zero_indicator=False,
    )
    fit_if(df, cfg_ok, "AFTER (fixed: early outage filter)")

    print("\nPASS criteria:")
    print("  1. AFTER ts_min >= 2024-05-15")
    print("  2. AFTER anomalies with load<=1 kW ~= 0")
    print("  3. AFTER mean_anom is in operational range (~100-400 kW), not ~0-3 kW")


if __name__ == "__main__":
    main()
