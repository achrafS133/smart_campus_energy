"""
pipeline_2_ai/features/um6p_preprocessing.py

Preprocessing & feature engineering for the UM6P campus digital-twin timeline.

Root-cause fix (Jan–May 2024 sensor outage):
  Filter corrupted / inactive-meter hours *before* any lag, rolling, or scaling
  so IsolationForest never treats flat 0 kW as the operational baseline.

Also addresses:
  - Multicollinearity among campus + pole load columns (use shares)
  - Non-linear temporal structure via cyclic, lag, and rolling features

Typical input: data/um6p_hourly_timeline.csv
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

TARGET = "campus_load_kw"
POLE_COLS = ("gu_load_kw", "science_load_kw", "engineering_load_kw")

# Jan–May 2024 flatline ends ~mid-May; keep only operational window afterwards
DEFAULT_OPERATIONAL_START = "2024-05-15"
# Minimal campus load (kW) treated as valid metering (drops residual zeros / noise)
DEFAULT_MIN_LOAD_KW = 1.0
# Minimum consecutive zero hours to flag as outage (QC / reporting only)
DEFAULT_OUTAGE_MIN_HOURS = 6


@dataclass(frozen=True)
class Um6pFeatureConfig:
    """Tunable preprocessing options — filtering runs first in the pipeline."""

    # Hard calendar cut: drop all rows before this UTC timestamp (sensor outage era)
    operational_start: str = DEFAULT_OPERATIONAL_START
    apply_operational_start_cut: bool = True

    # Drop inactive / near-zero meter readings before feature engineering
    min_load_kw: float = DEFAULT_MIN_LOAD_KW
    drop_below_min_load: bool = True

    # Legacy QC flags (computed after early filter for residual diagnostics)
    outage_min_hours: int = DEFAULT_OUTAGE_MIN_HOURS
    drop_outage_rows: bool = True
    drop_all_zero_rows: bool = True
    keep_zero_indicator: bool = False

    # Use pole *shares* instead of raw kW (breaks near-perfect collinearity)
    use_pole_shares: bool = True
    drop_raw_pole_kw: bool = True


def cyclic_encode(series: pd.Series, period: float) -> tuple[pd.Series, pd.Series]:
    """Map a periodic integer feature to (sin, cos) for non-linear time patterns."""
    angle = 2.0 * math.pi * series.astype(float) / period
    return np.sin(angle), np.cos(angle)


def filter_sensor_outages(
    df: pd.DataFrame,
    cfg: Um6pFeatureConfig | None = None,
    *,
    load_col: str = TARGET,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    FIRST pipeline step — remove meter-outage / inactive-sensor periods.

    Why early?
      Lags (load_lag_1h), rolling stats, RobustScaler, and IF contamination
      must be fit on operational hours only. Computing them on Jan–May 2024
      zeros pulls the "normal" cloud toward 0 kW and floods false positives.

    Rules (both optional via config, both ON by default):
      1. Calendar cut: event_ts >= operational_start (default 2024-05-15)
      2. Load floor: campus_load_kw > min_load_kw (default 1.0 kW)
    """
    cfg = cfg or Um6pFeatureConfig()
    out = df.copy()
    out["event_ts"] = pd.to_datetime(out["event_ts"], utc=True)
    out = out.sort_values("event_ts").reset_index(drop=True)
    n0 = len(out)

    n_before_start = 0
    if cfg.apply_operational_start_cut and cfg.operational_start:
        start = pd.Timestamp(cfg.operational_start, tz="UTC")
        mask_start = out["event_ts"] >= start
        n_before_start = int((~mask_start).sum())
        out = out.loc[mask_start].copy()

    n_below_min = 0
    if cfg.drop_below_min_load:
        load = out[load_col].astype(float)
        mask_load = load > float(cfg.min_load_kw)
        n_below_min = int((~mask_load).sum())
        out = out.loc[mask_load].copy()

    out = out.reset_index(drop=True)
    dropped = n_before_start + n_below_min
    report = {
        "n_input_rows": n0,
        "n_dropped_before_operational_start": n_before_start,
        "n_dropped_below_min_load": n_below_min,
        # Canonical MLflow metric name requested by MLOps contract
        "dropped_outage_rows": dropped,
        "n_rows_after_outage_filter": len(out),
        "operational_start": cfg.operational_start if cfg.apply_operational_start_cut else None,
        "min_load_kw": cfg.min_load_kw if cfg.drop_below_min_load else None,
        "pct_dropped": round(100.0 * dropped / max(n0, 1), 2),
    }
    return out, report


