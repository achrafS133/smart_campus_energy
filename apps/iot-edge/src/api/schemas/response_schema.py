from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class SensorLatestResponse(BaseModel):
    room_id: str
    sensors: dict[str, Any] = {}
    status: str = "ok"


class PredictionResponse(BaseModel):
    room_id: str
    model_name: str
    model_version: str
    prediction: float
    confidence: float
    horizon_minutes: int
    timestamp: str
    status: str = "ok"


class ActuatorHealthResponse(BaseModel):
    total_actuators: int
    healthy: int
    unresponsive: int
    override_active: int
    details: list[dict[str, Any]] = []


class DriftReportResponse(BaseModel):
    status: str
    models: dict[str, Any] = {}
