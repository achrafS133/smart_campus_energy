"""
Versioned feature contract for the UM6P campus digital twin (Pipeline V2).

This is the pragmatic substitute for a full Feast feature store:
  - single source of truth for forecast / anomaly feature names
  - contract version stamped on Gold artifacts and online cache entries
  - schema validation helpers used by Gold builder, gates, and serving

Must stay aligned with ``Um6pFeatures`` / ``AnomalyFeatures`` in serving/main.py.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from typing import Any

# Bump when feature names or semantics change (forces Gold rebuild + retrain).
CONTRACT_VERSION = "um6p-features-v1"
OPERATIONAL_START = "2024-05-15"
MIN_LOAD_KW = 1.0
TARGET = "campus_load_kw"

# Canonical forecast features — order matches serving Um6pFeatures / LightGBM bundle.
UM6P_FORECAST_FEATURES: tuple[str, ...] = (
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
    "wind_speed",
)

UM6P_ANOMALY_FEATURES: tuple[str, ...] = (
    "campus_load_kw",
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
    "gu_share",
    "science_share",
    "engineering_share",
)

# Columns persisted in the local Gold parquet (features + target + timestamp).
GOLD_KEEP_COLUMNS: tuple[str, ...] = ("event_ts", TARGET) + UM6P_FORECAST_FEATURES


@dataclass(frozen=True)
class FeatureContract:
    """Serializable contract metadata written next to Gold / online entries."""

    version: str = CONTRACT_VERSION
    entity: str = "campus_um6p"
    target: str = TARGET
    operational_start: str = OPERATIONAL_START
    min_load_kw: float = MIN_LOAD_KW
    forecast_features: tuple[str, ...] = UM6P_FORECAST_FEATURES
    anomaly_features: tuple[str, ...] = UM6P_ANOMALY_FEATURES

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["forecast_features"] = list(self.forecast_features)
        d["anomaly_features"] = list(self.anomaly_features)
        return d


DEFAULT_CONTRACT = FeatureContract()


@dataclass
class ValidationResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def raise_if_invalid(self) -> None:
        if not self.ok:
            raise ValueError("; ".join(self.errors))


def validate_feature_dict(
    features: dict[str, Any],
    *,
    kind: str = "forecast",
    contract: FeatureContract | None = None,
) -> ValidationResult:
    """Validate a feature payload against the contract (names + basic types)."""
    contract = contract or DEFAULT_CONTRACT
    expected = contract.forecast_features if kind == "forecast" else contract.anomaly_features
    errors: list[str] = []
    warnings: list[str] = []
    missing = [c for c in expected if c not in features]
    if missing:
        errors.append(f"missing features: {missing}")
    extra = [k for k in features if k not in expected]
    if extra:
        warnings.append(f"extra features ignored: {extra}")
    for col in expected:
        if col not in features:
            continue
        val = features[col]
        if val is None:
            errors.append(f"{col} is null")
            continue
        try:
            float(val)
        except (TypeError, ValueError):
            errors.append(f"{col} is not numeric: {val!r}")
    return ValidationResult(ok=not errors, errors=errors, warnings=warnings)


def validate_feature_frame(
    columns: Iterable[str],
    *,
    kind: str = "forecast",
    require_target: bool = True,
    contract: FeatureContract | None = None,
) -> ValidationResult:
    """Validate that a dataframe / parquet has the contracted columns."""
    contract = contract or DEFAULT_CONTRACT
    cols = set(columns)
    errors: list[str] = []
    expected = (
        list(contract.forecast_features) if kind == "forecast" else list(contract.anomaly_features)
    )
    if require_target and contract.target not in cols and kind == "forecast":
        errors.append(f"missing target column {contract.target!r}")
    missing = [c for c in expected if c not in cols]
    if missing:
        errors.append(f"missing feature columns: {missing}")
    return ValidationResult(ok=not errors, errors=errors)


def contract_manifest(**extra: Any) -> dict[str, Any]:
    """Build a Gold / pipeline manifest dict with contract + optional metadata."""
    base = DEFAULT_CONTRACT.to_dict()
    base.update(extra)
    return base
