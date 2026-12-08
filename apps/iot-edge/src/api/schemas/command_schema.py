from __future__ import annotations

from pydantic import BaseModel, Field


class CommandRequest(BaseModel):
    building_id: str = Field(pattern=r"^BLD-[A-Z]{2,4}$")
    room_id: str = Field(pattern=r"^R[0-9]{3,4}$")
    command_type: str
    value: float
    unit: str = "celsius"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source: str = "manual_override"
    ttl_seconds: int = Field(default=300, ge=60, le=3600)


class CommandResponse(BaseModel):
    command_id: str
    actuator_id: str
    status: str
    message: str = ""


class OverrideCreate(BaseModel):
    source: str = "manual_override"
    value: float
    ttl_seconds: int | None = None


class OverrideResponse(BaseModel):
    actuator_id: str
    source: str
    value: float
    ttl_seconds: int
    status: str
