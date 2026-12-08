"""ENTSO-E grid load ingestion worker for OMEGA OS.

Polls the ENTSO-E Transparency REST API and publishes normalised JSON records to
Kafka topic ``entsoe.actual_load.raw`` with UTC timestamps.  Caches the latest
observation in Redis for PFE Brain low-latency queries.

Notes:
    Morocco (``10YMA-ZAEC---Q``) is generally **not** published on ENTSO-E.
    Default zone is Spain (``10YES-REE------0``) as regional EU proxy for UM6P demos.
    If your system clock is ahead of real time, set ``ENTSOE_ANCHOR_END`` to a
    historical UTC instant that has published data (e.g. ``2024-11-15T12:00:00Z``).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import sys
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import redis
from confluent_kafka import Producer
from prometheus_client import Counter, Gauge, start_http_server
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from src.ingestion.entsoe_models import EntsoeKafkaEnvelope, EntsoeLoadPoint
from src.ingestion.entsoe_parser import parse_entsoe_ack_reason, parse_entsoe_load_xml

logger = logging.getLogger(__name__)

ENTSOE_API_BASE = os.getenv("ENTSOE_API_BASE", "https://web-api.tp.entsoe.eu/api")

# Spain — reliable A65/A16 on ENTSO-E; closest EU proxy for Morocco campus demos.
DEFAULT_ENTSOE_DOMAIN = "10YES-REE------0"
FALLBACK_DOMAINS = tuple(
    d.strip()
    for d in os.getenv(
        "ENTSOE_FALLBACK_DOMAINS",
        "10YPT-REN------W,10YFR-RTE------C,10YBE----------2",
    ).split(",")
    if d.strip()
)


def _entsoe_security_token() -> str:
    """Read API key from ENTSOE_API_KEY (preferred) or ENTSOE_API_TOKEN."""
    return (os.getenv("ENTSOE_API_KEY") or os.getenv("ENTSOE_API_TOKEN") or "").strip()


ENTSOE_DOMAIN_CODE = os.getenv("ENTSOE_DOMAIN_CODE", DEFAULT_ENTSOE_DOMAIN)
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.getenv("ENTSOE_KAFKA_TOPIC", "entsoe.actual_load.raw")
POLL_INTERVAL_SEC = int(os.getenv("ENTSOE_POLL_INTERVAL_SEC", "900"))
LOOKBACK_HOURS = int(os.getenv("ENTSOE_LOOKBACK_HOURS", "24"))
END_OFFSET_HOURS = int(os.getenv("ENTSOE_END_OFFSET_HOURS", "24"))
METRICS_PORT = int(os.getenv("ENTSOE_METRICS_PORT", "9108"))
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_LATEST_KEY = os.getenv("ENTSOE_REDIS_LATEST_KEY", "entsoe:grid:latest")

POLL_SUCCESS = Counter("entsoe_poll_success_total", "Successful ENTSO-E poll cycles")
POLL_FAILURE = Counter("entsoe_poll_failure_total", "Failed ENTSO-E poll cycles")
POINTS_PUBLISHED = Counter("entsoe_points_published_total", "Load points published to Kafka")
LATEST_LOAD_MW = Gauge("entsoe_latest_load_mw", "Latest realised grid load (MW)")


class EntsoeApiError(RuntimeError):
    """Raised when the ENTSO-E API returns a non-success response."""


def _resolve_period_end() -> datetime:
    """Period end in UTC, optionally anchored for demo / clock-skew environments."""
    anchor_raw = os.getenv("ENTSOE_ANCHOR_END", "").strip()
    if anchor_raw:
        end = datetime.fromisoformat(anchor_raw.replace("Z", "+00:00"))
        if end.tzinfo is None:
            end = end.replace(tzinfo=UTC)
        else:
            end = end.astimezone(UTC)
    else:
        end = datetime.now(UTC)
    end = end.replace(minute=0, second=0, microsecond=0) - timedelta(hours=END_OFFSET_HOURS)
    return end


def _period_bounds(hours_back: int) -> tuple[str, str]:
    end = _resolve_period_end()
    start = end - timedelta(hours=hours_back)
    fmt = "%Y%m%d%H%M"
    return start.strftime(fmt), end.strftime(fmt)


def _build_request_url(domain_code: str, period_start: str, period_end: str, token: str) -> str:
    params = {
        "documentType": "A65",
        "processType": "A16",
        "outBiddingZone_Domain": domain_code,
        "periodStart": period_start,
        "periodEnd": period_end,
        "securityToken": token,
    }
    return f"{ENTSOE_API_BASE}?{urlencode(params)}"


@retry(
    retry=retry_if_exception_type((EntsoeApiError, URLError, TimeoutError)),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    stop=stop_after_attempt(5),
    reraise=True,
)
def fetch_entsoe_xml(domain_code: str, period_start: str, period_end: str, token: str) -> str:
    """Fetch ENTSO-E XML with exponential backoff."""
    url = _build_request_url(domain_code, period_start, period_end, token)
    req = Request(url, headers={"Accept": "application/xml"})
    try:
        with urlopen(req, timeout=30) as resp:  # noqa: S310
            body = resp.read().decode("utf-8", errors="replace")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise EntsoeApiError(f"HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise EntsoeApiError(str(exc)) from exc

    if "Acknowledgement_MarketDocument" in body or "No matching data found" in body:
        reason = parse_entsoe_ack_reason(body) or "no matching data"
        raise EntsoeApiError(
            f"ENTSO-E acknowledgement for domain={domain_code} "
            f"window={period_start}→{period_end}: {reason}"
        )
    return body


def fetch_load_points(
    token: str,
    *,
    domain_code: str = ENTSOE_DOMAIN_CODE,
    lookback_hours: int = LOOKBACK_HOURS,
) -> tuple[list[EntsoeLoadPoint], str]:
    """Try primary domain then fallbacks until load points are returned."""
    period_start, period_end = _period_bounds(lookback_hours)
    domains = [domain_code, *(d for d in FALLBACK_DOMAINS if d != domain_code)]
    errors: list[str] = []

    for domain in domains:
        try:
            xml_text = fetch_entsoe_xml(domain, period_start, period_end, token)
            points = parse_entsoe_load_xml(xml_text, domain_code=domain)
            if domain != domain_code:
                logger.warning(
                    "entsoe_fallback_domain_used primary=%s used=%s", domain_code, domain
                )
            return points, domain
        except (EntsoeApiError, ValueError) as exc:
            errors.append(f"{domain}: {exc}")
            logger.warning("entsoe_domain_failed %s", errors[-1])

    raise EntsoeApiError(
        "All ENTSO-E domains failed. "
        + " | ".join(errors)
        + " — Tip: set ENTSOE_ANCHOR_END=2024-11-15T12:00:00Z if your PC clock is in the future."
    )


class EntsoeIngestionWorker:
    """Poll ENTSO-E and stream realised load into Kafka + Redis."""

    def __init__(
        self,
        *,
        token: str,
        domain_code: str = ENTSOE_DOMAIN_CODE,
        kafka_bootstrap: str = KAFKA_BOOTSTRAP,
        kafka_topic: str = KAFKA_TOPIC,
        redis_host: str = REDIS_HOST,
        redis_port: int = REDIS_PORT,
        poll_interval_sec: int = POLL_INTERVAL_SEC,
        lookback_hours: int = LOOKBACK_HOURS,
        enable_kafka: bool = True,
        enable_redis: bool = True,
    ) -> None:
        if not token:
            raise ValueError("ENTSOE_API_KEY (or ENTSOE_API_TOKEN) is required")
        self.token = token
        self.domain_code = domain_code
        self.kafka_topic = kafka_topic
        self.poll_interval_sec = poll_interval_sec
        self.lookback_hours = lookback_hours
        self._running = True

        self._producer: Producer | None = None
        if enable_kafka:
            self._producer = Producer(
                {
                    "bootstrap.servers": kafka_bootstrap,
                    "client.id": "entsoe-ingestion-worker",
                    "acks": "all",
                    "enable.idempotence": True,
                    "compression.type": "lz4",
                }
            )
        self._redis: redis.Redis | None = None
        if enable_redis:
            self._redis = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)

    def stop(self) -> None:
        self._running = False

    def _publish_point(self, point: EntsoeLoadPoint) -> None:
        if self._producer is None:
            return
        envelope = EntsoeKafkaEnvelope(
            payload=point,
            ingestion_ts=datetime.now(UTC),
        )
        self._producer.produce(
            self.kafka_topic,
            key=point.domain_code.encode("utf-8"),
            value=envelope.to_json_bytes(),
        )
        self._producer.poll(0)
        POINTS_PUBLISHED.inc()

    def _cache_latest(self, point: EntsoeLoadPoint) -> None:
        if self._redis is None:
            return
        payload: dict[str, Any] = {
            "domain_code": point.domain_code,
            "metric_type": point.metric_type,
            "unit": point.unit,
            "value": point.value,
            "event_ts": point.event_ts.isoformat(),
            "ingestion_ts": datetime.now(UTC).isoformat(),
        }
        self._redis.set(REDIS_LATEST_KEY, json.dumps(payload), ex=86400)
        LATEST_LOAD_MW.set(point.value)

    def poll_once(self) -> int:
        """Execute a single ENTSO-E fetch → parse → publish cycle."""
        points, used_domain = fetch_load_points(
            self.token,
            domain_code=self.domain_code,
            lookback_hours=self.lookback_hours,
        )
        for point in points:
            self._publish_point(point)
        if self._producer is not None:
            remaining = self._producer.flush(30)
            if remaining > 0:
                raise EntsoeApiError(
                    f"Kafka delivery incomplete: {remaining} message(s) still in queue "
                    f"(is kafka running on {KAFKA_BOOTSTRAP}?)"
                )
        self._cache_latest(points[-1])
        POLL_SUCCESS.inc()
        logger.info(
            "entsoe_poll_ok domain=%s points=%d latest_mw=%.2f window_end=%s",
            used_domain,
            len(points),
            points[-1].value,
            _resolve_period_end().isoformat(),
        )
        return len(points)

    def run_forever(self) -> None:
        """Blocking poll loop until ``stop()`` is called."""
        logger.info(
            "entsoe_worker_started topic=%s domain=%s interval=%ss",
            self.kafka_topic,
            self.domain_code,
            self.poll_interval_sec,
        )
        while self._running:
            try:
                self.poll_once()
            except Exception as exc:  # noqa: BLE001
                POLL_FAILURE.inc()
                logger.exception("entsoe_poll_failed: %s", exc)
            slept = 0
            while self._running and slept < self.poll_interval_sec:
                time.sleep(min(1, self.poll_interval_sec - slept))
                slept += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="ENTSO-E realised load ingestion worker")
    parser.add_argument("--once", action="store_true", help="Single poll then exit")
    parser.add_argument(
        "--fetch-only",
        action="store_true",
        help="Fetch + parse only (no Kafka/Redis); prints summary to stdout",
    )
    parser.add_argument("--metrics-port", type=int, default=METRICS_PORT)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    token = _entsoe_security_token()
    if not token:
        logger.error("Set ENTSOE_API_KEY in environment")
        sys.exit(1)

    if args.fetch_only:
        try:
            points, domain = fetch_load_points(token)
            latest = points[-1]
            print(
                f"OK domain={domain} points={len(points)} "
                f"latest={latest.value} {latest.unit} @ {latest.event_ts.isoformat()}"
            )
        except EntsoeApiError as exc:
            logger.error("%s", exc)
            sys.exit(1)
        return

    start_http_server(args.metrics_port)
    worker = EntsoeIngestionWorker(
        token=token,
        enable_kafka=not args.fetch_only,
        enable_redis=not args.fetch_only,
    )

    def _handle_signal(_signum: int, _frame: Any) -> None:
        worker.stop()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    if args.once:
        try:
            count = worker.poll_once()
            logger.info("single_poll_complete points=%d", count)
        except Exception:
            logger.exception("single_poll_failed")
            sys.exit(1)
        return

    worker.run_forever()


if __name__ == "__main__":
    main()
