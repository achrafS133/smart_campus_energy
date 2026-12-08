from __future__ import annotations

import json
import logging
import os
import signal
import sys
import time
from typing import Any

import paho.mqtt.client as mqtt
from confluent_kafka import Producer

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

MQTT_HOST = os.getenv("EMQX_HOST", "localhost")
MQTT_PORT = int(os.getenv("EMQX_PORT", "1883"))
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

TOPIC_MAPPINGS = {
    "campus/{building}/{floor}/{room}/sensor": "campus.sensors.raw",
    "campus/{building}/{floor}/{room}/occupancy": "campus.occupancy.raw",
}


class MQTTKafkaBridge:
    def __init__(
        self,
        mqtt_host: str = MQTT_HOST,
        mqtt_port: int = MQTT_PORT,
        kafka_bootstrap: str = KAFKA_BOOTSTRAP,
        mqtt_username: str | None = None,
        mqtt_password: str | None = None,
    ) -> None:
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.running = True

        self.mqtt_client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="mqtt-kafka-bridge-01",
            protocol=mqtt.MQTTv5,
        )
        if mqtt_username:
            self.mqtt_client.username_pw_set(mqtt_username, mqtt_password)
        self.mqtt_client.on_connect = self._on_connect
        self.mqtt_client.on_message = self._on_message
        self.mqtt_client.on_disconnect = self._on_disconnect

        self.kafka_producer = Producer({
            "bootstrap.servers": kafka_bootstrap,
            "client.id": "mqtt-kafka-bridge",
            "acks": "all",
            "enable.idempotence": True,
            "compression.type": "lz4",
            "retry.backoff.ms": 100,
            "message.send.max.retries": 10,
        })

        self.messagesbridged = 0
        self.errors = 0

    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, rc: Any, properties: Any = None) -> None:
        if rc == 0:
            logger.info("mqtt_connected", host=self.mqtt_host)
            client.subscribe("campus/+/+/+/+", qos=1)
        else:
            logger.error("mqtt_connect_failed", rc=rc)

    def _on_disconnect(self, client: mqtt.Client, userdata: Any, flags: Any = None, rc: Any = None, properties: Any = None) -> None:
        if rc != 0:
            logger.warning("mqtt_unexpected_disconnect", rc=rc)

    def _on_message(self, client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
        try:
            topic_parts = msg.topic.split("/")
            if len(topic_parts) < 5:
                logger.warning("invalid_topic_structure", topic=msg.topic)
                return

            building_id = topic_parts[1]
            kafka_topic = "campus.sensors.raw"
            if "occupancy" in msg.topic:
                kafka_topic = "campus.occupancy.raw"

            payload = msg.payload.decode("utf-8")
            key = building_id.encode("utf-8")

            self.kafka_producer.produce(
                topic=kafka_topic,
                key=key,
                value=payload.encode("utf-8"),
                callback=self._delivery_callback,
            )
            self.messagesbridged += 1

        except Exception as e:
            self.errors += 1
            logger.error("bridge_message_failed", topic=msg.topic, error=str(e))

    @staticmethod
    def _delivery_callback(err: Any, msg: Any) -> None:
        if err:
            logger.error("kafka_delivery_failed", error=str(err))

    def start(self) -> None:
        logger.info("starting_mqtt_kafka_bridge", mqtt_host=self.mqtt_host, mqtt_port=self.mqtt_port)
        self.mqtt_client.connect(self.mqtt_host, self.mqtt_port, keepalive=60)
        self.mqtt_client.loop_start()

        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

        try:
            while self.running:
                self.kafka_producer.poll(timeout=1.0)
                time.sleep(0.1)
        except KeyboardInterrupt:
            self._shutdown()

    def _shutdown(self, signum: int = 0, frame: Any = None) -> None:
        logger.info("shutting_down", signum=signum, messages_bridged=self.messagesbridged, errors=self.errors)
        self.running = False
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
        self.kafka_producer.flush(timeout=10)
        sys.exit(0)

    def health_check(self) -> dict[str, Any]:
        return {
            "mqtt_connected": self.mqtt_client.is_connected(),
            "messages_bridged": self.messagesbridged,
            "errors": self.errors,
            "running": self.running,
        }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    bridge = MQTTKafkaBridge(
        mqtt_username=os.getenv("EMQX_CONNECTOR_USER"),
        mqtt_password=os.getenv("EMQX_CONNECTOR_PASS"),
    )
    bridge.start()


if __name__ == "__main__":
    main()
