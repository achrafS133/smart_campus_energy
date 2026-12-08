from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import redis


class HysteresisBandController:
    def __init__(self, upper_threshold: float, lower_threshold: float, initial_state: str = "OFF") -> None:
        if upper_threshold <= lower_threshold:
            raise ValueError(f"Upper threshold ({upper_threshold}) must be > lower threshold ({lower_threshold})")
        self.upper = upper_threshold
        self.lower = lower_threshold
        self.state = initial_state

    def evaluate(self, value: float) -> str:
        if self.state == "OFF" and value >= self.upper:
            self.state = "ON"
        elif self.state == "ON" and value <= self.lower:
            self.state = "OFF"
        return self.state

    def band_width(self) -> float:
        return self.upper - self.lower


class TimeDelayHysteresis:
    def __init__(self, redis_client: redis.Redis, off_delay_seconds: int = 600, on_delay_seconds: int = 0) -> None:
        self.redis = redis_client
        self.off_delay = off_delay_seconds
        self.on_delay = on_delay_seconds

    def evaluate(self, room_id: str, occupancy_count: int) -> str:
        key = f"hysteresis_timedelay:{room_id}"
        now_ts = datetime.now(timezone.utc).timestamp()
        stored = self.redis.hgetall(key)

        if occupancy_count > 0:
            if stored and stored.get(b"state") == b"OFF":
                self.redis.hset(key, mapping={"state": "PENDING_ON", "since": now_ts})
                if self.on_delay == 0:
                    self.redis.hset(key, "state", "ON")
                    return "ON"
                return "OFF"
            self.redis.hset(key, mapping={"state": "ON", "since": now_ts})
            return "ON"
        else:
            if not stored or stored.get(b"state") != b"ON":
                return "OFF"
            since = float(stored.get(b"since", now_ts))
            elapsed = now_ts - since
            if elapsed >= self.off_delay:
                self.redis.hset(key, mapping={"state": "OFF", "since": now_ts})
                return "OFF"
            return "ON"


CAMPUS_HYSTERESIS_PROFILES: dict[str, dict[str, HysteresisBandController]] = {
    "hvac_cooling": {
        "classroom": HysteresisBandController(upper_threshold=26.0, lower_threshold=23.0),
        "lab": HysteresisBandController(upper_threshold=24.0, lower_threshold=21.0),
        "office": HysteresisBandController(upper_threshold=25.0, lower_threshold=22.0),
        "corridor": HysteresisBandController(upper_threshold=28.0, lower_threshold=20.0),
    },
    "hvac_heating": {
        "classroom": HysteresisBandController(upper_threshold=21.0, lower_threshold=18.0),
        "lab": HysteresisBandController(upper_threshold=22.0, lower_threshold=19.0),
        "office": HysteresisBandController(upper_threshold=21.5, lower_threshold=18.5),
        "corridor": HysteresisBandController(upper_threshold=19.0, lower_threshold=16.0),
    },
    "lighting_dimming": {
        "classroom": HysteresisBandController(upper_threshold=0.5, lower_threshold=0.2),
        "corridor": HysteresisBandController(upper_threshold=0.3, lower_threshold=0.1),
    },
}
