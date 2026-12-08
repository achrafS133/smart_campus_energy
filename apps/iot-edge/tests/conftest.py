from __future__ import annotations

import os
import sys
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def mock_redis():
    r = MagicMock()
    r.get.return_value = None
    r.set.return_value = True
    r.hgetall.return_value = {}
    r.hset.return_value = True
    r.exists.return_value = 0
    r.delete.return_value = 0
    r.ping.return_value = True
    r.pipeline.return_value = MagicMock()
    r.scan.return_value = (0, [])
    r.sismember.return_value = 0
    return r


@pytest.fixture
def mock_kafka_producer():
    producer = MagicMock()
    producer.produce.return_value = None
    producer.poll.return_value = None
    return producer


@pytest.fixture
def mock_kafka_consumer():
    consumer = MagicMock()
    consumer.poll.return_value = None
    consumer.subscribe.return_value = None
    consumer.commit.return_value = None
    consumer.close.return_value = None
    return consumer


@pytest.fixture
def sample_sensor_reading():
    return {
        "device_id": "DEV-TEMP-001",
        "building_id": "BLD-MAIN",
        "room_id": "R101",
        "sensor_type": "temperature",
        "value": 23.5,
        "unit": "celsius",
        "timestamp": "2026-06-11T12:00:00Z",
        "hmac_signature": "abc123",
    }


@pytest.fixture
def sample_occupancy_reading():
    return {
        "camera_id": "CAM-R101-01",
        "building_id": "BLD-MAIN",
        "room_id": "R101",
        "person_count": 15,
        "timestamp": "2026-06-11T12:00:00Z",
    }


@pytest.fixture
def sample_command():
    from src.actuator.command_builder import Command, CommandSource, CommandType

    return Command(
        actuator_id="act-mai-r101",
        building_id="BLD-MAIN",
        room_id="R101",
        command_type=CommandType.HVAC_SETPOINT,
        value=22.5,
        unit="celsius",
        confidence=0.87,
        source=CommandSource.ML_PREDICTION,
    )


@pytest.fixture
def env_config():
    os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    os.environ.setdefault("REDIS_HOST", "localhost")
    os.environ.setdefault("REDIS_PORT", "6379")
    os.environ.setdefault("MQTT_BROKER", "localhost")
    os.environ.setdefault("MQTT_PORT", "1883")
    os.environ.setdefault("MLFLOW_TRACKING_URI", "http://localhost:5000")
    os.environ.setdefault("JWT_SECRET", "test-secret")
