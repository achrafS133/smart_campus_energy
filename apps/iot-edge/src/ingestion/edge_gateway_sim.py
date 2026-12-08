from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import logging
import math
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt

from src.monitoring.structured_logger import get_logger

from src.config.campus_um6p import (
    ASHRAE_PATTERN_END,
    ASHRAE_PATTERN_START,
    BUILDING_NAMES,
    CAMPUS_NAME,
    DEMO_MAX_STEPS,
    DEMO_START_DATE,
)
from src.config.repo_paths import (
    ashrae_building_metadata_path,
    ashrae_leak_path,
    ashrae_weather_path,
    benguerir_weather_path,
)

logger = get_logger(__name__)

MQTT_HOST = os.getenv("EMQX_HOST", "localhost")
MQTT_PORT = int(os.getenv("EMQX_PORT", "1883"))
HMAC_SECRET = os.getenv("EDGE_HMAC_SECRET", "default-dev-secret").encode()

SENSOR_TYPES = ["power_kwh", "temperature_c", "humidity_pct", "co2_ppm", "voc_ppm", "lux", "flow_m3h"]
# Sensor types emitted in ASHRAE replay mode. power_kwh is driven by REAL meter
# readings; temperature_c can be backed by REAL ASHRAE weather; the rest are
# derived deterministically from the real signals so the feed stays coherent.
REPLAY_SENSOR_TYPES = ["power_kwh", "temperature_c", "humidity_pct", "co2_ppm"]
UNITS = {"power_kwh": "kwh", "temperature_c": "celsius", "humidity_pct": "percent", "co2_ppm": "ppm", "voc_ppm": "ppm", "lux": "lux", "flow_m3h": "m3h"}
VALUE_RANGES = {
    "power_kwh": (0.1, 50.0),
    "temperature_c": (15.0, 35.0),
    "humidity_pct": (20.0, 80.0),
    "co2_ppm": (300.0, 2000.0),
    "voc_ppm": (0.0, 500.0),
    "lux": (0.0, 5000.0),
    "flow_m3h": (0.0, 100.0),
}

BUILDINGS = ["BLD-MAIN", "BLD-SCI", "BLD-ENG"]
FLOORS_BY_BUILDING = {"BLD-MAIN": ["F1", "F2", "F3"], "BLD-SCI": ["F1", "F2", "F3"], "BLD-ENG": ["F1", "F2"]}
ROOMS_BY_FLOOR = {"F1": ["R101", "R102", "R103"], "F2": ["R201", "R202", "R205"], "F3": ["R301", "R302"]}

# ASHRAE GEPIII "leak" dataset (real hourly metered consumption, 2016-2018).
# meter == 0 is electricity. Used as a stand-in when live campus smart meters
# (e.g. UM6P) are unavailable.


def _resolve_path(candidates: list[str | Path | None]) -> Path | None:
    for c in candidates:
        if not c:
            continue
        p = Path(c)
        if p.exists():
            return p
    return None


def _ashrae_leak_candidates() -> list[Path | None]:
    p = ashrae_leak_path()
    return [p] if p else []


def _ashrae_meta_candidates() -> list[Path | None]:
    p = ashrae_building_metadata_path()
    return [p] if p else []


def _ashrae_weather_candidates() -> list[Path | None]:
    p = ashrae_weather_path()
    return [p] if p else []


def enumerate_rooms() -> list[tuple[str, str, str]]:
    """Full (building, floor, room) topology of the simulated campus."""
    rooms: list[tuple[str, str, str]] = []
    for building in BUILDINGS:
        for floor in FLOORS_BY_BUILDING[building]:
            for room in ROOMS_BY_FLOOR.get(floor, []):
                rooms.append((building, floor, room))
    return rooms


