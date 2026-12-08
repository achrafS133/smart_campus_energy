from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

import redis

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class HMACValidator:
    def __init__(self, redis_client: redis.Redis, key_prefix: str = "device:hmac_key:") -> None:
        self.redis = redis_client
        self.key_prefix = key_prefix

    def get_shared_key(self, device_id: str) -> bytes | None:
        key_bytes = self.redis.get(f"{self.key_prefix}{device_id}")
        if key_bytes is None:
            logger.warning("no_hmac_key_found", device_id=device_id)
            return None
        return key_bytes

    def compute_signature(self, device_id: str, payload_fields: dict[str, Any]) -> str | None:
        shared_key = self.get_shared_key(device_id)
        if shared_key is None:
            return None
        canonical = self._canonicalize(payload_fields)
        return hmac.new(shared_key, canonical.encode(), hashlib.sha256).hexdigest()

    def validate(self, payload: dict[str, Any]) -> tuple[bool, str]:
        hmac_signature = payload.get("hmac_signature")
        if not hmac_signature:
            return False, "MISSING_HMAC_SIGNATURE"

        device_id = payload.get("device_id") or payload.get("camera_id")
        if not device_id:
            return False, "MISSING_DEVICE_ID"

        shared_key = self.get_shared_key(device_id)
        if shared_key is None:
            return False, "UNKNOWN_DEVICE"

        fields_for_signature = {k: v for k, v in payload.items() if k != "hmac_signature"}
        canonical = self._canonicalize(fields_for_signature)
        expected = hmac.new(shared_key, canonical.encode(), hashlib.sha256).hexdigest()

        if hmac.compare_digest(hmac_signature, expected):
            return True, "OK"
        return False, "HMAC_MISMATCH"

    @staticmethod
    def _canonicalize(fields: dict[str, Any]) -> str:
        sorted_items = sorted(fields.items())
        return "|".join(f"{k}={v}" for k, v in sorted_items)

    def register_device_key(self, device_id: str, shared_key: bytes, ttl_seconds: int = 0) -> None:
        key_name = f"{self.key_prefix}{device_id}"
        if ttl_seconds > 0:
            self.redis.set(key_name, shared_key, ex=ttl_seconds)
        else:
            self.redis.set(key_name, shared_key)
