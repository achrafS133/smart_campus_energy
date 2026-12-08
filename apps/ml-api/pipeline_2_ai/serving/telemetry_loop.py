"""
Persistent campus telemetry producer + inference driver for OMEGA / Grafana.

Every ``TELEMETRY_INTERVAL_SEC`` (default 5s):
  1. Generates realistic UM6P campus load + weather features.
  2. Publishes sensor events to MQTT (EMQX) and Kafka (best-effort).
  3. Invokes the FastAPI predict + anomaly handlers so Prometheus counters stay live.

Enable with ``TELEMETRY_LOOP_ENABLED=1`` (default ON for MODEL_KIND=um6p).
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import random
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger

# ── Configuration ─────────────────────────────────────────────────────────────
TELEMETRY_INTERVAL_SEC = float(os.getenv("TELEMETRY_INTERVAL_SEC", "3"))
TELEMETRY_DATA_MODE = os.getenv("TELEMETRY_DATA_MODE", "replay").lower()
_SERVING_DIR = Path(__file__).resolve().parent
_DEFAULT_FORECAST_PARQUET = (
    _SERVING_DIR.parent / "artifacts" / "um6p" / "um6p_features_sample.parquet"
)
_DEFAULT_ANOMALY_PARQUET = (
    _SERVING_DIR.parent / "artifacts" / "um6p" / "um6p_anomaly_sample.parquet"
)
TELEMETRY_FORECAST_PARQUET = Path(
    os.getenv("TELEMETRY_FORECAST_PARQUET", str(_DEFAULT_FORECAST_PARQUET))
)
TELEMETRY_ANOMALY_PARQUET = Path(
    os.getenv("TELEMETRY_ANOMALY_PARQUET", str(_DEFAULT_ANOMALY_PARQUET))
)

FORECAST_FEATURE_COLS = [
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "dow_cos",
    "month_sin",
    "month_cos",
    "doy_sin",
    "doy_cos",
    "is_weekend",
    "is_break",
    "load_lag_1h",
    "load_lag_24h",
    "load_lag_168h",
    "rolling_mean_24h",
    "rolling_std_24h",
    "rolling_mean_168h",
    "temperature_c",
    "relative_humidity_pct",
    "temp_x_hour",
    "HDD",
    "CDD",
    "temp_x_humidity",
    "wind_speed",
]

ANOMALY_FEATURE_COLS = [
    "campus_load_kw",
    "load_lag_1h",
    "load_lag_24h",
    "load_lag_168h",
    "rolling_mean_24h",
    "rolling_std_24h",
    "load_residual_24h",
    "load_zscore_24h",
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "is_break",
    "temperature_c",
    "gu_share",
    "science_share",
    "engineering_share",
]
TELEMETRY_LOOP_ENABLED = os.getenv("TELEMETRY_LOOP_ENABLED", "").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
MQTT_ENABLED = os.getenv("TELEMETRY_MQTT_ENABLED", "1").lower() in {"1", "true", "yes", "on"}
KAFKA_ENABLED = os.getenv("TELEMETRY_KAFKA_ENABLED", "1").lower() in {"1", "true", "yes", "on"}

EMQX_HOST = os.getenv("EMQX_HOST", "localhost")
EMQX_PORT = int(os.getenv("EMQX_PORT", "1883"))
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
KAFKA_CONSUMPTION_TOPIC = os.getenv("TELEMETRY_KAFKA_TOPIC", "raw_consumption")
KAFKA_CAMPUS_TOPIC = os.getenv("TELEMETRY_CAMPUS_TOPIC", "campus.sensors.raw")

BUILDINGS = ("BLD-MAIN", "BLD-SCI", "BLD-ENG")
POLE_SHARES = {"BLD-MAIN": 0.40, "BLD-SCI": 0.35, "BLD-ENG": 0.25}


def telemetry_enabled_for_kind(model_kind: str) -> bool:
    """Return whether the background loop should start for this MODEL_KIND."""
    if os.getenv("TELEMETRY_LOOP_ENABLED", "").lower() in {"0", "false", "no", "off"}:
        return False
    if TELEMETRY_LOOP_ENABLED:
        return True
    # Default: ON for UM6P (OMEGA digital twin), OFF for legacy ASHRAE.
    return model_kind.lower() == "um6p"


# ── Simulator ─────────────────────────────────────────────────────────────────
@dataclass
class CampusTelemetrySimulator:
    """Stateful UM6P campus load + weather generator with lag/rolling features."""

    base_load_kw: float = 220.0
    _history: deque[float] = field(default_factory=lambda: deque(maxlen=168))
    _step: int = 0

    def _lag(self, n: int, default: float) -> float:
        if len(self._history) >= n:
            return self._history[-n]
        return default

    def tick(self, now: datetime | None = None) -> dict[str, Any]:
        ts = now or datetime.now(UTC)
        self._step += 1
        hour_frac = ts.hour + ts.minute / 60.0 + ts.second / 3600.0
        doy = ts.timetuple().tm_yday
        dow = ts.weekday()

        # Diurnal campus load (peak ~14h, trough ~4h).
        diurnal = 1.0 + 0.18 * math.sin(math.pi * (hour_frac - 6.0) / 12.0)
        seasonal = 1.0 + 0.05 * math.sin(2 * math.pi * doy / 365.0)
        noise = random.gauss(0, 2.5)
        load = max(80.0, self.base_load_kw * diurnal * seasonal + noise)
        self._history.append(load)

        lag_1 = self._lag(1, load)
        lag_24 = self._lag(min(24, len(self._history)), load)
        lag_168 = self._lag(min(168, len(self._history)), load)
        recent = list(self._history)[-24:] if self._history else [load]
        roll_mean = sum(recent) / len(recent)
        roll_std = max(1.0, (sum((x - roll_mean) ** 2 for x in recent) / len(recent)) ** 0.5)
        roll_mean_168 = sum(self._history) / len(self._history) if self._history else load

        temp = 14.0 + 10.0 * math.sin(math.pi * (hour_frac - 8.0) / 12.0) + random.gauss(0, 0.4)
        humidity = max(
            20.0, min(90.0, 48.0 + 12.0 * math.sin(math.pi * hour_frac / 12.0) + random.gauss(0, 2))
        )
        wind = max(0.0, 2.5 + random.gauss(0, 0.8))
        hdd = max(0.0, 18.0 - temp)
        cdd = max(0.0, temp - 22.0)

        hour_rad = 2 * math.pi * hour_frac / 24.0
        dow_rad = 2 * math.pi * dow / 7.0
        month_rad = 2 * math.pi * (ts.month - 1) / 12.0
        doy_rad = 2 * math.pi * doy / 365.0

        gu = POLE_SHARES["BLD-MAIN"] + random.gauss(0, 0.01)
        sci = POLE_SHARES["BLD-SCI"] + random.gauss(0, 0.01)
        eng = max(0.0, 1.0 - gu - sci)
        gu, sci, eng = max(0.0, gu), max(0.0, sci), max(0.0, eng)
        total_share = gu + sci + eng or 1.0
        gu, sci, eng = gu / total_share, sci / total_share, eng / total_share

        residual = load - roll_mean
        zscore = residual / roll_std

        forecast_features = {
            "hour_sin": math.sin(hour_rad),
            "hour_cos": math.cos(hour_rad),
            "dow_sin": math.sin(dow_rad),
            "dow_cos": math.cos(dow_rad),
            "month_sin": math.sin(month_rad),
            "month_cos": math.cos(month_rad),
            "doy_sin": math.sin(doy_rad),
            "doy_cos": math.cos(doy_rad),
            "is_weekend": 1 if dow >= 5 else 0,
            "is_break": 0,
            "load_lag_1h": round(lag_1, 4),
            "load_lag_24h": round(lag_24, 4),
            "load_lag_168h": round(lag_168, 4),
            "rolling_mean_24h": round(roll_mean, 4),
            "rolling_std_24h": round(roll_std, 4),
            "rolling_mean_168h": round(roll_mean_168, 4),
            "temperature_c": round(temp, 2),
            "relative_humidity_pct": round(humidity, 2),
            "temp_x_hour": round(temp * math.sin(hour_rad), 4),
            "HDD": round(hdd, 4),
            "CDD": round(cdd, 4),
            "temp_x_humidity": round(temp * humidity, 4),
            "wind_speed": round(wind, 2),
        }

        anomaly_features = {
            "campus_load_kw": round(load, 4),
            "load_lag_1h": round(lag_1, 4),
            "load_lag_24h": round(lag_24, 4),
            "load_lag_168h": round(lag_168, 4),
            "rolling_mean_24h": round(roll_mean, 4),
            "rolling_std_24h": round(roll_std, 4),
            "load_residual_24h": round(residual, 4),
            "load_zscore_24h": round(zscore, 4),
            "hour_sin": forecast_features["hour_sin"],
            "hour_cos": forecast_features["hour_cos"],
            "dow_sin": forecast_features["dow_sin"],
            "is_break": 0,
            "temperature_c": round(temp, 2),
            "gu_share": round(gu, 4),
            "science_share": round(sci, 4),
            "engineering_share": round(eng, 4),
        }

        mqtt_readings = []
        for bld in BUILDINGS:
            share = {"BLD-MAIN": gu, "BLD-SCI": sci, "BLD-ENG": eng}[bld]
            mqtt_readings.append(
                {
                    "topic": f"campus/{bld}/F1/R101/sensor",
                    "payload": {
                        "device_id": f"dev-{bld.lower()}-power",
                        "event_ts": ts.isoformat().replace("+00:00", "Z"),
                        "building_id": bld,
                        "floor_id": "F1",
                        "room_id": "R101",
                        "sensor_type": "power_kwh",
                        "value": round(load * share / 1000.0, 4),
                        "unit": "kWh",
                        "temperature_c": round(temp + random.gauss(0, 0.5), 2),
                        "humidity_pct": round(humidity + random.gauss(0, 1), 1),
                        "source": "telemetry_loop",
                    },
                }
            )

        kafka_event = {
            "building_id": 1,
            "meter": 0,
            "timestamp": ts.isoformat(),
            "meter_reading": round(load, 4),
            "campus_load_kw": round(load, 4),
            "temperature_c": round(temp, 2),
            "relative_humidity_pct": round(humidity, 2),
            "ingestion_ts": ts.isoformat(),
            "source_id": "omega_telemetry_loop",
            "schema_version": "1.0",
        }

        return {
            "ts": ts.isoformat(),
            "campus_load_kw": round(load, 4),
            "forecast_features": forecast_features,
            "anomaly_features": anomaly_features,
            "mqtt_readings": mqtt_readings,
            "kafka_event": kafka_event,
        }


# ── Notebook timeline replay (same features as UM6P_Benguerir notebook) ───────
@dataclass
class NotebookTimelineReplayer:
    """Replay rows exported from the UM6P notebook / train_um6p pipeline."""

    forecast_path: Path = TELEMETRY_FORECAST_PARQUET
    anomaly_path: Path = TELEMETRY_ANOMALY_PARQUET
    _idx: int = 0
    _forecast: Any = field(default=None, repr=False)
    _anomaly: Any = field(default=None, repr=False)

    def __post_init__(self) -> None:
        import pandas as pd  # noqa: PLC0415

        if not self.forecast_path.exists():
            raise FileNotFoundError(f"Forecast parquet missing: {self.forecast_path}")
        if not self.anomaly_path.exists():
            raise FileNotFoundError(f"Anomaly parquet missing: {self.anomaly_path}")
        self._forecast = pd.read_parquet(self.forecast_path)
        self._anomaly = pd.read_parquet(self.anomaly_path)
        logger.info(
            "Notebook replay: {} forecast rows, {} anomaly rows ({})",
            len(self._forecast),
            len(self._anomaly),
            self.forecast_path.name,
        )

    def tick(self, now: datetime | None = None) -> dict[str, Any]:
        row_f = self._forecast.iloc[self._idx]
        row_a = self._anomaly.iloc[self._idx % len(self._anomaly)]
        self._idx = (self._idx + 1) % len(self._forecast)

        ts_raw = row_f.get("event_ts", now or datetime.now(UTC))
        if hasattr(ts_raw, "isoformat"):
            ts = ts_raw.isoformat()
        else:
            ts = str(ts_raw)

        load = float(row_f["campus_load_kw"])
        forecast_features = {col: float(row_f[col]) for col in FORECAST_FEATURE_COLS}
        forecast_features["is_weekend"] = int(round(float(row_f["is_weekend"])))
        forecast_features["is_break"] = int(round(float(row_f["is_break"])))

        anomaly_features = {col: float(row_a[col]) for col in ANOMALY_FEATURE_COLS}
        anomaly_features["is_break"] = int(round(float(row_a["is_break"])))

        gu = float(row_a.get("gu_share", 0.4))
        sci = float(row_a.get("science_share", 0.35))
        eng = float(row_a.get("engineering_share", 0.25))
        mqtt_readings = [
            {
                "topic": f"campus/{bld}/F1/R101/sensor",
                "payload": {
                    "device_id": f"dev-{bld.lower()}-power",
                    "event_ts": ts,
                    "building_id": bld,
                    "floor_id": "F1",
                    "room_id": "R101",
                    "sensor_type": "power_kwh",
                    "value": round(load * share / 1000.0, 4),
                    "unit": "kWh",
                    "temperature_c": round(float(row_f["temperature_c"]), 2),
                    "humidity_pct": round(float(row_f.get("relative_humidity_pct", 45)), 1),
                    "source": "notebook_replay",
                },
            }
            for bld, share in (
                ("BLD-MAIN", gu),
                ("BLD-SCI", sci),
                ("BLD-ENG", eng),
            )
        ]

        kafka_event = {
            "building_id": 1,
            "meter": 0,
            "timestamp": ts,
            "meter_reading": round(load, 4),
            "campus_load_kw": round(load, 4),
            "temperature_c": round(float(row_f["temperature_c"]), 2),
            "relative_humidity_pct": round(float(row_f.get("relative_humidity_pct", 45)), 2),
            "ingestion_ts": datetime.now(UTC).isoformat(),
            "source_id": "um6p_notebook_timeline",
            "schema_version": "1.0",
        }

        return {
            "ts": ts,
            "campus_load_kw": round(load, 4),
            "forecast_features": forecast_features,
            "anomaly_features": anomaly_features,
            "mqtt_readings": mqtt_readings,
            "kafka_event": kafka_event,
        }


def create_telemetry_source():
    """Return notebook replay (default) or synthetic simulator."""
    if TELEMETRY_DATA_MODE == "synthetic":
        return CampusTelemetrySimulator()
    try:
        return NotebookTimelineReplayer()
    except FileNotFoundError as exc:
        logger.warning("{} — falling back to synthetic simulator", exc)
        return CampusTelemetrySimulator()


# ── Publishers (best-effort, lazy connect) ────────────────────────────────────
class _MqttPublisher:
    def __init__(self) -> None:
        self._client = None
        self._connected = False

    def connect(self) -> bool:
        if not MQTT_ENABLED:
            return False
        try:
            import paho.mqtt.client as mqtt  # noqa: PLC0415

            self._client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id="omega-telemetry-loop",
                protocol=mqtt.MQTTv5,
            )
            self._client.connect(EMQX_HOST, EMQX_PORT, keepalive=60)
            self._client.loop_start()
            self._connected = True
            logger.info("Telemetry MQTT connected {}:{}", EMQX_HOST, EMQX_PORT)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Telemetry MQTT unavailable ({}:{}): {}", EMQX_HOST, EMQX_PORT, exc)
            return False

    def publish_batch(self, readings: list[dict[str, Any]]) -> int:
        if not self._connected or self._client is None:
            return 0
        sent = 0
        for item in readings:
            try:
                payload = json.dumps(item["payload"], default=str)
                self._client.publish(item["topic"], payload, qos=1)
                sent += 1
            except Exception as exc:  # noqa: BLE001
                logger.debug("MQTT publish skip: {}", exc)
        return sent

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:  # noqa: BLE001
                pass
            self._client = None
        self._connected = False


class _KafkaPublisher:
    def __init__(self) -> None:
        self._producer = None

    def connect(self) -> bool:
        if not KAFKA_ENABLED:
            return False
        try:
            from kafka import KafkaProducer  # noqa: PLC0415
            from kafka.errors import KafkaConnectionError  # noqa: PLC0415

            for attempt in range(1, 4):
                try:
                    self._producer = KafkaProducer(
                        bootstrap_servers=KAFKA_BOOTSTRAP,
                        value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
                        acks=1,
                        retries=2,
                        linger_ms=5,
                    )
                    logger.info("Telemetry Kafka connected {}", KAFKA_BOOTSTRAP)
                    return True
                except KafkaConnectionError:
                    if attempt < 3:
                        import time  # noqa: PLC0415

                        time.sleep(2)
            return False
        except Exception as exc:  # noqa: BLE001
            logger.warning("Telemetry Kafka unavailable ({}): {}", KAFKA_BOOTSTRAP, exc)
            return False

    def publish(self, event: dict[str, Any]) -> bool:
        if self._producer is None:
            return False
        try:
            self._producer.send(KAFKA_CONSUMPTION_TOPIC, value=event, key=b"campus")
            self._producer.send(KAFKA_CAMPUS_TOPIC, value=event, key=b"campus")
            self._producer.flush(timeout=2)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.debug("Kafka publish skip: {}", exc)
            return False

    def close(self) -> None:
        if self._producer is not None:
            try:
                self._producer.flush(timeout=2)
                self._producer.close(timeout=2)
            except Exception:  # noqa: BLE001
                pass
            self._producer = None


# ── Async loop ────────────────────────────────────────────────────────────────
@dataclass
class TelemetryLoopState:
    running: bool = False
    ticks: int = 0
    predictions: int = 0
    anomalies: int = 0
    mqtt_sent: int = 0
    kafka_sent: int = 0
    last_error: str = ""
    last_tick_ts: str = ""


class TelemetryLoop:
    """Background asyncio task: simulate → publish → infer every N seconds."""

    def __init__(
        self,
        *,
        on_predict: Callable[[dict[str, Any]], None],
        on_anomaly: Callable[[dict[str, Any]], None] | None = None,
        interval_sec: float = TELEMETRY_INTERVAL_SEC,
    ) -> None:
        self.interval_sec = interval_sec
        self.on_predict = on_predict
        self.on_anomaly = on_anomaly
        self.simulator = create_telemetry_source()
        self.mqtt = _MqttPublisher()
        self.kafka = _KafkaPublisher()
        self.state = TelemetryLoopState()
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def start(self) -> None:
        if self._task is not None:
            return
        self._stop.clear()
        await asyncio.to_thread(self.mqtt.connect)
        await asyncio.to_thread(self.kafka.connect)
        self.state.running = True
        self._task = asyncio.create_task(self._run(), name="omega-telemetry-loop")
        logger.info(
            "Telemetry loop started mode={} interval={}s mqtt={} kafka={}",
            TELEMETRY_DATA_MODE,
            self.interval_sec,
            self.mqtt._connected,
            self.kafka._producer is not None,
        )

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        await asyncio.to_thread(self.mqtt.close)
        await asyncio.to_thread(self.kafka.close)
        self.state.running = False
        logger.info("Telemetry loop stopped ticks={}", self.state.ticks)

    async def _run(self) -> None:
        while not self._stop.is_set():
            try:
                batch = await asyncio.to_thread(self.simulator.tick)
                self.state.ticks += 1
                self.state.last_tick_ts = batch["ts"]

                mqtt_n = await asyncio.to_thread(self.mqtt.publish_batch, batch["mqtt_readings"])
                self.state.mqtt_sent += mqtt_n

                if await asyncio.to_thread(self.kafka.publish, batch["kafka_event"]):
                    self.state.kafka_sent += 1

                # Pipeline V2: materialize latest features into the online cache
                # so /predict/online can serve without an explicit feature POST.
                try:
                    from online_features import STORE  # noqa: PLC0415

                    STORE.upsert(
                        batch["forecast_features"],
                        anomaly_features=batch.get("anomaly_features"),
                        source="telemetry",
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Online feature upsert skipped: {}", exc)

                await asyncio.to_thread(self.on_predict, batch["forecast_features"])
                self.state.predictions += 1

                if self.on_anomaly is not None:
                    await asyncio.to_thread(self.on_anomaly, batch["anomaly_features"])
                    self.state.anomalies += 1

            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                self.state.last_error = str(exc)
                logger.warning("Telemetry tick error: {}", exc)

            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self.interval_sec)
                break
            except TimeoutError:
                continue
