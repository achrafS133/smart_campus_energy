from __future__ import annotations

import pytest


class TestKafkaConnectivity:
    @pytest.mark.integration
    def test_kafka_topic_creation(self):
        pytest.skip("Requires running Kafka instance")

    @pytest.mark.integration
    def test_produce_consume_roundtrip(self):
        pytest.skip("Requires running Kafka instance")


class TestRedisConnectivity:
    @pytest.mark.integration
    def test_redis_ping(self):
        pytest.skip("Requires running Redis instance")

    @pytest.mark.integration
    def test_room_state_read_write(self):
        pytest.skip("Requires running Redis instance")


class TestMQTTConnectivity:
    @pytest.mark.integration
    def test_mqtt_publish_subscribe(self):
        pytest.skip("Requires running EMQX instance")


class TestDeltaLake:
    @pytest.mark.integration
    def test_bronze_write_read(self):
        pytest.skip("Requires running MinIO/S3 + Spark")

    @pytest.mark.integration
    def test_silver_merge(self):
        pytest.skip("Requires running Delta Lake")

    @pytest.mark.integration
    def test_gold_aggregation(self):
        pytest.skip("Requires running Delta Lake")


class TestMLflowIntegration:
    @pytest.mark.integration
    def test_model_registration(self):
        pytest.skip("Requires running MLflow server")

    @pytest.mark.integration
    def test_model_stage_transition(self):
        pytest.skip("Requires running MLflow server")
