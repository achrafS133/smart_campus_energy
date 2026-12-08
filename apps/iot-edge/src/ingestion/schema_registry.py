from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

import requests

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

SCHEMA_REGISTRY_URL = os.getenv("KAFKA_SCHEMA_REGISTRY_URL", "http://localhost:8081")
COMPATIBILITY_MODE = "BACKWARD"


class SchemaRegistryManager:
    def __init__(self, base_url: str = SCHEMA_REGISTRY_URL) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/vnd.schemaregistry.v1+json"})

    def register_schema(self, subject: str, schema_definition: dict[str, Any], schema_type: str = "AVRO") -> int:
        url = f"{self.base_url}/subjects/{subject}/versions"
        payload = {"schema": json.dumps(schema_definition), "schemaType": schema_type}
        resp = self.session.post(url, json=payload)
        resp.raise_for_status()
        version = resp.json()["id"]
        logger.info("schema_registered", subject=subject, version=version)
        return version

    def get_schema(self, subject: str, version: str = "latest") -> dict[str, Any]:
        url = f"{self.base_url}/subjects/{subject}/versions/{version}"
        resp = self.session.get(url)
        resp.raise_for_status()
        return resp.json()

    def get_latest_version(self, subject: str) -> int:
        url = f"{self.base_url}/subjects/{subject}/versions/latest"
        resp = self.session.get(url)
        resp.raise_for_status()
        return resp.json()["version"]

    def check_compatibility(self, subject: str, schema_definition: dict[str, Any], schema_type: str = "AVRO") -> bool:
        url = f"{self.base_url}/compatibility/subjects/{subject}/versions/latest"
        payload = {"schema": json.dumps(schema_definition), "schemaType": schema_type}
        resp = self.session.post(url, json=payload)
        resp.raise_for_status()
        is_compatible = resp.json().get("is_compatible", False)
        if not is_compatible:
            logger.warning("schema_incompatible", subject=subject)
        return is_compatible

    def set_compatibility(self, subject: str | None = None, level: str = COMPATIBILITY_MODE) -> None:
        if subject:
            url = f"{self.base_url}/config/{subject}"
        else:
            url = f"{self.base_url}/config"
        resp = self.session.put(url, json={"compatibility": level})
        resp.raise_for_status()
        logger.info("compatibility_set", subject=subject, level=level)

    def list_subjects(self) -> list[str]:
        url = f"{self.base_url}/subjects"
        resp = self.session.get(url)
        resp.raise_for_status()
        return resp.json()

    def delete_subject(self, subject: str) -> None:
        url = f"{self.base_url}/subjects/{subject}"
        resp = self.session.delete(url)
        resp.raise_for_status()
        logger.info("subject_deleted", subject=subject)

    def register_sensor_avro(self) -> int:
        schema = {
            "type": "record",
            "name": "SensorReading",
            "namespace": "com.smartcampus",
            "fields": [
                {"name": "device_id", "type": "string"},
                {"name": "event_ts", "type": "long", "logicalType": "timestamp-micros"},
                {"name": "building_id", "type": "string"},
                {"name": "floor_id", "type": "string"},
                {"name": "room_id", "type": "string"},
                {"name": "sensor_type", "type": {"type": "enum", "name": "SensorType", "symbols": ["power_kwh", "temperature_c", "humidity_pct", "co2_ppm", "voc_ppm", "lux", "flow_m3h"]}},
                {"name": "value", "type": "double"},
                {"name": "unit", "type": "string"},
                {"name": "firmware_version", "type": ["null", "string"], "default": None},
                {"name": "battery_pct", "type": ["null", "double"], "default": None},
                {"name": "hmac_signature", "type": "string"},
            ],
        }
        return self.register_schema("campus.sensors.raw-value", schema)

    def register_occupancy_avro(self) -> int:
        schema = {
            "type": "record",
            "name": "OccupancyReading",
            "namespace": "com.smartcampus",
            "fields": [
                {"name": "camera_id", "type": "string"},
                {"name": "event_ts", "type": "long", "logicalType": "timestamp-micros"},
                {"name": "building_id", "type": "string"},
                {"name": "floor_id", "type": "string"},
                {"name": "room_id", "type": "string"},
                {"name": "person_count", "type": "int"},
                {"name": "detection_confidence_avg", "type": "double"},
                {"name": "tracker_id", "type": {"type": "enum", "name": "TrackerType", "symbols": ["bytetrack", "deepsort"]}},
                {"name": "frame_dropped_pct", "type": ["null", "double"], "default": None},
                {"name": "hmac_signature", "type": "string"},
            ],
        }
        return self.register_schema("campus.occupancy.raw-value", schema)

    def register_prediction_avro(self) -> int:
        schema = {
            "type": "record",
            "name": "ModelPrediction",
            "namespace": "com.smartcampus",
            "fields": [
                {"name": "room_id", "type": "string"},
                {"name": "building_id", "type": "string"},
                {"name": "model_name", "type": "string"},
                {"name": "model_version", "type": "string"},
                {"name": "prediction_ts", "type": "long", "logicalType": "timestamp-micros"},
                {"name": "prediction_value", "type": "double"},
                {"name": "confidence", "type": "float"},
                {"name": "prediction_interval_lower", "type": ["null", "double"], "default": None},
                {"name": "prediction_interval_upper", "type": ["null", "double"], "default": None},
                {"name": "horizon_minutes", "type": "int"},
            ],
        }
        return self.register_schema("campus.model.predictions-value", schema)

    def register_command_avro(self) -> int:
        schema = {
            "type": "record",
            "name": "ActuatorCommand",
            "namespace": "com.smartcampus",
            "fields": [
                {"name": "command_id", "type": "string"},
                {"name": "actuator_id", "type": "string"},
                {"name": "building_id", "type": "string"},
                {"name": "room_id", "type": "string"},
                {"name": "command_type", "type": "string"},
                {"name": "value", "type": "double"},
                {"name": "unit", "type": "string"},
                {"name": "confidence", "type": "float"},
                {"name": "source", "type": "string"},
                {"name": "model_version", "type": ["null", "string"], "default": None},
                {"name": "timestamp", "type": "long", "logicalType": "timestamp-micros"},
                {"name": "ttl_seconds", "type": "int"},
                {"name": "checksum", "type": "string"},
            ],
        }
        return self.register_schema("campus.commands.output-value", schema)

    def register_all_schemas(self) -> dict[str, int]:
        results = {}
        for name, method in [
            ("sensor", self.register_sensor_avro),
            ("occupancy", self.register_occupancy_avro),
            ("prediction", self.register_prediction_avro),
            ("command", self.register_command_avro),
        ]:
            try:
                results[name] = method()
            except Exception as e:
                logger.error("schema_registration_failed", subject=name, error=str(e))
                results[name] = -1
        return results

    def create_kafka_topics(self, topics_config_path: str = "config/kafka/topics.yaml") -> None:
        import yaml

        from confluent_kafka.admin import AdminClient

        kafka_bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        admin = AdminClient({"bootstrap.servers": kafka_bootstrap})

        with open(topics_config_path) as f:
            config = yaml.safe_load(f)

        from confluent_kafka.admin import NewTopic

        new_topics = []
        for topic_name, topic_cfg in config.get("topics", {}).items():
            new_topics.append(
                NewTopic(
                    topic_name,
                    num_partitions=topic_cfg["partitions"],
                    replication_factor=topic_cfg["replication_factor"],
                    config={
                        "retention.ms": str(topic_cfg["retention_ms"]),
                        "cleanup.policy": topic_cfg["cleanup_policy"],
                        "compression.type": topic_cfg.get("compression_type", "lz4"),
                        "min.insync.replicas": str(topic_cfg.get("min_insync_replicas", 2)),
                    },
                )
            )

        fs = admin.create_topics(new_topics)
        for topic, future in fs.items():
            try:
                future.result()
                logger.info("topic_created", topic=topic)
            except Exception as e:
                logger.error("topic_creation_failed", topic=topic, error=str(e))


def main() -> None:
    parser = argparse.ArgumentParser(description="Schema Registry Manager")
    parser.add_argument("--action", choices=["register-all", "register-sensor", "register-occupancy", "create-topics", "list"], default="register-all")
    parser.add_argument("--registry-url", default=SCHEMA_REGISTRY_URL)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    mgr = SchemaRegistryManager(args.registry_url)

    if args.action == "register-all":
        results = mgr.register_all_schemas()
        print(json.dumps(results, indent=2))
    elif args.action == "register-sensor":
        vid = mgr.register_sensor_avro()
        print(f"Sensor schema registered: version {vid}")
    elif args.action == "register-occupancy":
        vid = mgr.register_occupancy_avro()
        print(f"Occupancy schema registered: version {vid}")
    elif args.action == "create-topics":
        mgr.create_kafka_topics()
    elif args.action == "list":
        subjects = mgr.list_subjects()
        print(json.dumps(subjects, indent=2))


if __name__ == "__main__":
    main()
