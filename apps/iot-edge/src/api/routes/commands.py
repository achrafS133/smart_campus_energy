from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request

from src.actuator.command_builder import Command, CommandSource, CommandType
from src.actuator.debounce_engine import DebounceEngine
from src.actuator.safety_validator import SafetyValidator
from src.api.schemas.command_schema import CommandRequest, CommandResponse
from src.monitoring.metrics_exporter import CAMPUS_METRICS
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)
router = APIRouter()

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")


@router.post("/{actuator_id}", response_model=CommandResponse)
async def send_command(actuator_id: str, body: CommandRequest, request: Request):
    redis_client = request.app.state.redis
    user_roles = getattr(request.state, "user_roles", [])
    if "operator" not in user_roles and "admin" not in user_roles:
        raise HTTPException(status_code=403, detail="Insufficient role: operator or admin required")

    try:
        command_type = CommandType(body.command_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid command_type: {body.command_type}")

    command = Command(
        actuator_id=actuator_id,
        building_id=body.building_id,
        room_id=body.room_id,
        command_type=command_type,
        value=body.value,
        unit=body.unit,
        confidence=body.confidence,
        source=CommandSource.MANUAL_OVERRIDE if body.source == "manual_override" else CommandSource.ML_PREDICTION,
        ttl_seconds=body.ttl_seconds,
    )

    debounce = DebounceEngine(redis_client=redis_client)
    allowed, reason = debounce.should_allow(actuator_id, command_type.value)
    if not allowed:
        CAMPUS_METRICS["command_rejected_total"].inc(labels={"actuator_id": actuator_id, "rejection_reason": "DEBOUNCE"})
        raise HTTPException(status_code=429, detail=f"Debounce rejected: {reason}")

    validator = SafetyValidator(redis_client=redis_client)
    result = validator.validate(command)
    if result.reject:
        CAMPUS_METRICS["command_rejected_total"].inc(labels={"actuator_id": actuator_id, "rejection_reason": result.reason})
        raise HTTPException(status_code=422, detail=f"Safety validation failed: {result.reason}")

    try:
        from confluent_kafka import Producer

        producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP, "client.id": "api-command-sender"})
        producer.produce(
            topic="campus.commands.output",
            key=actuator_id.encode(),
            value=command.model_dump_json().encode(),
        )
        producer.poll(timeout=1.0)
    except Exception as e:
        logger.error("kafka_produce_failed", error=str(e))
        raise HTTPException(status_code=503, detail="Failed to publish command to Kafka")

    pending_key = f"cmd:pending:{command.command_id}"
    redis_client.hset(pending_key, mapping={
        "actuator_id": actuator_id,
        "command_type": command_type.value,
        "value": str(body.value),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    redis_client.expire(pending_key, 300)

    debounce.record_execution(actuator_id, command_type.value)

    return CommandResponse(
        command_id=command.command_id,
        actuator_id=actuator_id,
        status="published",
        message="Command published to campus.commands.output",
    )