def flag_zero_and_outages(
    df: pd.DataFrame,
    load_col: str = TARGET,
    min_hours: int = DEFAULT_OUTAGE_MIN_HOURS,
) -> pd.DataFrame:
    """
    Residual QC flags after early filter (should be near-empty if filter worked).

    - is_zero_load: instantaneous campus_load_kw <= 0
    - is_outage_block: run of >= min_hours consecutive zeros
    """
    out = df.copy()
    zero = out[load_col].fillna(0) <= 0
    out["is_zero_load"] = zero.astype(int)

    run_id = zero.ne(zero.shift(fill_value=False)).cumsum()
    run_len = zero.groupby(run_id).transform("sum")
    out["zero_run_id"] = run_id.where(zero, -1)
    out["zero_run_len"] = np.where(zero, run_len, 0).astype(int)
    out["is_outage_block"] = ((out["zero_run_len"] >= min_hours) & zero).astype(int)
    return out


def add_pole_composition(df: pd.DataFrame, eps: float = 1e-6) -> pd.DataFrame:
    """
    Replace collinear raw pole kW with shares of campus load.

    campus ≈ gu + science + engineering in the twin → raw poles ~ duplicate
    the target. Shares capture *mix* without repeating the same amplitude.
    """
    out = df.copy()
    campus = out[TARGET].astype(float).clip(lower=0)
    denom = campus.replace(0, np.nan)
    for col in POLE_COLS:
        share = f"{col.replace('_load_kw', '')}_share"
        if col in out.columns:
            out[share] = (out[col].astype(float).clip(lower=0) / (denom + eps)).fillna(0.0)
            out[share] = out[share].clip(0.0, 1.5)
    if all(c in out.columns for c in POLE_COLS):
        out["pole_sum_kw"] = out[list(POLE_COLS)].clip(lower=0).sum(axis=1)
        out["pole_residual_kw"] = campus - out["pole_sum_kw"]
    return out


def add_temporal_load_features(df: pd.DataFrame, load_col: str = TARGET) -> pd.DataFrame:
    """
    Cyclic calendar + lag / rolling context.

    Must run *after* filter_sensor_outages so lags never peek into outage zeros.
    Lags/rolling use shift(1) (causal — no leakage of y_t into forecast features).
    """
    out = df.copy()
    out["event_ts"] = pd.to_datetime(out["event_ts"], utc=True)
    out = out.sort_values("event_ts").reset_index(drop=True)

    # Refresh calendar columns from cleaned timestamps (safe if source cols stale)
    out["hour"] = out["event_ts"].dt.hour
    out["month"] = out["event_ts"].dt.month
    if "is_weekend" not in out.columns:
        out["is_weekend"] = (out["event_ts"].dt.dayofweek >= 5).astype(int)

    out["hour_sin"], out["hour_cos"] = cyclic_encode(out["hour"], 24)
    out["dow"] = out["event_ts"].dt.dayofweek
    out["dow_sin"], out["dow_cos"] = cyclic_encode(out["dow"] + 1, 7)
    out["month_sin"], out["month_cos"] = cyclic_encode(out["month"], 12)
    if "academic_term" in out.columns:
        out["is_break"] = (out["academic_term"].astype(str) == "break").astype(int)
    else:
        out["is_break"] = 0

    g = out[load_col].astype(float)
    out["load_lag_1h"] = g.shift(1)
    out["load_lag_24h"] = g.shift(24)
    out["load_lag_168h"] = g.shift(168)
    out["rolling_mean_24h"] = g.shift(1).rolling(24, min_periods=1).mean()
    out["rolling_std_24h"] = g.shift(1).rolling(24, min_periods=1).std().fillna(0.0)
    out["rolling_mean_168h"] = g.shift(1).rolling(168, min_periods=1).mean()

    eps = 1e-6
    out["load_residual_24h"] = g - out["rolling_mean_24h"]
    out["load_zscore_24h"] = out["load_residual_24h"] / (out["rolling_std_24h"].abs() + eps)

    # Day-of-year cyclic (seasonality beyond month)
    doy = out["event_ts"].dt.dayofyear
    out["doy_sin"], out["doy_cos"] = cyclic_encode(doy, 365.25)

    if "temperature_c" in out.columns:
        temp = out["temperature_c"].astype(float)
        out["temp_x_hour"] = temp * out["hour"].astype(float)
        # Heating / cooling degree-hours (base 18 °C) — same timeline weather
        out["HDD"] = (18.0 - temp).clip(lower=0.0)
        out["CDD"] = (temp - 18.0).clip(lower=0.0)
    if "relative_humidity_pct" in out.columns and "temperature_c" in out.columns:
        out["temp_x_humidity"] = (
            out["temperature_c"].astype(float) * out["relative_humidity_pct"].astype(float) / 100.0
        )
    if "wind_speed" in out.columns:
        out["wind_speed"] = out["wind_speed"].astype(float)
    return out


