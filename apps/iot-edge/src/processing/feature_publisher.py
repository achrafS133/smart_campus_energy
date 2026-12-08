from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

import redis
from feast import FeatureStore

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

FEAST_REPO_PATH = os.getenv("FEAST_REPO_PATH", "config/feast/feature_repo/")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))


class FeaturePublisher:
    def __init__(
        self,
        feast_repo_path: str = FEAST_REPO_PATH,
        redis_host: str = REDIS_HOST,
        redis_port: int = REDIS_PORT,
    ) -> None:
        self.store = FeatureStore(repo_path=feast_repo_path)
        self.redis = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)

    def materialize_incremental(self, end_ts: datetime | None = None) -> None:
        if end_ts is None:
            end_ts = datetime.now(timezone.utc)

        try:
            self.store.materialize_incremental(end_ts=end_ts)
            logger.info("feast_materialize_incremental_done", end_ts=end_ts.isoformat())
        except Exception as e:
            logger.error("feast_materialize_failed", error=str(e))

    def push_realtime_features(self, room_id: str, features: dict[str, float]) -> None:
        try:
            self.store.push(
                "campus_hourly_power",
                {
                    "room_id": [room_id],
                    "event_ts": [datetime.now(timezone.utc)],
                    **{k: [v] for k, v in features.items()},
                },
                to=feast.RepoConfig(online_store=feast.OnlineStoreConfig()),
            )
            logger.info("features_pushed", room_id=room_id, feature_count=len(features))
        except Exception as e:
            logger.error("feature_push_failed", room_id=room_id, error=str(e))

    def update_redis_latest(self, room_id: str, sensor_data: dict[str, float]) -> None:
        key = f"room:{room_id}:latest"
        pipe = self.redis.pipeline()
        for field, value in sensor_data.items():
            pipe.hset(key, field, str(value))
        pipe.expire(key, 86400)
        pipe.execute()
        logger.info("redis_latest_updated", room_id=room_id)

    def publish_15min_features(self, room_id: str, metrics: dict[str, float]) -> None:
        self.update_redis_latest(room_id, metrics)
        logger.info("15min_features_published", room_id=room_id)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    publisher = FeaturePublisher()
    publisher.materialize_incremental()


if __name__ == "__main__":
    main()
