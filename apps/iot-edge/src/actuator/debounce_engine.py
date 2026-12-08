from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import redis


class DebounceEngine:
    MIN_COMMAND_INTERVAL: dict[str, timedelta] = {
        "hvac_setpoint": timedelta(minutes=15),
        "light_on_off": timedelta(minutes=5),
        "light_dimming": timedelta(minutes=2),
    }

    MAX_DAILY_TRANSITIONS: dict[str, int] = {
        "hvac_setpoint": 24,
        "light_on_off": 12,
        "light_dimming": 60,
    }

    def __init__(self, redis_client: redis.Redis) -> None:
        self.redis = redis_client

    def should_allow(self, actuator_id: str, command_type: str) -> tuple[bool, str]:
        if command_type not in self.MIN_COMMAND_INTERVAL:
            return True, "UNKNOWN_TYPE_ALLOWED"

        interval_key = f"debounce:{actuator_id}:{command_type}"
        last_ts_bytes = self.redis.get(interval_key)
        if last_ts_bytes is not None:
            last_ts = datetime.fromisoformat(last_ts_bytes.decode())
            elapsed = datetime.now(timezone.utc) - last_ts
            min_interval = self.MIN_COMMAND_INTERVAL[command_type]
            if elapsed < min_interval:
                remaining = min_interval - elapsed
                return False, f"COOLDOWN_ACTIVE: {remaining.seconds}s remaining of {min_interval.seconds}s"

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        daily_key = f"daily_count:{actuator_id}:{command_type}:{today}"
        daily_count = int(self.redis.get(daily_key) or 0)
        max_daily = self.MAX_DAILY_TRANSITIONS[command_type]
        if daily_count >= max_daily:
            return False, f"DAILY_LIMIT_REACHED: {daily_count}/{max_daily}"

        return True, "OK"

    def record_execution(self, actuator_id: str, command_type: str) -> None:
        interval_key = f"debounce:{actuator_id}:{command_type}"
        self.redis.set(interval_key, datetime.now(timezone.utc).isoformat(), ex=3600)

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        daily_key = f"daily_count:{actuator_id}:{command_type}:{today}"
        pipe = self.redis.pipeline()
        pipe.incr(daily_key)
        pipe.expire(daily_key, 86400 * 2)
        pipe.execute()

    def get_daily_count(self, actuator_id: str, command_type: str) -> int:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        daily_key = f"daily_count:{actuator_id}:{command_type}:{today}"
        return int(self.redis.get(daily_key) or 0)