class AshraeReplaySource:
    """Loads real ASHRAE meter data and exposes an aligned, time-ordered view.

    Each campus room is mapped 1:1 to a distinct ASHRAE building. Every
    building's hourly electricity series is reindexed onto a single shared
    hourly timeline (so all rooms advance together, preserving the global event
    order that the Spark watermark/dedup logic relies on) and scaled to a
    plausible room-level kW range. Optionally, real ASHRAE weather temperature
    is attached per room via the building -> site mapping.
    """

    def __init__(
        self,
        rooms: list[tuple[str, str, str]],
        max_steps: int = 2000,
        start_date: str | None = None,
        leak_path: str | None = None,
        use_real_weather: bool = True,
    ) -> None:
        import numpy as np
        import pandas as pd

        self.rooms = rooms
        self.max_steps = max_steps

        resolved = Path(leak_path) if leak_path else _resolve_path(_ashrae_leak_candidates())
        if resolved is None or not resolved.exists():
            raise FileNotFoundError(
                "ASHRAE leak.feather not found. Set ASHRAE_LEAK_PATH or place leak.feather alongside the project."
            )
        self.leak_path = resolved
        logger.info("loading_ashrae_leak", path=str(self.leak_path))
        leak = pd.read_feather(str(self.leak_path))

        elec = leak[leak["meter"] == 0.0]
        if len(elec) == 0:
            elec = leak
        elec = elec.dropna(subset=["meter_reading", "timestamp"])
        elec = elec[elec["meter_reading"] >= 0.0]
        elec = elec.copy()
        elec["timestamp"] = pd.to_datetime(elec["timestamp"])

        # Display timeline (digital-twin labels, e.g. 2024-2025 academic year).
        display_start = pd.to_datetime(start_date) if start_date else elec["timestamp"].min()
        self.timeline = pd.date_range(start=display_start, periods=max_steps, freq="h")

        # ASHRAE pattern pool — full 2016-2018 hourly history, cycled when steps exceed span.
        pattern_start = pd.to_datetime(ASHRAE_PATTERN_START)
        pattern_end = pd.to_datetime(ASHRAE_PATTERN_END) + pd.Timedelta(hours=23)
        pattern_timeline = pd.date_range(start=pattern_start, end=pattern_end, freq="h")

        # Pick the buildings with the richest, most variable history (one/room).
        stats = (
            elec.groupby("building_id")["meter_reading"]
            .agg(["count", "std"])
            .query("count > 1000 and std > 0")
            .sort_values("count", ascending=False)
        )
        if len(stats) < len(rooms):
            stats = (
                elec.groupby("building_id")["meter_reading"]
                .agg(["count", "std"])
                .sort_values("count", ascending=False)
            )
        chosen = list(stats.index[: len(rooms)])
        if len(chosen) < len(rooms):
            raise ValueError(f"Not enough ASHRAE buildings ({len(chosen)}) for {len(rooms)} rooms.")
        self.building_for_room = {room: int(b) for room, b in zip(rooms, chosen)}
        logger.info("ashrae_buildings_selected", count=len(chosen), buildings=[int(b) for b in chosen])

        # Build aligned, scaled power matrix: shape [n_rooms, max_steps].
        self.power = np.zeros((len(rooms), max_steps), dtype=np.float32)
        grouped = {bid: g.sort_values("timestamp").drop_duplicates("timestamp") for bid, g in elec.groupby("building_id") if bid in chosen}
        for r_idx, room in enumerate(rooms):
            bid = self.building_for_room[room]
            g = grouped[bid].set_index("timestamp")["meter_reading"]
            hourly = g.resample("h").mean().dropna()
            if hourly.empty:
                hourly = g.resample("h").mean().fillna(0.0)
            pattern = hourly.reindex(pattern_timeline).ffill().bfill()
            pattern_values = pattern.to_numpy(dtype=np.float64)
            if np.isnan(pattern_values).all():
                pattern_values = hourly.to_numpy(dtype=np.float64)
            if pattern_values.size == 0:
                pattern_values = np.array([0.0])
            positive = pattern_values[pattern_values > 0]
            median = float(np.median(positive)) if positive.size else 1.0
            scale = (10.0 / median) if median > 0 else 1.0
            scaled = np.clip(pattern_values * scale, 0.0, None)
            indices = np.arange(max_steps) % scaled.size
            self.power[r_idx] = scaled[indices].astype(np.float32)

        # Optional: real ASHRAE weather temperature per room (building -> site).
        self.temperature: Any = None
        if use_real_weather:
            self.temperature = self._load_real_weather(chosen, np, pd)

        self.np = np

    def _load_real_weather(self, chosen: list[int], np: Any, pd: Any) -> Any:
        benguerir = self._load_benguerir_weather(np, pd)
        if benguerir is not None:
            return benguerir

        meta_path = _resolve_path(_ashrae_meta_candidates())
        weather_path = _resolve_path(_ashrae_weather_candidates())
        if meta_path is None or weather_path is None:
            logger.info("ashrae_weather_unavailable_deriving_temperature")
            return None
        try:
            meta = pd.read_csv(meta_path, usecols=["site_id", "building_id"])
            site_for_building = dict(zip(meta["building_id"], meta["site_id"]))
            weather = pd.read_csv(weather_path, usecols=["site_id", "timestamp", "air_temperature"])
            weather["timestamp"] = pd.to_datetime(weather["timestamp"])

            temp = np.full((len(self.rooms), self.max_steps), np.nan, dtype=np.float32)
            site_series: dict[int, Any] = {}
            for r_idx, room in enumerate(self.rooms):
                bid = self.building_for_room[room]
                site = site_for_building.get(bid)
                if site is None:
                    continue
                if site not in site_series:
                    w = (
                        weather[weather["site_id"] == site]
                        .sort_values("timestamp")
                        .drop_duplicates("timestamp")
                        .set_index("timestamp")["air_temperature"]
                    )
                    site_series[site] = w.reindex(self.timeline).ffill().bfill()
                temp[r_idx] = site_series[site].to_numpy(dtype=np.float32)
            if np.isnan(temp).all():
                logger.info("ashrae_weather_empty_deriving_temperature")
                return None
            logger.info("ashrae_real_weather_loaded", sites=len(site_series))
            return temp
        except Exception as e:  # noqa: BLE001
            logger.warning("ashrae_weather_load_failed", error=str(e))
            return None

    def _load_benguerir_weather(self, np: Any, pd: Any) -> Any:
        """Campus-wide hourly temperature from Open-Meteo Benguerir CSV."""
        weather_path = benguerir_weather_path() or _resolve_path([os.getenv("BENGUERIR_WEATHER_PATH", "")])
        if weather_path is None:
            return None
        try:
            weather = pd.read_csv(
                weather_path,
                usecols=["timestamp", "air_temperature"],
            )
            weather["timestamp"] = pd.to_datetime(weather["timestamp"], utc=True)
            series = (
                weather.sort_values("timestamp")
                .drop_duplicates("timestamp")
                .set_index("timestamp")["air_temperature"]
            )
            aligned = series.reindex(self.timeline).ffill().bfill()
            temp = np.tile(aligned.to_numpy(dtype=np.float32), (len(self.rooms), 1))
            logger.info(
                "benguerir_weather_loaded",
                campus=CAMPUS_NAME,
                path=str(weather_path),
                rows=len(weather),
            )
            return temp
        except Exception as e:  # noqa: BLE001
            logger.warning("benguerir_weather_load_failed", error=str(e))
            return None

    def timestamp_at(self, step: int) -> datetime:
        return self.timeline[step].to_pydatetime().replace(tzinfo=timezone.utc)

    def power_at(self, room_idx: int, step: int) -> float:
        val = float(self.power[room_idx, step])
        if self.np.isnan(val):
            return 0.0
        return val

    def temperature_at(self, room_idx: int, step: int) -> float | None:
        if self.temperature is None:
            return None
        val = float(self.temperature[room_idx, step])
        if self.np.isnan(val):
            return None
        return val


