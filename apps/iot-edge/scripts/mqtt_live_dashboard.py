#!/usr/bin/env python3
"""Live dashboard server: MQTT (TCP) -> state store -> SSE/API -> browser."""

from __future__ import annotations

import json
import queue
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.campus_um6p import BUILDING_NAMES, CAMPUS_NAME  # noqa: E402

DASHBOARD_DIR = ROOT / "infra" / ".mqtt-test"
HOST = "127.0.0.1"
PORT = 8888
MQTT_HOST = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "campus/#"

BUILDING_SHORT = {
    "BLD-MAIN": "GU Central",
    "BLD-SCI": "School of Science",
    "BLD-ENG": "School of Engineering",
}


@dataclass
class DashboardState:
    total_messages: int = 0
    power_messages: int = 0
    last_event_ts: str | None = None
    campus_load_kw: float = 0.0
    room_power: dict[str, float] = field(default_factory=dict)
    building_power: dict[str, float] = field(default_factory=dict)
    timeline: deque = field(default_factory=lambda: deque(maxlen=60))
    recent: deque = field(default_factory=lambda: deque(maxlen=12))
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def ingest(self, topic: str, payload: dict) -> None:
        with self._lock:
            self.total_messages += 1
            if payload.get("sensor_type") != "power_kwh":
                return
            self.power_messages += 1
            building = payload.get("building_id", "UNKNOWN")
            room = payload.get("room_id", "?")
            value = float(payload.get("value") or 0)
            ts = payload.get("event_ts")
            if ts:
                self.last_event_ts = str(ts)

            key = f"{building}/{room}"
            self.room_power[key] = value
            self.building_power[building] = sum(
                v for k, v in self.room_power.items() if k.startswith(building + "/")
            )
            self.campus_load_kw = round(sum(self.room_power.values()), 2)

            label = str(ts or "")[:16].replace("T", " ")
            if label and (not self.timeline or self.timeline[-1]["ts"] != label):
                self.timeline.append({"ts": label, "kw": self.campus_load_kw})
            elif self.timeline:
                self.timeline[-1]["kw"] = self.campus_load_kw

            self.recent.appendleft({
                "time": str(ts or "")[:19].replace("T", " "),
                "building": BUILDING_SHORT.get(building, building),
                "room": room,
                "kw": round(value, 2),
            })

    def snapshot(self) -> dict:
        with self._lock:
            rooms = [
                {
                    "id": k,
                    "building_id": k.split("/")[0],
                    "building": BUILDING_SHORT.get(k.split("/")[0], k.split("/")[0]),
                    "room": k.split("/")[1] if "/" in k else k,
                    "kw": round(v, 2),
                }
                for k, v in sorted(self.room_power.items())
            ]
            buildings = [
                {
                    "id": bid,
                    "name": BUILDING_SHORT.get(bid, bid),
                    "full_name": BUILDING_NAMES.get(bid, bid),
                    "kw": round(kw, 2),
                }
                for bid, kw in sorted(self.building_power.items(), key=lambda x: -x[1])
            ]
            return {
                "campus": CAMPUS_NAME,
                "total_messages": self.total_messages,
                "power_messages": self.power_messages,
                "last_event_ts": self.last_event_ts,
                "campus_load_kw": self.campus_load_kw,
                "active_rooms": len(self.room_power),
                "timeline": list(self.timeline),
                "rooms": rooms,
                "buildings": buildings,
                "recent": list(self.recent),
            }


STATE = DashboardState()
_subscriber_ready = threading.Event()
_sse_clients: list[queue.Queue[str]] = []
_sse_lock = threading.Lock()


def _broadcast(event: str) -> None:
    with _sse_lock:
        dead: list[queue.Queue[str]] = []
        for q in _sse_clients:
            try:
                q.put_nowait(event)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _sse_clients.remove(q)


def _on_connect(client: mqtt.Client, userdata, flags, reason_code, properties=None) -> None:
    if reason_code == 0 or str(reason_code) == "Success":
        client.subscribe(MQTT_TOPIC, qos=1)
        print(f"[mqtt] connected -> subscribed {MQTT_TOPIC}")
        _subscriber_ready.set()
    else:
        print(f"[mqtt] connect failed: {reason_code}")


def _on_message(client: mqtt.Client, userdata, msg: mqtt.MQTTMessage) -> None:
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except json.JSONDecodeError:
        return
    STATE.ingest(msg.topic, payload)
    _broadcast(json.dumps({"type": "update", "data": STATE.snapshot()}))


def _mqtt_loop() -> None:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="dashboard-bridge",
    )
    client.on_connect = _on_connect
    client.on_message = _on_message
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, 60)
            client.loop_forever()
        except Exception as exc:  # noqa: BLE001
            print(f"[mqtt] retry in 3s ({exc})")
            _subscriber_ready.clear()
            time.sleep(3)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DASHBOARD_DIR), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        path = args[0] if args else ""
        if "/events" not in str(path) and "/api/state" not in str(path):
            super().log_message(fmt, *args)

    def _json(self, payload: dict, code: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/dashboard"):
            self.send_response(302)
            self.send_header("Location", "/dashboard.html")
            self.end_headers()
            return

        if self.path == "/api/state":
            snap = STATE.snapshot()
            snap["mqtt_ready"] = _subscriber_ready.is_set()
            self._json(snap)
            return

        if self.path == "/health":
            self._json({
                "mqtt_ready": _subscriber_ready.is_set(),
                "total_messages": STATE.total_messages,
                "active_rooms": len(STATE.room_power),
            })
            return

        if self.path == "/events":
            client_q: queue.Queue[str] = queue.Queue(maxsize=200)
            with _sse_lock:
                _sse_clients.append(client_q)

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            init = json.dumps({"type": "snapshot", "data": STATE.snapshot()})
            self.wfile.write(f"data: {init}\n\n".encode("utf-8"))
            self.wfile.flush()

            try:
                while True:
                    try:
                        item = client_q.get(timeout=15)
                        self.wfile.write(f"data: {item}\n\n".encode("utf-8"))
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                with _sse_lock:
                    if client_q in _sse_clients:
                        _sse_clients.remove(client_q)
            return

        return super().do_GET()


def main() -> None:
    threading.Thread(target=_mqtt_loop, daemon=True).start()
    print(f"[http] dashboard -> http://{HOST}:{PORT}/dashboard.html")
    print(f"[http] state API -> http://{HOST}:{PORT}/api/state")
    print("[info] Open dashboard FIRST, then run demo_one_day_um6p.ps1")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
