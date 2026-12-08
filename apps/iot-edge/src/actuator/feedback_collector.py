from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

import redis
from confluent_kafka import Consumer, Producer

from src.actuator.command_builder import CommandAck
from src.monitoring.metrics_exporter import CAMPUS_METRICS
from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
ACK_TIMEOUT_SECONDS = 30


class FeedbackCollector:
    def __init__(self, redis_client: redis.Redis | None = None, kafka_bootstrap: str = KAFKA_BOOTSTRAP) -> None:
        self.redis = redis_client or redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        self.kafka_producer = Producer({
            "bootstrap.servers": kafka_bootstrap,
            "client.id": "feedback-collector",
            "compression.type": "gzip",
        })
        self.kafka_consumer = Consumer({
            "bootstrap.servers": kafka_bootstrap,
            "group.id": "feedback_collector",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "max.poll.records": 200,
        })

    def process_ack(self, ack: CommandAck) -> dict[str, Any]:
        result: dict[str, Any] = {"command_id": ack.command_id, "status": ack.status}

        if ack.status == "EXECUTED":
            self._update_actuator_state(ack)
            self._delete_pending_command(ack.command_id)
            self._increment_daily_counter(ack.actuator_id, ack)
            CAMPUS_METRICS["command_ack_latency"].observe(0, labels={"actuator_id": ack.actuator_id})

        elif ack.status == "DUPLICATE":
            logger.info("duplicate_command_ack", command_id=ack.command_id)

        elif ack.status in ("EXPIRED", "REJECTED", "UNREACHABLE"):
            logger.warning("command_failed", command_id=ack.command_id, status=ack.status, reason=ack.reason)
            self._delete_pending_command(ack.command_id)
            CAMPUS_METRICS["command_rejected_total"].inc(labels={"actuator_id": ack.actuator_id, "rejection_reason": ack.status})

        self._publish_ack_to_kafka(ack)
        return result

    def _update_actuator_state(self, ack: CommandAck) -> None:
        key = f"actuator:state:{ack.actuator_id}"
        mapping = {
            "current_value": str(ack.actual_value if ack.actual_value is not None else ""),
            "last_executed": datetime.now(timezone.utc).isoformat(),
            "last_command_id": ack.command_id,
            "last_status": ack.status,
        }
        self.redis.hset(key, mapping=mapping)
        logger.info("actuator_state_updated", actuator_id=ack.actuator_id)

    def _delete_pending_command(self, command_id: str) -> None:
        key = f"cmd:pending:{command_id}"
        self.redis.delete(key)

    def _increment_daily_counter(self, actuator_id: str, ack: CommandAck) -> None:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        pending_data = self.redis.hgetall(f"cmd:pending:{ack.command_id}")
        command_type = pending_data.get("command_type", "unknown")
        daily_key = f"daily_count:{actuator_id}:{command_type}:{today}"
        pipe = self.redis.pipeline()
        pipe.incr(daily_key)
        pipe.expire(daily_key, 86400 * 2)
        pipe.execute()

    def _publish_ack_to_kafka(self, ack: CommandAck) -> None:
        try:
            self.kafka_producer.produce(
                topic="campus.commands.ack",
                key=ack.actuator_id.encode(),
                value=ack.model_dump_json().encode(),
            )
            self.kafka_producer.poll(timeout=1.0)
        except Exception as e:
            logger.error("ack_kafka_publish_failed", error=str(e))

    def check_pending_timeouts(self) -> list[str]:
        now = datetime.now(timezone.utc).timestamp()
        timed_out: list[str] = []
        cursor = 0
        while True:
            cursor, keys = self.redis.scan(cursor, match="cmd:pending:*", count=100)
            for key in keys:
                key_str = key if isinstance(key, str) else key.decode()
                pending_ts = self.redis.hget(key_str, "timestamp")
                if pending_ts:
                    try:
                        cmd_ts = datetime.fromisoformat(pending_ts).timestamp()
                        if now - cmd_ts > ACK_TIMEOUT_SECONDS:
                            command_id = key_str.replace("cmd:pending:", "")
                            timed_out.append(command_id)
                            self.redis.delete(key_str)
                            actuator_id = self.redis.hget(key_str, "actuator_id") or "unknown"
                            self.redis.hset(f"actuator:state:{actuator_id}", "status", "UNRESPONSIVE")
                            logger.warning("command_ack_timeout", command_id=command_id, actuator_id=actuator_id)
                    except (ValueError, TypeError):
                        pass
            if cursor == 0:
                break
        return timed_out

    def start_consuming(self) -> None:
        self.kafka_consumer.subscribe(["campus.commands.ack"])
        logger.info("feedback_collector_started")
        try:
            while True:
                msg = self.kafka_consumer.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    logger.error("kafka_consumer_error", error=str(msg.error()))
                    continue
                try:
                    ack_data = json.loads(msg.value().decode())
                    ack = CommandAck(**ack_data)
                    self.process_ack(ack)
                except Exception as e:
                    logger.error("ack_processing_failed", error=str(e))
                finally:
                    self.kafka_consumer.commit(asynchronous=False)
        except KeyboardInterrupt:
            self.kafka_consumer.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    collector = FeedbackCollector()
    collector.start_consuming()


if __name__ == "__main__":
    main()
