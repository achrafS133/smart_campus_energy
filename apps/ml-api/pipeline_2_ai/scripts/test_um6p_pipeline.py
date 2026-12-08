"""
pipeline_2_ai/scripts/test_um6p_pipeline.py

End-to-end smoke test for the UM6P campus pipeline:
  1) load timeline + weather (same dates as notebook)
  2) train forecast models
  3) train Isolation Forest
  4) load artefacts and run a sample predict
  5) assert quality gates (outage filter + WAPE)

Run (from apps/ml-api):
  python pipeline_2_ai/scripts/test_um6p_pipeline.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from loguru import logger

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.um6p_preprocessing import (  # noqa: E402
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    merge_benguerir_weather,
)
from training.train_um6p_anomaly import train_um6p_anomaly  # noqa: E402
from training.train_um6p_forecast import train_um6p_forecast  # noqa: E402

DATA = PROJECT / "data" / "um6p_hourly_timeline.csv"
WEATHER = PROJECT / "data" / "weather_benguerir.csv"
ART = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"


def main() -> int:
    logger.remove()
    logger.add(
        sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )
    assert DATA.exists(), f"Missing {DATA}"
    assert WEATHER.exists(), f"Missing {WEATHER}"

    raw = pd.read_csv(DATA)
    raw = merge_benguerir_weather(raw, WEATHER)
    ts = pd.to_datetime(raw["event_ts"], utc=True)
    logger.info("RAW rows={} | {} -> {}", len(raw), ts.min(), ts.max())
    assert "wind_speed" in raw.columns, "weather merge failed (wind_speed missing)"

    # 1) Forecast
    logger.info("=== Train forecast (multi-model) ===")
    fc = train_um6p_forecast(raw, train_poles=True)
    best_wape = float(fc["meta"]["best_wape"])
    dropped = int(fc["report"]["dropped_outage_rows"])
    assert dropped >= 3000, f"expected outage drop ~3383, got {dropped}"
    assert best_wape < 3.0, f"best WAPE too high: {best_wape}"
    logger.success(
        "Forecast OK — best={} WAPE={}% dropped={}", fc["meta"]["best_model"], best_wape, dropped
    )

    # 2) Anomaly IF
    logger.info("=== Train Isolation Forest ===")
    cfg = Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        use_pole_shares=True,
    )
    pipe, meta = train_um6p_anomaly(raw, cfg=cfg)
    assert (ART / "um6p_if_campus.pkl").exists() or pipe is not None
    logger.success("IF trained | anomalies={}", meta.get("n_anomalies"))

    # 3) Artefact predict smoke
    bundle = joblib.load(ART / "um6p_xgb_campus.pkl")
    model = bundle["model"]
    features = bundle["features"]
    feat_df, cols, _ = build_um6p_feature_matrix(
        raw,
        Um6pFeatureConfig(operational_start="2024-05-15", min_load_kw=1.0, use_pole_shares=False),
        for_anomaly=False,
    )
    assert cols == features or set(features).issubset(set(cols))
    sample = feat_df[features].iloc[[-1]]
    pred = float(np.asarray(model.predict(sample)).ravel()[0])
    assert pred > 0, f"unexpected prediction {pred}"
    logger.success("Sample predict OK — {} kW (last hour features)", round(pred, 2))

    # 4) Write test report
    report = {
        "status": "PASS",
        "raw_rows": int(len(raw)),
        "ts_min": str(ts.min()),
        "ts_max": str(ts.max()),
        "dropped_outage_rows": dropped,
        "best_model": fc["meta"]["best_model"],
        "best_wape": best_wape,
        "sample_predict_kw": round(pred, 3),
        "artifacts": sorted(p.name for p in ART.glob("um6p_*")),
    }
    out = ART / "um6p_pipeline_test_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.success("ALL PASS — report {}", out)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
