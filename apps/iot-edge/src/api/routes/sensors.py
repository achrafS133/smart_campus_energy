from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Request

from src.api.schemas.response_schema import SensorLatestResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{room_id}/latest", response_model=SensorLatestResponse)
async def get_latest_sensor(room_id: str, request: Request):
    redis_client = request.app.state.redis
    key = f"room:{room_id}:latest"
    data = redis_client.hgetall(key)
    if not data:
        return SensorLatestResponse(room_id=room_id, sensors={}, status="no_data")
    sensors_data: dict[str, Any] = {}
    for field, value in data.items():
        if isinstance(field, bytes):
            field = field.decode()
        if isinstance(value, bytes):
            value = value.decode()
        sensors_data[field] = value
    return SensorLatestResponse(room_id=room_id, sensors=sensors_data, status="ok")