class EdgeGatewaySimulator:
    def __init__(
        self,
        mqtt_host: str = MQTT_HOST,
        mqtt_port: int = MQTT_PORT,
        hmac_secret: bytes = HMAC_SECRET,
        interval_seconds: float = 5.0,
        num_sensors_per_room: int = 4,
        mode: str = "ashrae",
        max_steps: int = 2000,
        start_date: str | None = None,
        leak_path: str | None = None,
        use_real_weather: bool = True,
        dry_run: bool = False,
    ) -> None:
        self.interval = interval_seconds
        self.num_sensors = num_sensors_per_room
        self.hmac_secret = hmac_secret
        self.mode = mode
        self.dry_run = dry_run
        self.running = True
        self.messages_published = 0

        self.client = None
        if not dry_run:
            self.client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id="edge-gateway-sim-01",
                protocol=mqtt.MQTTv5,
            )
            self.client.on_connect = self._on_connect

        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port

        self.devices: list[dict[str, str]] = []
        self.source: AshraeReplaySource | None = None

        if self.mode == "ashrae":
            rooms = enumerate_rooms()
            self.source = AshraeReplaySource(
                rooms=rooms,
                max_steps=max_steps,
                start_date=start_date,
                leak_path=leak_path,
                use_real_weather=use_real_weather,
            )
            self._build_replay_registry(rooms)
        else:
            self._build_device_registry()

    # ------------------------------------------------------------------ #
    # Device registries
    # ------------------------------------------------------------------ #
    def _build_device_registry(self) -> None:
        device_idx = 0
        for building in BUILDINGS:
            for floor in FLOORS_BY_BUILDING[building]:
                for room in ROOMS_BY_FLOOR.get(floor, []):
                    for sensor_type in random.sample(SENSOR_TYPES, min(self.num_sensors, len(SENSOR_TYPES))):
                        prefix = building[4:7].lower()
                        self.devices.append({
                            "device_id": f"dev-{prefix}-{device_idx:04d}",
                            "building_id": building,
                            "floor_id": floor,
                            "room_id": room,
                            "sensor_type": sensor_type,
                        })
                        device_idx += 1

    def _build_replay_registry(self, rooms: list[tuple[str, str, str]]) -> None:
        """One stable device per (room, sensor_type), with the room index kept
        so we can look up its real ASHRAE series quickly during replay."""
        for room_idx, (building, floor, room) in enumerate(rooms):
            prefix = building[4:7].lower()
            for sensor_type in REPLAY_SENSOR_TYPES:
                self.devices.append({
                    "device_id": f"dev-{prefix}-{room.lower()}-{sensor_type}",
                    "building_id": building,
                    "floor_id": floor,
                    "room_id": room,
                    "sensor_type": sensor_type,
                    "room_idx": str(room_idx),
                })

    # ------------------------------------------------------------------ #
    # MQTT
    # ------------------------------------------------------------------ #
    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, rc: Any, properties: Any = None) -> None:
        if rc == 0:
            logger.info("sim_mqtt_connected", host=self.mqtt_host)
        else:
            logger.error("sim_mqtt_connect_failed", rc=rc)

    def _compute_hmac(self, fields: dict[str, Any]) -> str:
        canonical = "|".join(f"{k}={v}" for k, v in sorted(fields.items()))
        return hmac.new(self.hmac_secret, canonical.encode(), hashlib.sha256).hexdigest()

    def _publish(self, topic: str, payload: dict[str, Any]) -> None:
        if self.dry_run or self.client is None:
            return
        self.client.publish(topic, json.dumps(payload), qos=1)

    # ------------------------------------------------------------------ #
    # Reading generation
    # ------------------------------------------------------------------ #
    def _generate_sensor_reading(self, device: dict[str, str]) -> dict[str, Any]:
        sensor_type = device["sensor_type"]
        lo, hi = VALUE_RANGES[sensor_type]
        value = round(random.uniform(lo, hi), 2)
        return self._wrap_sensor_fields(device, value, datetime.now(timezone.utc))

    def _generate_replay_sensor_reading(self, device: dict[str, str], step: int, event_ts: datetime) -> dict[str, Any]:
        assert self.source is not None
        room_idx = int(device["room_idx"])
        sensor_type = device["sensor_type"]
        hour = event_ts.hour

        power = self.source.power_at(room_idx, step)
        occupancy = max(0, min(60, int(power * 2.0 + random.gauss(0, 2))))

        if sensor_type == "power_kwh":
            value = round(power, 3)
        elif sensor_type == "temperature_c":
            real_temp = self.source.temperature_at(room_idx, step)
            if real_temp is not None:
                # Indoor temperature tracks outdoor with HVAC damping + offset.
                value = round(20.0 + 0.25 * (real_temp - 20.0) + random.gauss(0, 0.3), 2)
            else:
                value = round(20.0 + 4.0 * math.sin(math.pi * hour / 12.0) + random.gauss(0, 0.5), 2)
        elif sensor_type == "co2_ppm":
            value = round(max(400.0, min(2500.0, 400.0 + occupancy * 15.0 + random.gauss(0, 30))), 1)
        elif sensor_type == "humidity_pct":
            value = round(max(20.0, min(80.0, 45.0 + 10.0 * math.sin(math.pi * hour / 12.0) + random.gauss(0, 2))), 1)
        else:
            lo, hi = VALUE_RANGES.get(sensor_type, (0.0, 1.0))
            value = round(random.uniform(lo, hi), 2)

        return self._wrap_sensor_fields(device, value, event_ts)

    def _wrap_sensor_fields(self, device: dict[str, str], value: float, event_ts: datetime) -> dict[str, Any]:
        sensor_type = device["sensor_type"]
        fields = {
            "device_id": device["device_id"],
            "event_ts": event_ts.isoformat().replace("+00:00", "Z"),
            "building_id": device["building_id"],
            "floor_id": device["floor_id"],
            "room_id": device["room_id"],
            "sensor_type": sensor_type,
            "value": value,
            "unit": UNITS[sensor_type],
            "firmware_version": "1.2.0",
        }
        fields["hmac_signature"] = self._compute_hmac(fields)
        return fields

    def _generate_occupancy_reading(
        self,
        building: str,
        floor: str,
        room: str,
        event_ts: datetime | None = None,
        person_count: int | None = None,
    ) -> dict[str, Any]:
        ts = event_ts or datetime.now(timezone.utc)
        count = person_count if person_count is not None else random.randint(0, 40)
        fields = {
            "camera_id": f"cam-{building[4:7].lower()}-{room[1:]}",
            "event_ts": ts.isoformat().replace("+00:00", "Z"),
            "building_id": building,
            "floor_id": floor,
            "room_id": room,
            "person_count": count,
            "detection_confidence_avg": round(random.uniform(0.6, 0.98), 3),
            "tracker_id": "bytetrack",
            "frame_dropped_pct": round(random.uniform(0, 5), 1),
        }
        fields["hmac_signature"] = self._compute_hmac(fields)
        return fields

    # ------------------------------------------------------------------ #
    # Run loops
    # ------------------------------------------------------------------ #
    def start(self) -> None:
        if not self.dry_run and self.client is not None:
            self.client.connect(self.mqtt_host, self.mqtt_port, keepalive=60)
            self.client.loop_start()

        if self.mode == "ashrae":
            self._run_ashrae_replay()
        else:
            self._run_random()

    def _run_random(self) -> None:
        logger.info("sim_started", mode="random", devices=len(self.devices), interval=self.interval)
        try:
            while self.running:
                for device in self.devices:
                    reading = self._generate_sensor_reading(device)
                    topic = f"campus/{device['building_id']}/{device['floor_id']}/{device['room_id']}/sensor"
                    self._publish(topic, reading)
                    self.messages_published += 1

                for building in BUILDINGS:
                    for floor in FLOORS_BY_BUILDING[building]:
                        for room in ROOMS_BY_FLOOR.get(floor, []):
                            occ = self._generate_occupancy_reading(building, floor, room)
                            topic = f"campus/{building}/{floor}/{room}/occupancy"
                            self._publish(topic, occ)
                            self.messages_published += 1

                logger.info("sim_batch_published", total=self.messages_published)
                time.sleep(self.interval)
        except KeyboardInterrupt:
            self.stop()

    def _run_ashrae_replay(self) -> None:
        assert self.source is not None
        rooms = enumerate_rooms()
        logger.info(
            "sim_started",
            campus=CAMPUS_NAME,
            mode="ashrae",
            devices=len(self.devices),
            rooms=len(rooms),
            steps=self.source.max_steps,
            interval=self.interval,
            real_weather=self.source.temperature is not None,
            dry_run=self.dry_run,
        )
        try:
            for step in range(self.source.max_steps):
                if not self.running:
                    break
                event_ts = self.source.timestamp_at(step)

                # Emit all rooms for this timestamp first (global time order),
                # so the downstream event-time watermark advances monotonically.
                for device in self.devices:
                    reading = self._generate_replay_sensor_reading(device, step, event_ts)
                    topic = f"campus/{device['building_id']}/{device['floor_id']}/{device['room_id']}/sensor"
                    self._publish(topic, reading)
                    self.messages_published += 1

                for room_idx, (building, floor, room) in enumerate(rooms):
                    power = self.source.power_at(room_idx, step)
                    person_count = max(0, min(60, int(power * 2.0 + random.gauss(0, 2))))
                    occ = self._generate_occupancy_reading(building, floor, room, event_ts, person_count)
                    topic = f"campus/{building}/{floor}/{room}/occupancy"
                    self._publish(topic, occ)
                    self.messages_published += 1

                if step % 24 == 0:
                    logger.info("sim_replay_progress", step=step, event_ts=event_ts.isoformat(), total=self.messages_published)
                if self.interval > 0:
                    time.sleep(self.interval)
            logger.info("sim_replay_complete", total=self.messages_published)
        except KeyboardInterrupt:
            self.stop()

    def stop(self) -> None:
        logger.info("sim_stopping", messages_published=self.messages_published)
        self.running = False
        if self.client is not None:
            self.client.loop_stop()
            self.client.disconnect()

    # ------------------------------------------------------------------ #
    # Offline preview (no broker required)
    # ------------------------------------------------------------------ #
    def preview(self, steps: int = 2, max_messages: int = 6) -> list[dict[str, Any]]:
        """Generate the first few replay messages without publishing.

        Useful to validate the schema/values offline (no MQTT broker)."""
        assert self.mode == "ashrae" and self.source is not None
        rooms = enumerate_rooms()
        out: list[dict[str, Any]] = []
        for step in range(min(steps, self.source.max_steps)):
            event_ts = self.source.timestamp_at(step)
            for device in self.devices:
                out.append(self._generate_replay_sensor_reading(device, step, event_ts))
                if len(out) >= max_messages:
                    return out
        return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Edge Gateway Simulator (ASHRAE replay)")
    parser.add_argument("--mode", choices=["ashrae", "random"], default=os.getenv("SIM_MODE", "ashrae"))
    parser.add_argument("--interval", type=float, default=float(os.getenv("SIM_INTERVAL", "1.0")), help="Seconds between time steps (time compression). 0 = as fast as possible.")
    parser.add_argument("--sensors-per-room", type=int, default=4, help="(random mode only)")
    parser.add_argument("--max-steps", type=int, default=int(os.getenv("SIM_MAX_STEPS", str(DEMO_MAX_STEPS))), help="Number of hourly steps to replay (ashrae mode).")
    parser.add_argument("--start-date", default=os.getenv("SIM_START_DATE", DEMO_START_DATE), help="Replay start timestamp, e.g. 2017-03-15 (ashrae mode).")
    parser.add_argument("--leak-path", default=os.getenv("ASHRAE_LEAK_PATH"), help="Path to leak.feather (ashrae mode).")
    parser.add_argument("--no-real-weather", action="store_true", help="Derive temperature instead of using real ASHRAE weather.")
    parser.add_argument("--dry-run", action="store_true", help="Build the feed and print a preview without connecting to MQTT.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    sim = EdgeGatewaySimulator(
        interval_seconds=args.interval,
        num_sensors_per_room=args.sensors_per_room,
        mode=args.mode,
        max_steps=args.max_steps,
        start_date=args.start_date,
        leak_path=args.leak_path,
        use_real_weather=not args.no_real_weather,
        dry_run=args.dry_run,
    )

    if args.dry_run and args.mode == "ashrae":
        preview = sim.preview(steps=2, max_messages=8)
        print(json.dumps(preview, indent=2))
        logger.info("dry_run_preview_generated", messages=len(preview))
        return

    sim.start()


if __name__ == "__main__":
    main()
