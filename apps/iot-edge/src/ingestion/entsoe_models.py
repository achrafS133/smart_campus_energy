"""Pydantic schemas for ENTSO-E grid load ingestion (OMEGA OS)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


MetricType = Literal["actual_load", "generation", "frequency"]
DocumentType = Literal["A65"]
ProcessType = Literal["A16"]


class EntsoeLoadPoint(BaseModel):
    """Single realised load observation aligned to UTC."""

    domain_code: str = Field(..., description="EIC bidding zone code, e.g. 10YMA-ZAEC---Q")
    metric_type: MetricType = "actual_load"
    document_type: DocumentType = "A65"
    process_type: ProcessType = "A16"
    unit: str = Field(default="MW", description="ENTSO-E quantity unit")
    value: float = Field(..., ge=0.0)
    event_ts: datetime = Field(..., description="Interval start in UTC (ISO 8601)")
    position: int = Field(default=1, ge=1)
    source: str = Field(default="entsoe_transparency_platform")

    @field_validator("event_ts")
    @classmethod
    def _ensure_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("event_ts must be timezone-aware UTC")
        return value.astimezone(UTC)


class EntsoeKafkaEnvelope(BaseModel):
    """Wire format published to ``entsoe.actual_load.raw``."""

    payload: EntsoeLoadPoint
    ingestion_ts: datetime

    def to_json_bytes(self) -> bytes:
        return self.model_dump_json().encode("utf-8")
