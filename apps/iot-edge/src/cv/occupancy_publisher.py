from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from typing import Any

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
OCCUPANCY_TOPIC_TEMPLATE = "campus/{building}/{floor}/{room}/occupancy"


class OccupancyPublisher:
    def __init__(self, mqtt_broker: str = MQTT_BROKER, mqtt_port: int = MQTT_PORT) -> None:
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.client: Any = None
        self._connected = False

    def connect(self) -> bool:
        try:
            import paho.mqtt.client as mqtt

            self.client = mqtt.Client(client_id="occupancy-publisher", protocol=mqtt.MQTTv5)
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.connect(self.mqtt_broker, self.mqtt_port, keepalive=60)
            self.client.loop_start()

            timeout = 5
            while not self._connected and timeout > 0:
                time.sleep(0.1)
                timeout -= 0.1
            return self._connected
        except ImportError:
            logger.warning("paho_mqtt_not_available")
            return False
        except Exception as e:
            logger.error("mqtt_connection_failed", error=str(e))
            return False

    def _on_connect(self, client: Any, userdata: Any, flags: Any, rc: int, properties: Any = None) -> None:
        if rc == 0:
            self._connected = True
            logger.info("occupancy_mqtt_connected")
        else:
            logger.error("occupancy_mqtt_connect_failed", rc=rc)

    def _on_disconnect(self, client: Any, userdata: Any, flags: Any = None, rc: int = 0, properties: Any = None) -> None:
        self._connected = False
        logger.warning("occupancy_mqtt_disconnected", rc=rc)

    def publish_count(self, building: str, floor: str, room: str, camera_id: str, person_count: int, tracks: list[dict[str, Any]] | None = None) -> None:
        topic = OCCUPANCY_TOPIC_TEMPLATE.format(building=building, floor=floor, room=room)
        payload = json.dumps({
            "camera_id": camera_id,
            "person_count": person_count,
            "building_id": building,
            "floor": floor,
            "room_id": room,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "track_ids": [t.get("track_id") for t in (tracks or [])],
        })

        if self.client and self._connected:
            result = self.client.publish(topic, payload, qos=1)
            if result.rc != 0:
                logger.error("occupancy_mqtt_publish_failed", rc=result.rc, topic=topic)
        else:
            logger.debug("occupancy_publish_skipped_not_connected", topic=topic, count=person_count)

    def publish_to_kafka(self, building: str, floor: str, room: str, camera_id: str, person_count: int) -> bool:
        try:
            from confluent_kafka import Producer

            producer = Producer({"bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")})
            payload = json.dumps({
                "camera_id": camera_id,
                "person_count": person_count,
                "building_id": building,
                "floor": floor,
                "room_id": room,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }).encode()
            producer.produce("campus.occupancy.raw", key=camera_id.encode(), value=payload)
            producer.poll(timeout=1.0)
            return True
        except Exception as e:
            logger.error("occupancy_kafka_publish_failed", error=str(e))
            return False

    def disconnect(self) -> None:
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self._connected = False
            logger.info("occupancy_publisher_disconnected")
