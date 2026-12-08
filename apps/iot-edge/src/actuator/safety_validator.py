from __future__ import annotations

from datetime import timedelta
from typing import Any

import redis

from src.actuator.command_builder import Command, CommandType, ValidationResult


class SafetyValidator:
    HARD_LIMITS: dict[str, dict[str, float]] = {
        "hvac_setpoint": {"min": 16.0, "max": 30.0},
        "light_dimming": {"min": 10.0, "max": 100.0},
        "light_on_off": {"min": 0.0, "max": 1.0},
        "hvac_mode": {"min": 0.0, "max": 3.0},
    }

    MAX_DELTA: dict[str, float] = {
        "hvac_setpoint": 3.0,
        "light_dimming": 30.0,
        "light_on_off": 1.0,
        "hvac_mode": 1.0,
    }

    MIN_CONFIDENCE = 0.6
    OVERRIDE_SOURCES = {"manual_override", "emergency_shutdown", "fire_alarm"}
    OVERRIDE_TTL = timedelta(hours=2)

    def __init__(self, redis_client: redis.Redis) -> None:
        self.redis = redis_client

    def validate(self, command: Command) -> ValidationResult:
        checkers = [
            self._check_hard_limits,
            self._check_active_override,
            self._check_emergency_state,
            self._check_model_confidence,
            self._check_delta_from_current,
        ]
        for checker in checkers:
            result = checker(command)
            if result.reject:
                return result
        return ValidationResult(reject=False, reason="OK")

    def _check_hard_limits(self, command: Command) -> ValidationResult:
        limits = self.HARD_LIMITS.get(command.command_type.value)
        if limits and (command.value < limits["min"] or command.value > limits["max"]):
            clamped = max(limits["min"], min(limits["max"], command.value))
            return ValidationResult(
                reject=True,
                reason=f"HARD_LIMIT_VIOLATION: {command.value} outside [{limits['min']}, {limits['max']}]",
                suggested_value=clamped,
            )
        return ValidationResult(reject=False, reason="OK")

    def _check_active_override(self, command: Command) -> ValidationResult:
        override_key = f"override:{command.actuator_id}"
        override_data = self.redis.get(override_key)
        if override_data is not None:
            return ValidationResult(
                reject=True,
                reason=f"ACTIVE_OVERRIDE: source={override_data.decode()}",
            )
        return ValidationResult(reject=False, reason="OK")

    def _check_emergency_state(self, command: Command) -> ValidationResult:
        if self.redis.sismember("emergency:buildings", command.building_id):
            return ValidationResult(reject=True, reason="EMERGENCY_LOCKOUT")
        return ValidationResult(reject=False, reason="OK")

    def _check_model_confidence(self, command: Command) -> ValidationResult:
        if command.source.value == "ml_prediction" and command.confidence < self.MIN_CONFIDENCE:
            return ValidationResult(
                reject=True,
                reason=f"LOW_CONFIDENCE: {command.confidence:.2f} < {self.MIN_CONFIDENCE}",
            )
        return ValidationResult(reject=False, reason="OK")

    def _check_delta_from_current(self, command: Command) -> ValidationResult:
        current = self._get_current_state(command.actuator_id)
        if current is None:
            return ValidationResult(reject=False, reason="NO_CURRENT_STATE")
        delta = abs(command.value - current)
        max_delta = self.MAX_DELTA.get(command.command_type.value, 999.0)
        if delta > max_delta:
            step = current + (max_delta if command.value > current else -max_delta)
            return ValidationResult(
                reject=True,
                reason=f"DELTA_TOO_LARGE: delta={delta:.2f} > max={max_delta:.2f}",
                suggested_value=step,
            )
        return ValidationResult(reject=False, reason="OK")

    def _get_current_state(self, actuator_id: str) -> float | None:
        key = f"actuator:state:{actuator_id}"
        val = self.redis.hget(key, "current_value")
        if val is not None:
            return float(val)
        return None