def merge_benguerir_weather(
    df: pd.DataFrame,
    weather_path: str | None = None,
) -> pd.DataFrame:
    """
    Enrich timeline with Open-Meteo Benguerir weather on the same hourly timestamps.

    Adds ``wind_speed`` (and fills temp/humidity if missing) without changing the
    operational date window — join is on event_ts only.
    """
    out = df.copy()
    out["event_ts"] = pd.to_datetime(out["event_ts"], utc=True)
    if weather_path is None:
        return out
    from pathlib import Path

    wp = Path(weather_path)
    if not wp.is_file():
        return out

    w = pd.read_csv(wp)
    ts_col = (
        "timestamp"
        if "timestamp" in w.columns
        else ("event_ts" if "event_ts" in w.columns else None)
    )
    if ts_col is None:
        return out
    w["event_ts"] = pd.to_datetime(w[ts_col], utc=True)
    rename = {}
    if "air_temperature" in w.columns and "temperature_c" not in out.columns:
        rename["air_temperature"] = "temperature_c"
    if "relative_humidity" in w.columns and "relative_humidity_pct" not in out.columns:
        rename["relative_humidity"] = "relative_humidity_pct"
    keep = ["event_ts"]
    if "wind_speed" in w.columns:
        keep.append("wind_speed")
    for src, dst in rename.items():
        w[dst] = w[src]
        keep.append(dst)
    w = w[keep].drop_duplicates("event_ts")
    # Prefer existing timeline temp/humidity; only bring wind (+ missing cols)
    bring = [
        c for c in w.columns if c != "event_ts" and (c not in out.columns or c == "wind_speed")
    ]
    if not bring:
        return out
    merged = out.merge(w[["event_ts"] + bring], on="event_ts", how="left", suffixes=("", "_wx"))
    if "wind_speed_wx" in merged.columns:
        merged["wind_speed"] = merged["wind_speed"].fillna(merged["wind_speed_wx"])
        merged = merged.drop(columns=["wind_speed_wx"])
    return merged


def model_feature_columns(cfg: Um6pFeatureConfig | None = None) -> list[str]:
    """
    Canonical feature list for supervised forecasting (XGBoost / Ridge / RF / LGBM).

    Excludes same-time pole shares (composition leakage vs campus_load_kw)
    and residual/z-score of y_t (would leak the target into features).
    """
    _ = cfg or Um6pFeatureConfig()
    cols = [
        "hour_sin",
        "hour_cos",
        "dow_sin",
        "dow_cos",
        "month_sin",
        "month_cos",
        "doy_sin",
        "doy_cos",
        "is_weekend",
        "is_break",
        "load_lag_1h",
        "load_lag_24h",
        "load_lag_168h",
        "rolling_mean_24h",
        "rolling_std_24h",
        "rolling_mean_168h",
        "temperature_c",
        "relative_humidity_pct",
        "temp_x_hour",
        "HDD",
        "CDD",
        "temp_x_humidity",
    ]
    # wind_speed optional — included when merge_benguerir_weather succeeded
    return cols


def anomaly_feature_columns(cfg: Um6pFeatureConfig | None = None) -> list[str]:
    """Leaner set for IsolationForest (no raw poles; campus + context)."""
    cfg = cfg or Um6pFeatureConfig()
    cols = [
        TARGET,
        "load_lag_1h",
        "load_lag_24h",
        "load_lag_168h",
        "rolling_mean_24h",
        "rolling_std_24h",
        "load_residual_24h",
        "load_zscore_24h",
        "hour_sin",
        "hour_cos",
        "dow_sin",
        "is_break",
        "temperature_c",
    ]
    if cfg.keep_zero_indicator and not cfg.drop_all_zero_rows and not cfg.drop_below_min_load:
        cols.append("is_zero_load")
    if cfg.use_pole_shares:
        cols.extend(["gu_share", "science_share", "engineering_share"])
    return cols


def suggest_contamination(
    n_rows: int, *, base: float = 0.01, floor: float = 0.005, ceil: float = 0.05
) -> float:
    """
    Dynamic IF contamination from filtered dataset size.

    Heuristic: aim for ~max(50, 1% of n) anomalies, clipped to [floor, ceil].
    Larger clean windows → slightly lower rate; small windows → higher floor.
    """
    if n_rows <= 0:
        return base
    target_outliers = max(50.0, 0.01 * float(n_rows))
    rate = target_outliers / float(n_rows)
    return float(np.clip(rate, floor, ceil))


