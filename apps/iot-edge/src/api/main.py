from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.middleware.auth import AuthMiddleware
from src.api.middleware.rate_limiter import RateLimiterMiddleware
from src.api.routes import commands, overrides, predictions, sensors
from src.monitoring.health_checker import HealthChecker

logger = logging.getLogger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    app.state.health_checker = HealthChecker(redis_client=app.state.redis)
    logger.info("api_server_started")
    yield
    app.state.redis.close()
    logger.info("api_server_stopped")


app = FastAPI(
    title="Smart Campus IoT API",
    version="1.0.0",
    description="REST API for campus sensor data, ML predictions, and actuator control",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuthMiddleware)
app.add_middleware(RateLimiterMiddleware, max_requests=int(os.getenv("RATE_LIMIT_MAX", "100")), window_seconds=int(os.getenv("RATE_LIMIT_WINDOW", "60")))

app.include_router(sensors.router, prefix="/sensors", tags=["sensors"])
app.include_router(predictions.router, prefix="/predictions", tags=["predictions"])
app.include_router(commands.router, prefix="/commands", tags=["commands"])
app.include_router(overrides.router, prefix="/overrides", tags=["overrides"])


@app.get("/health/actuators", tags=["health"])
async def health_actuators():
    hc: HealthChecker = app.state.health_checker
    return await hc.get_actuator_health()


@app.get("/drift/report", tags=["monitoring"])
async def drift_report():
    import json

    report_path = os.getenv("DRIFT_REPORT_PATH", "metrics/drift_report.json")
    if os.path.exists(report_path):
        with open(report_path) as f:
            return json.load(f)
    return {"status": "no_report_available", "models": {}}


@app.get("/health", tags=["health"])
async def health():
    return {"status": "healthy", "version": "1.0.0"}
