from __future__ import annotations

import json
import os
from typing import Any

from fastapi import APIRouter, Request

from src.api.schemas.response_schema import PredictionResponse
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)
router = APIRouter()

PREDICTIONS_TOPIC = "campus.model.predictions"


@router.get("/{room_id}", response_model=PredictionResponse)
async def get_prediction(room_id: str, request: Request):
    redis_client = request.app.state.redis
    key = f"prediction:latest:{room_id}"
    data = redis_client.get(key)
    if data:
        try:
            pred = json.loads(data)
            return PredictionResponse(
                room_id=room_id,
                model_name=pred.get("model_name", "unknown"),
                model_version=pred.get("model_version", "N/A"),
                prediction=pred.get("prediction", 0.0),
                confidence=pred.get("confidence", 0.0),
                horizon_minutes=pred.get("horizon_minutes", 15),
                timestamp=pred.get("timestamp", ""),
                status="ok",
            )
        except json.JSONDecodeError:
            logger.warning("invalid_prediction_data_in_redis", room_id=room_id)

    fallback_path = os.getenv("PREDICTION_CACHE_PATH", "metrics/latest_predictions.json")
    if os.path.exists(fallback_path):
        with open(fallback_path) as f:
            all_preds = json.load(f)
        if room_id in all_preds:
            pred = all_preds[room_id]
            return PredictionResponse(
                room_id=room_id,
                model_name=pred.get("model_name", "unknown"),
                model_version=pred.get("model_version", "N/A"),
                prediction=pred.get("prediction", 0.0),
                confidence=pred.get("confidence", 0.0),
                horizon_minutes=pred.get("horizon_minutes", 15),
                timestamp=pred.get("timestamp", ""),
                status="cached",
            )

    return PredictionResponse(
        room_id=room_id,
        model_name="none",
        model_version="N/A",
        prediction=0.0,
        confidence=0.0,
        horizon_minutes=0,
        timestamp="",
        status="no_prediction",
    )
