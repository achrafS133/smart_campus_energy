from __future__ import annotations

import json
import os
from typing import Any

import httpx

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
PAGERDUTY_SERVICE_KEY = os.getenv("PAGERDUTY_SERVICE_KEY", "")


class AlertManager:
    def __init__(self, slack_webhook_url: str = SLACK_WEBHOOK_URL, pagerduty_service_key: str = PAGERDUTY_SERVICE_KEY) -> None:
        self.slack_url = slack_webhook_url
        self.pagerduty_key = pagerduty_service_key

    def send_slack(self, message: str, severity: str = "info", extra: dict[str, Any] | None = None) -> bool:
        if not self.slack_url:
            logger.info("slack_alert_skipped_no_webhook", message=message)
            return False

        color_map = {"ok": "#36a64f", "warning": "#f2c744", "drift": "#e8740c", "critical": "#ff0000"}
        payload = {
            "text": f"[Smart Campus IoT - {severity.upper()}] {message}",
            "attachments": [
                {
                    "color": color_map.get(severity, "#808080"),
                    "text": message,
                    "fields": [{"title": k, "value": str(v), "short": True} for k, v in (extra or {}).items()],
                }
            ],
        }

        try:
            resp = httpx.post(self.slack_url, json=payload, timeout=10)
            resp.raise_for_status()
            logger.info("slack_alert_sent", severity=severity)
            return True
        except Exception as e:
            logger.error("slack_alert_failed", error=str(e))
            return False

    def send_pagerduty(self, message: str, severity: str = "warning", extra: dict[str, Any] | None = None) -> bool:
        if not self.pagerduty_key:
            logger.info("pagerduty_alert_skipped_no_key", message=message)
            return False

        severity_map = {"ok": "info", "warning": "warning", "drift": "warning", "critical": "critical"}
        payload = {
            "routing_key": self.pagerduty_key,
            "event_action": "trigger",
            "payload": {
                "summary": message,
                "severity": severity_map.get(severity, "warning"),
                "source": "smart-campus-iot",
                "component": "ml-monitoring",
                "custom_details": extra or {},
            },
        }

        try:
            resp = httpx.post("https://events.pagerduty.com/v2/enqueue", json=payload, timeout=10)
            resp.raise_for_status()
            logger.info("pagerduty_alert_sent", severity=severity)
            return True
        except Exception as e:
            logger.error("pagerduty_alert_failed", error=str(e))
            return False

    def send_alert(self, message: str, severity: str = "warning", channels: list[str] | None = None, extra: dict[str, Any] | None = None) -> dict[str, bool]:
        if channels is None:
            channels = ["slack"]
        results: dict[str, bool] = {}
        for channel in channels:
            if channel == "slack":
                results["slack"] = self.send_slack(message, severity, extra)
            elif channel == "pagerduty":
                results["pagerduty"] = self.send_pagerduty(message, severity, extra)
        return results

    def alert_drift_detected(self, model_name: str, drift_results: dict[str, Any]) -> None:
        status = drift_results.get("overall_status", "ok")
        message = f"Model drift detected for {model_name}: status={status}"
        if status == "critical":
            self.send_alert(message, severity="critical", channels=["slack", "pagerduty"], extra=drift_results)
        elif status == "drift":
            self.send_alert(message, severity="drift", channels=["slack", "pagerduty"], extra=drift_results)
        elif status == "warning":
            self.send_alert(message, severity="warning", channels=["slack"], extra=drift_results)

    def alert_model_regression(self, model_name: str, current_mae: float, baseline_mae: float, degradation_pct: float) -> None:
        message = f"Model regression: {model_name} MAE {current_mae:.4f} vs baseline {baseline_mae:.4f} ({degradation_pct:.1f}% degradation)"
        self.send_alert(message, severity="drift", channels=["slack", "pagerduty"])

    def alert_actuator_failure(self, actuator_id: str, reason: str) -> None:
        message = f"Actuator failure: {actuator_id} - {reason}"
        self.send_alert(message, severity="critical", channels=["slack", "pagerduty"])

    def alert_pipeline_health(self, component: str, status: str, details: str = "") -> None:
        message = f"Pipeline health: {component} status={status} {details}"
        severity = "critical" if status == "down" else "warning"
        self.send_alert(message, severity=severity, channels=["slack"])
