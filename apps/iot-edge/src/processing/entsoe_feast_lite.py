"""Sync ENTSO-E gold Parquet to Redis when Feast CLI/SDK is unavailable."""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import redis

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
FEAST_PARQUET = ROOT / "config" / "feast" / "feature_repo" / "data" / "entsoe_grid_demo.parquet"
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_LATEST_KEY = os.getenv("ENTSOE_REDIS_LATEST_KEY", "entsoe:grid:latest")


def sync_entsoe_redis() -> dict:
    """Load latest grid row from Feast offline parquet and cache in Redis."""
    if not FEAST_PARQUET.exists():
        raise FileNotFoundError(f"missing feast parquet: {FEAST_PARQUET}")

    df = pd.read_parquet(FEAST_PARQUET)
    if df.empty:
        raise ValueError("entsoe feast parquet is empty")

    latest = df.sort_values("event_ts").iloc[-1]
    event_ts = pd.Timestamp(latest["event_ts"])
    if event_ts.tzinfo is None:
        event_ts = event_ts.tz_localize(UTC)

    payload = {
        "domain_code": str(latest["domain_code"]),
        "metric_type": str(latest.get("metric_type", "actual_load")),
        "unit": str(latest.get("unit", "MW")),
        "value": float(latest["grid_load_mw"]),
        "event_ts": event_ts.isoformat(),
        "ingestion_ts": datetime.now(UTC).isoformat(),
        "source": "entsoe_feast_lite",
    }

    client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    client.set(REDIS_LATEST_KEY, json.dumps(payload), ex=86400)
    logger.info(
        "entsoe_feast_lite_synced key=%s domain=%s mw=%.2f",
        REDIS_LATEST_KEY,
        payload["domain_code"],
        payload["value"],
    )
    return payload


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    sync_entsoe_redis()


if __name__ == "__main__":
    main()
