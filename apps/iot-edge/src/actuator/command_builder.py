from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class CommandType(str, Enum):
    HVAC_SETPOINT = "hvac_setpoint"
    LIGHT_ON_OFF = "light_on_off"
    LIGHT_DIMMING = "light_dimming"
    HVAC_MODE = "hvac_mode"


class CommandSource(str, Enum):
    ML_PREDICTION = "ml_prediction"
    MANUAL_OVERRIDE = "manual_override"
    SCHEDULE_FALLBACK = "schedule_fallback"
    EMERGENCY = "emergency"


class Command(BaseModel):
    command_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    actuator_id: str = Field(pattern=r"^act-[a-z]{2,4}-[0-9a-z]+$")
    building_id: str = Field(pattern=r"^BLD-[A-Z]{2,4}$")
    room_id: str = Field(pattern=r"^R[0-9]{3,4}$")
    command_type: CommandType
    value: float
    unit: str
    confidence: float = Field(ge=0.0, le=1.0)
    source: CommandSource
    model_version: str = Field(default="N/A")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ttl_seconds: int = Field(default=300, ge=60, le=3600)

    @field_validator("value")
    @classmethod
    def validate_value_range(cls, v: float, info: Any) -> float:
        hard_limits = {
            CommandType.HVAC_SETPOINT: (16.0, 30.0),
            CommandType.LIGHT_ON_OFF: (0.0, 1.0),
            CommandType.LIGHT_DIMMING: (10.0, 100.0),
            CommandType.HVAC_MODE: (0.0, 3.0),
        }
        ct = info.data.get("command_type")
        if ct and ct in hard_limits:
            lo, hi = hard_limits[ct]
            if v < lo or v > hi:
                raise ValueError(f"{ct.value} value must be in [{lo}, {hi}], got {v}")
        return v

    def compute_checksum(self, shared_key: bytes) -> str:
        payload = f"{self.command_id}|{self.actuator_id}|{self.command_type.value}|{self.value}|{self.timestamp.isoformat()}"
        return hmac.new(shared_key, payload.encode(), hashlib.sha256).hexdigest()


class CommandAck(BaseModel):
    command_id: str
    actuator_id: str
    status: str = Field(pattern=r"^(EXECUTED|DUPLICATE|EXPIRED|REJECTED|UNREACHABLE)$")
    executed_at: datetime | None = None
    actual_value: float | None = None
    reason: str = ""


class ValidationResult(BaseModel):
    reject: bool
    reason: str
    suggested_value: float | None = None