def build_um6p_feature_matrix(
    df: pd.DataFrame,
    cfg: Um6pFeatureConfig | None = None,
    *,
    for_anomaly: bool = False,
) -> tuple[pd.DataFrame, list[str], dict]:
    """
    Full transform — order matters:

      1) filter_sensor_outages   ← FIRST (calendar cut + min load)
      2) residual outage QC flags
      3) pole shares (collinearity)
      4) temporal lags / rolling on *clean* series only
      5) dropna warm-up for lag windows

    Returns
    -------
    matrix, feature_cols, report  (report includes dropped_outage_rows for MLflow)
    """
    cfg = cfg or Um6pFeatureConfig()

    # ── 1) EARLY FILTER: Jan–May outage + residual zeros ─────────────────────
    out, filter_report = filter_sensor_outages(df, cfg, load_col=TARGET)
    if out.empty:
        raise ValueError(
            "No rows left after sensor-outage filter. "
            f"Check operational_start={cfg.operational_start!r} / min_load_kw={cfg.min_load_kw}."
        )

    # ── 2) Residual QC flags (mostly empty after early filter) ───────────────
    out = flag_zero_and_outages(out, TARGET, min_hours=cfg.outage_min_hours)
    n_zero = int((out["is_zero_load"] == 1).sum())
    n_outage = int((out["is_outage_block"] == 1).sum())

    if cfg.drop_outage_rows and n_outage:
        out = out.loc[out["is_outage_block"] == 0].copy()
    if cfg.drop_all_zero_rows and n_zero:
        out = out.loc[out["is_zero_load"] == 0].copy()

    # ── 3) Multicollinearity reduction ───────────────────────────────────────
    out = add_pole_composition(out)

    # ── 4) Time features on operational series only ──────────────────────────
    out = add_temporal_load_features(out, TARGET)

    feature_cols = anomaly_feature_columns(cfg) if for_anomaly else model_feature_columns(cfg)
    # Optional columns (e.g. wind_speed) — keep only if present after weather merge
    feature_cols = [c for c in feature_cols if c in out.columns or c == TARGET]
    if "wind_speed" in out.columns and "wind_speed" not in feature_cols and not for_anomaly:
        feature_cols.append("wind_speed")
    missing = [c for c in feature_cols if c not in out.columns and c != TARGET]
    if missing:
        raise KeyError(f"Missing engineered columns: {missing}")

    pole_keep = [c for c in POLE_COLS if c in out.columns]
    keep = (
        ["event_ts", TARGET, "is_zero_load", "is_outage_block", "zero_run_len"]
        + pole_keep
        + [c for c in feature_cols if c not in (TARGET, "is_zero_load")]
    )
    keep = list(dict.fromkeys(keep))
    matrix = out[keep].copy()

    # Warm-up: first 168h of lag_168h are NaN after the cut — drop them
    subset = [c for c in feature_cols if c in matrix.columns]
    n_before_dropna = len(matrix)
    matrix = matrix.dropna(subset=subset).reset_index(drop=True)

    report = {
        **filter_report,
        "n_zero_load_after_early_filter": n_zero,
        "n_outage_block_hours": n_outage,
        # Back-compat aliases used by older notebook / MLflow dashboards
        "n_zero_load": filter_report["n_dropped_below_min_load"] + n_zero,
        "outage_min_hours": cfg.outage_min_hours,
        "drop_outage_rows": cfg.drop_outage_rows,
        "drop_all_zero_rows": cfg.drop_all_zero_rows,
        "n_dropped_lag_warmup": n_before_dropna - len(matrix),
        "n_rows_after_filter": len(matrix),
        "n_features": len(feature_cols),
        "features": feature_cols,
        "use_pole_shares": cfg.use_pole_shares,
        "for_anomaly": for_anomaly,
        "suggested_contamination": suggest_contamination(len(matrix)),
    }
    return matrix, feature_cols, report


def summarize_zero_load_by_month(df: pd.DataFrame, load_col: str = TARGET) -> pd.DataFrame:
    """QC table: zero-load hours per calendar month (for EDA / reports)."""
    tmp = df.copy()
    tmp["event_ts"] = pd.to_datetime(tmp["event_ts"], utc=True)
    tmp["year"] = tmp["event_ts"].dt.year
    tmp["month"] = tmp["event_ts"].dt.month
    tmp["is_zero"] = tmp[load_col].fillna(0) <= 0
    g = tmp.groupby(["year", "month"], as_index=False).agg(
        n_hours=("is_zero", "size"),
        n_zero=("is_zero", "sum"),
    )
    g["pct_zero"] = (100 * g["n_zero"] / g["n_hours"]).round(2)
    return g
