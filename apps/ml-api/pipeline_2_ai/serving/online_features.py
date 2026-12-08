"""
Online feature cache for Pipeline V2 (lightweight feature store).

Materializes the latest campus forecast (+ optional anomaly) feature vector
from telemetry / Kafka / explicit API upserts. No Redis required — in-process
dict with optional Redis backend when ``ONLINE_FEATURES_REDIS_URL`` is set.

Used by:
  GET  /features/online
  POST /features/online
  POST /predict/online
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from loguru import logger

# Keep aligned with Um6pFeatures / feature_contract.UM6P_FORECAST_FEATURES
CONTRACT_VERSION = os.getenv("FEATURE_CONTRACT_VERSION", "um6p-features-v1")

FORECAST_FEATURE_COLS = [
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
]

ANOMALY_FEATURE_COLS = [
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
]

ENTITY_KEY = os.getenv("ONLINE_FEATURES_ENTITY", "campus_um6p")
STALE_AFTER_SEC = float(os.getenv("ONLINE_FEATURES_STALE_SEC", "120"))
REDIS_URL = os.getenv("ONLINE_FEATURES_REDIS_URL", "").strip()


@dataclass
class OnlineFeatureRecord:
    entity: str
    features: dict[str, float]
    anomaly_features: dict[str, float] | None
    source: str
    contract_version: str
    updated_at: str
    updated_ts: float = field(default_factory=time.time)

    def age_seconds(self) -> float:
        return max(0.0, time.time() - self.updated_ts)

    def is_stale(self, stale_after: float = STALE_AFTER_SEC) -> bool:
        return self.age_seconds() > stale_after

    def to_dict(self) -> dict[str, Any]:
        return {
            "entity": self.entity,
            "features": self.features,
            "anomaly_features": self.anomaly_features,
            "source": self.source,
            "contract_version": self.contract_version,
            "updated_at": self.updated_at,
            "age_seconds": round(self.age_seconds(), 3),
            "stale": self.is_stale(),
        }


class OnlineFeatureStore:
    """Thread-safe latest-feature cache (memory, optional Redis mirror)."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._records: dict[str, OnlineFeatureRecord] = {}
        self._redis = None
        self._upserts = 0
        if REDIS_URL:
            try:
                import redis  # type: ignore

                self._redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
                self._redis.ping()
                logger.info("OnlineFeatureStore: Redis backend enabled")
            except Exception as exc:  # noqa: BLE001
                logger.warning("OnlineFeatureStore: Redis unavailable ({}) — memory only", exc)
                self._redis = None

    @property
    def upsert_count(self) -> int:
        return self._upserts

    def upsert(
        self,
        features: dict[str, Any],
        *,
        entity: str = ENTITY_KEY,
        anomaly_features: dict[str, Any] | None = None,
        source: str = "api",
        contract_version: str = CONTRACT_VERSION,
    ) -> OnlineFeatureRecord:
        forecast = {
            k: float(features[k])
            for k in FORECAST_FEATURE_COLS
            if k in features and features[k] is not None
        }
        missing = [k for k in FORECAST_FEATURE_COLS if k not in forecast]
        if missing:
            raise ValueError(f"incomplete forecast features: {missing}")

        anomaly: dict[str, float] | None = None
        if anomaly_features:
            anomaly = {
                k: float(anomaly_features[k])
                for k in ANOMALY_FEATURE_COLS
                if k in anomaly_features and anomaly_features[k] is not None
            }

        rec = OnlineFeatureRecord(
            entity=entity,
            features=forecast,
            anomaly_features=anomaly,
            source=source,
            contract_version=contract_version,
            updated_at=datetime.now(UTC).isoformat(),
            updated_ts=time.time(),
        )
        with self._lock:
            self._records[entity] = rec
            self._upserts += 1
            if self._redis is not None:
                try:
                    self._redis.set(
                        f"um6p:online_features:{entity}",
                        json.dumps(rec.to_dict()),
                        ex=int(max(STALE_AFTER_SEC * 5, 600)),
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Redis upsert failed: {}", exc)
        return rec

    def get(self, entity: str = ENTITY_KEY) -> OnlineFeatureRecord | None:
        with self._lock:
            rec = self._records.get(entity)
            if rec is not None:
                return rec
            if self._redis is not None:
                try:
                    raw = self._redis.get(f"um6p:online_features:{entity}")
                    if raw:
                        data = json.loads(raw)
                        return OnlineFeatureRecord(
                            entity=data["entity"],
                            features=data["features"],
                            anomaly_features=data.get("anomaly_features"),
                            source=data.get("source", "redis"),
                            contract_version=data.get("contract_version", CONTRACT_VERSION),
                            updated_at=data.get("updated_at", datetime.now(UTC).isoformat()),
                            updated_ts=time.time() - float(data.get("age_seconds", 0)),
                        )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Redis get failed: {}", exc)
        return None

    def freshness_seconds(self, entity: str = ENTITY_KEY) -> float | None:
        rec = self.get(entity)
        if rec is None:
            return None
        return rec.age_seconds()


# Process-wide singleton used by FastAPI + telemetry loop.
STORE = OnlineFeatureStore()


def extract_forecast_from_telemetry(payload: dict[str, Any]) -> dict[str, float] | None:
    """Pull forecast feature dict from a telemetry tick payload if complete."""
    try:
        return {k: float(payload[k]) for k in FORECAST_FEATURE_COLS}
    except (KeyError, TypeError, ValueError):
        return None


def extract_anomaly_from_telemetry(payload: dict[str, Any]) -> dict[str, float] | None:
    try:
        return {k: float(payload[k]) for k in ANOMALY_FEATURE_COLS}
    except (KeyError, TypeError, ValueError):
        return None
