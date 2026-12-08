from __future__ import annotations

import os
from typing import Any

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

CAMPUS_METRIC_NAMES = {
    "sensor_ingest_rate": "campus_sensor_ingest_rate",
    "kafka_consumer_lag": "campus_kafka_consumer_lag",
    "inference_latency_seconds": "campus_inference_latency_seconds",
    "prediction_confidence": "campus_prediction_confidence",
    "model_drift_score": "campus_model_drift_score",
    "command_rejected_total": "campus_command_rejected_total",
    "command_ack_latency": "campus_actuator_ack_latency_seconds",
    "daily_transition_count": "campus_daily_transition_count",
}


class CampusMetrics:
    def __init__(self) -> None:
        self._counters: dict[str, float] = {}
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = {}

    def _key(self, name: str, labels: dict[str, str] | None = None) -> str:
        if not labels:
            return name
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"

    def inc(self, name: str = "", value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        self._counters[key] = self._counters.get(key, 0.0) + value

    def set_gauge(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        self._gauges[key] = value

    def observe(self, value: float, name: str = "", labels: dict[str, str] | None = None) -> None:
        key = self._key(name, labels)
        if key not in self._histograms:
            self._histograms[key] = []
        self._histograms[key].append(value)
        if len(self._histograms[key]) > 10000:
            self._histograms[key] = self._histograms[key][-5000:]

    def get_counter(self, name: str, labels: dict[str, str] | None = None) -> float:
        key = self._key(name, labels)
        return self._counters.get(key, 0.0)

    def get_gauge(self, name: str, labels: dict[str, str] | None = None) -> float:
        key = self._key(name, labels)
        return self._gauges.get(key, 0.0)

    def get_histogram_stats(self, name: str, labels: dict[str, str] | None = None) -> dict[str, float]:
        key = self._key(name, labels)
        values = self._histograms.get(key, [])
        if not values:
            return {"count": 0, "sum": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0}
        sorted_vals = sorted(values)
        return {
            "count": len(sorted_vals),
            "sum": round(sum(sorted_vals), 4),
            "p50": round(sorted_vals[int(len(sorted_vals) * 0.5)], 4),
            "p95": round(sorted_vals[int(len(sorted_vals) * 0.95)], 4),
            "p99": round(sorted_vals[min(int(len(sorted_vals) * 0.99), len(sorted_vals) - 1)], 4),
        }

    def export_prometheus(self) -> str:
        lines: list[str] = []
        for key, value in sorted(self._counters.items()):
            lines.append(f"{key} {value}")
        for key, value in sorted(self._gauges.items()):
            lines.append(f"{key} {value}")
        for key, values in sorted(self._histograms.items()):
            stats = self.get_histogram_stats(key.split("{")[0] if "{" in key else key)
            lines.append(f"{key}_count {stats['count']}")
            lines.append(f"{key}_sum {stats['sum']}")
        return "\n".join(lines) + "\n"


CAMPUS_METRICS = CampusMetrics()


PROMETHEUS_PORT = int(os.getenv("PROMETHEUS_METRICS_PORT", "9090"))


class MetricsExporter:
    def __init__(self, metrics: CampusMetrics = CAMPUS_METRICS, port: int = PROMETHEUS_PORT) -> None:
        self.metrics = metrics
        self.port = port

    def get_prometheus_output(self) -> str:
        return self.metrics.export_prometheus()

    async def serve_metrics(self) -> None:
        from starlette.applications import Starlette
        from starlette.requests import Request
        from starlette.responses import PlainTextResponse
        from starlette.routing import Route

        async def metrics_endpoint(request: Request) -> PlainTextResponse:
            return PlainTextResponse(self.get_prometheus_output(), media_type="text/plain")

        app = Starlette(routes=[Route("/metrics", metrics_endpoint)])

        import uvicorn

        config = uvicorn.Config(app, host="0.0.0.0", port=self.port, log_level="info")
        server = uvicorn.Server(config)
        await server.serve()
