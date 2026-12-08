from __future__ import annotations

import json
import logging
import os
from datetime import datetime, time, timezone
from typing import Any

import redis

from src.actuator.command_builder import Command, CommandSource, CommandType
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))


class ScheduleProfile:
    def __init__(self, name: str, schedule: dict[str, dict[str, Any]]) -> None:
        self.name = name
        self.schedule = schedule

    def get_setpoint(self, current_time: time) -> dict[str, float]:
        hour = current_time.hour
        for period_name, period_cfg in self.schedule.items():
            start = period_cfg.get("start", 0)
            end = period_cfg.get("end", 24)
            if start <= hour < end:
                return period_cfg.get("setpoints", {})
        return {}


CLASSROOM_SCHEDULE = ScheduleProfile(
    name="classroom_weekday",
    schedule={
        "morning": {"start": 8, "end": 12, "setpoints": {"hvac_setpoint": 22.0, "light_dimming_pct": 100.0}},
        "afternoon": {"start": 12, "end": 18, "setpoints": {"hvac_setpoint": 22.0, "light_dimming_pct": 100.0}},
        "evening": {"start": 18, "end": 22, "setpoints": {"hvac_setpoint": 20.0, "light_dimming_pct": 50.0}},
        "night": {"start": 22, "end": 8, "setpoints": {"hvac_setpoint": 18.0, "light_dimming_pct": 10.0}},
    },
)

LAB_SCHEDULE = ScheduleProfile(
    name="lab_weekday",
    schedule={
        "working": {"start": 7, "end": 20, "setpoints": {"hvac_setpoint": 21.0, "light_dimming_pct": 100.0}},
        "night": {"start": 20, "end": 7, "setpoints": {"hvac_setpoint": 18.0, "light_dimming_pct": 20.0}},
    },
)

OFFICE_SCHEDULE = ScheduleProfile(
    name="office_weekday",
    schedule={
        "working": {"start": 8, "end": 18, "setpoints": {"hvac_setpoint": 22.0, "light_dimming_pct": 80.0}},
        "night": {"start": 18, "end": 8, "setpoints": {"hvac_setpoint": 18.0, "light_dimming_pct": 10.0}},
    },
)

CORRIDOR_SCHEDULE = ScheduleProfile(
    name="corridor_always",
    schedule={
        "day": {"start": 6, "end": 22, "setpoints": {"hvac_setpoint": 20.0, "light_dimming_pct": 60.0}},
        "night": {"start": 22, "end": 6, "setpoints": {"hvac_setpoint": 16.0, "light_dimming_pct": 20.0}},
    },
)

ZONE_SCHEDULES: dict[str, ScheduleProfile] = {
    "classroom": CLASSROOM_SCHEDULE,
    "lab": LAB_SCHEDULE,
    "office": OFFICE_SCHEDULE,
    "corridor": CORRIDOR_SCHEDULE,
}


class ScheduleFallback:
    def __init__(self, redis_client: redis.Redis | None = None) -> None:
        self.redis = redis_client or redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

    def get_schedule_commands(self, room_id: str, building_id: str, zone_type: str = "classroom") -> list[Command]:
        schedule = ZONE_SCHEDULES.get(zone_type, CLASSROOM_SCHEDULE)
        now = datetime.now(timezone.utc)
        setpoints = schedule.get_setpoint(now.time())

        if not setpoints:
            return []

        is_weekend = now.weekday() >= 5
        if is_weekend and zone_type in ("classroom", "office"):
            setpoints = {"hvac_setpoint": 18.0, "light_dimming_pct": 10.0}

        commands: list[Command] = []
        for command_type_str, value in setpoints.items():
            try:
                command_type = CommandType(command_type_str)
                cmd = Command(
                    actuator_id=f"act-{building_id[4:7].lower()}-{room_id[1:]}",
                    building_id=building_id,
                    room_id=room_id,
                    command_type=command_type,
                    value=value,
                    unit=self._get_unit(command_type),
                    confidence=1.0,
                    source=CommandSource.SCHEDULE_FALLBACK,
                )
                commands.append(cmd)
            except ValueError:
                logger.warning("unknown_command_type_in_schedule", type=command_type_str)

        return commands

    @staticmethod
    def _get_unit(command_type: CommandType) -> str:
        unit_map = {
            CommandType.HVAC_SETPOINT: "celsius",
            CommandType.LIGHT_DIMMING: "percent",
            CommandType.LIGHT_ON_OFF: "binary",
            CommandType.HVAC_MODE: "mode",
        }
        return unit_map.get(command_type, "unknown")

    def activate_fallback(self, room_id: str, building_id: str, zone_type: str = "classroom") -> list[Command]:
        key = f"fallback:active:{room_id}"
        self.redis.set(key, "true", ex=7200)
        logger.info("schedule_fallback_activated", room_id=room_id)
        return self.get_schedule_commands(room_id, building_id, zone_type)

    def deactivate_fallback(self, room_id: str) -> None:
        key = f"fallback:active:{room_id}"
        self.redis.delete(key)
        logger.info("schedule_fallback_deactivated", room_id=room_id)

    def is_fallback_active(self, room_id: str) -> bool:
        key = f"fallback:active:{room_id}"
        return self.redis.exists(key) > 0

    def check_and_activate_for_unresponsive(self) -> list[Command]:
        all_commands: list[Command] = []
        cursor = 0
        while True:
            cursor, keys = self.redis.scan(cursor, match="actuator:state:*", count=100)
            for key in keys:
                key_str = key if isinstance(key, str) else key.decode()
                state = self.redis.hgetall(key_str)
                if state.get("status") == "UNRESPONSIVE" or state.get(b"status") == b"UNRESPONSIVE":
                    actuator_id = key_str.replace("actuator:state:", "")
                    building_id = state.get("building_id", "BLD-MAIN")
                    room_id = state.get("room_id", "R000")
                    zone_type = state.get("zone_type", "classroom")
                    if isinstance(building_id, bytes):
                        building_id = building_id.decode()
                    if isinstance(room_id, bytes):
                        room_id = room_id.decode()
                    if isinstance(zone_type, bytes):
                        zone_type = zone_type.decode()
                    cmds = self.activate_fallback(room_id, building_id, zone_type)
                    all_commands.extend(cmds)
            if cursor == 0:
                break
        return all_commands


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    fallback = ScheduleFallback()
    fallback.check_and_activate_for_unresponsive()


if __name__ == "__main__":
    main()
