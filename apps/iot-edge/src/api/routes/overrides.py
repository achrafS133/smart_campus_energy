from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request

from src.api.schemas.command_schema import OverrideCreate, OverrideResponse

logger = logging.getLogger(__name__)
router = APIRouter()

OVERRIDE_TTL = timedelta(hours=2)


@router.post("/{actuator_id}", response_model=OverrideResponse)
async def create_override(actuator_id: str, body: OverrideCreate, request: Request):
    redis_client = request.app.state.redis
    user_roles = getattr(request.state, "user_roles", [])
    if "admin" not in user_roles:
        raise HTTPException(status_code=403, detail="Insufficient role: admin required")

    override_key = f"override:{actuator_id}"
    existing = redis_client.get(override_key)
    if existing:
        raise HTTPException(status_code=409, detail=f"Override already active for {actuator_id}: {existing}")

    ttl_seconds = min(body.ttl_seconds or int(OVERRIDE_TTL.total_seconds()), int(OVERRIDE_TTL.total_seconds()))
    override_data = json.dumps({
        "source": body.source,
        "value": body.value,
        "set_by": getattr(request.state, "user_id", "unknown"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    redis_client.set(override_key, override_data, ex=ttl_seconds)

    state_key = f"actuator:state:{actuator_id}"
    redis_client.hset(state_key, "override_active", "true")

    return OverrideResponse(
        actuator_id=actuator_id,
        source=body.source,
        value=body.value,
        ttl_seconds=ttl_seconds,
        status="active",
    )


@router.delete("/{actuator_id}")
async def delete_override(actuator_id: str, request: Request):
    redis_client = request.app.state.redis
    user_roles = getattr(request.state, "user_roles", [])
    if "admin" not in user_roles:
        raise HTTPException(status_code=403, detail="Insufficient role: admin required")

    override_key = f"override:{actuator_id}"
    deleted = redis_client.delete(override_key)
    if deleted == 0:
        raise HTTPException(status_code=404, detail=f"No active override for {actuator_id}")

    state_key = f"actuator:state:{actuator_id}"
    redis_client.hdel(state_key, "override_active")

    return {"actuator_id": actuator_id, "status": "override_removed"}
