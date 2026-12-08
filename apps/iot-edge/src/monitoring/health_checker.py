from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import redis

logger = logging.getLogger(__name__)


class HealthChecker:
    def __init__(self, redis_client: redis.Redis | None = None, kafka_bootstrap: str = "localhost:9092") -> None:
        self.redis = redis_client or redis.Redis(host="localhost", port=6379, decode_responses=True)
        self.kafka_bootstrap = kafka_bootstrap

    async def get_actuator_health(self) -> dict[str, Any]:
        total = 0
        healthy = 0
        unresponsive = 0
        override_active = 0
        details: list[dict[str, Any]] = []

        cursor = 0
        while True:
            cursor, keys = self.redis.scan(cursor, match="actuator:state:*", count=100)
            for key in keys:
                key_str = key if isinstance(key, str) else key.decode()
                state = self.redis.hgetall(key_str)
                if isinstance(state, dict):
                    decoded = {}
                    for k, v in state.items():
                        dk = k.decode() if isinstance(k, bytes) else k
                        dv = v.decode() if isinstance(v, bytes) else v
                        decoded[dk] = dv
                    state = decoded

                actuator_id = key_str.replace("actuator:state:", "")
                status = state.get("status", "unknown")
                has_override = state.get("override_active", "false") == "true"

                total += 1
                if status in ("EXECUTED", "OK", "active"):
                    healthy += 1
                elif status in ("UNRESPONSIVE", "EXPIRED", "REJECTED"):
                    unresponsive += 1
                else:
                    healthy += 1

                if has_override:
                    override_active += 1

                details.append({
                    "actuator_id": actuator_id,
                    "status": status,
                    "last_executed": state.get("last_executed", ""),
                    "override_active": has_override,
                    "current_value": state.get("current_value", ""),
                })

            if cursor == 0:
                break

        return {
            "total_actuators": total,
            "healthy": healthy,
            "unresponsive": unresponsive,
            "override_active": override_active,
            "details": details,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    async def check_kafka_health(self) -> dict[str, Any]:
        try:
            from confluent_kafka.admin import AdminClient

            admin = AdminClient({"bootstrap.servers": self.kafka_bootstrap})
            cluster_md = admin.list_topics(timeout=10)
            topics = list(cluster_md.topics.keys()) if hasattr(cluster_md, "topics") else []
            return {"status": "healthy", "broker_count": len(cluster_md.brokers) if hasattr(cluster_md, "brokers") else 0, "topics": topics}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}

    async def check_redis_health(self) -> dict[str, Any]:
        try:
            pong = self.redis.ping()
            info = self.redis.info("memory")
            return {
                "status": "healthy" if pong else "unhealthy",
                "used_memory_mb": round(info.get("used_memory", 0) / (1024 * 1024), 2),
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}

    async def full_health_check(self) -> dict[str, Any]:
        redis_health = await self.check_redis_health()
        kafka_health = await self.check_kafka_health()
        actuator_health = await self.get_actuator_health()
        overall = "healthy" if redis_health["status"] == "healthy" and kafka_health.get("status") == "healthy" else "degraded"
        return {
            "overall": overall,
            "redis": redis_health,
            "kafka": kafka_health,
            "actuators": actuator_health,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
