"""Live MQTT smoke test: run the ASHRAE replay simulator against a real broker
and confirm messages are broadcast with the correct topic/schema/HMAC."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from collections import Counter

import paho.mqtt.client as mqtt

from src.ingestion.edge_gateway_sim import HMAC_SECRET, EdgeGatewaySimulator

received: list[tuple[str, dict]] = []
topic_counts: Counter = Counter()


def canon(d: dict) -> str:
    f = {k: v for k, v in d.items() if k != "hmac_signature"}
    return "|".join(f"{k}={v}" for k, v in sorted(f.items()))


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        received.append((msg.topic, payload))
        topic_counts[msg.topic.split("/")[-1]] += 1
    except Exception:
        pass


sub = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id="smoke-subscriber")
sub.on_message = on_message
sub.connect("localhost", 1883, 60)
sub.subscribe("campus/+/+/+/+", qos=1)
sub.loop_start()
time.sleep(1.0)

sim = EdgeGatewaySimulator(
    mode="ashrae", dry_run=False, max_steps=3, start_date="2016-06-01",
    interval_seconds=0, mqtt_host="localhost", mqtt_port=1883,
)
sim.start()
time.sleep(2.0)
sub.loop_stop()
sim.stop()

# Validation
n = len(received)
sensor_msgs = [p for t, p in received if t.endswith("/sensor")]
occ_msgs = [p for t, p in received if t.endswith("/occupancy")]
hmac_ok = 0
for p in sensor_msgs + occ_msgs:
    exp = hmac.new(HMAC_SECRET, canon(p).encode(), hashlib.sha256).hexdigest()
    if hmac.compare_digest(exp, p.get("hmac_signature", "")):
        hmac_ok += 1

power_vals = [p["value"] for p in sensor_msgs if p["sensor_type"] == "power_kwh"]
print(f"published   : {sim.messages_published}")
print(f"received    : {n}  (sensor={len(sensor_msgs)} occupancy={len(occ_msgs)})")
print(f"by_topic    : {dict(topic_counts)}")
print(f"hmac_valid  : {hmac_ok}/{len(sensor_msgs) + len(occ_msgs)}")
print(f"sample_power: {sorted(set(round(v, 2) for v in power_vals))[:6]}")
print("LIVE MQTT TEST PASSED" if (n > 0 and hmac_ok == n) else "LIVE MQTT TEST FAILED")
