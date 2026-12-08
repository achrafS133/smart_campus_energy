"""Concrete tool implementations for the Campus Energy Advisor agent."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)

ML_API_URL = os.getenv("ML_API_URL", "http://localhost:8000").rstrip("/")
HORIZONX_URL = os.getenv("HORIZONX_URL", "http://127.0.0.1:8888").rstrip("/")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
GITLAB_URL = os.getenv("GITLAB_URL", "https://gitlab.com").rstrip("/")
GITLAB_PROJECT_ID = os.getenv("GITLAB_PROJECT_ID", "").strip()
GITLAB_TRIGGER_TOKEN = os.getenv("GITLAB_TRIGGER_TOKEN", "").strip()
GITLAB_REF = os.getenv("GITLAB_TRIGGER_REF", "master").strip() or "master"


def _http_json(
    method: str,
    url: str,
    *,
    body: dict | None = None,
    timeout: float = 12.0,
) -> tuple[int, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            raw = resp.read().decode("utf-8")
            payload: Any = json.loads(raw) if raw.strip() else {}
            return resp.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw.strip() else {"detail": str(exc)}
        except json.JSONDecodeError:
            payload = {"detail": raw or str(exc)}
        return exc.code, payload
    except Exception as exc:  # noqa: BLE001
        return 0, {"detail": str(exc)}


def trigger_retrain(*, force: bool = True, via_gitlab: bool = False) -> dict[str, Any]:
    """Trigger model retrain via FastAPI ``POST /retrain`` or GitLab pipeline.

    Prefer the local serving API; fall back to GitLab Trigger API when
    ``via_gitlab=True`` or when the API endpoint is unavailable.
    """
    if not via_gitlab:
        code, payload = _http_json(
            "POST",
            f"{ML_API_URL}/retrain",
            body={"force": force, "source": "pfe_brain"},
            timeout=30.0,
        )
        if code and code < 500:
            return {
                "ok": code < 400,
                "channel": "fastapi",
                "status_code": code,
                "result": payload,
            }

    if GITLAB_PROJECT_ID and GITLAB_TRIGGER_TOKEN:
        url = f"{GITLAB_URL}/api/v4/projects/{GITLAB_PROJECT_ID}/trigger/pipeline"
        code, payload = _http_json(
            "POST",
            url,
            body={
                "token": GITLAB_TRIGGER_TOKEN,
                "ref": GITLAB_REF,
                "variables": {
                    "SCHEDULE_TASK": "drift-retrain",
                    "FORCE_RETRAIN": "true" if force else "false",
                },
            },
            timeout=30.0,
        )
        return {
            "ok": 200 <= code < 300,
            "channel": "gitlab",
            "status_code": code,
            "result": payload,
        }

    return {
        "ok": False,
        "channel": "none",
        "error": (
            "Neither FastAPI /retrain nor GitLab trigger credentials are available. "
            "Set ML_API_URL and/or GITLAB_PROJECT_ID + GITLAB_TRIGGER_TOKEN."
        ),
    }


def send_slack_alert(message: str) -> dict[str, Any]:
    """Post a custom notification to the configured Slack (or compatible) webhook."""
    text = (message or "").strip()
    if not text:
        return {"ok": False, "error": "empty message"}
    if not SLACK_WEBHOOK_URL:
        return {
            "ok": False,
            "error": "SLACK_WEBHOOK_URL is not configured",
            "preview": text[:200],
        }
    code, payload = _http_json("POST", SLACK_WEBHOOK_URL, body={"text": text}, timeout=10.0)
    # Slack webhooks often return plain "ok"
    ok = code == 200 or (isinstance(payload, str) and payload == "ok")
    if code == 200 and payload == {}:
        ok = True
    return {"ok": ok, "status_code": code, "result": payload, "message": text[:500]}


def get_system_health() -> dict[str, Any]:
    """Aggregate MLflow/model info, PSI drift, and pipeline health from the ML API."""
    health: dict[str, Any] = {"api_url": ML_API_URL, "services": {}}

    code, payload = _http_json("GET", f"{ML_API_URL}/health", timeout=5.0)
    health["services"]["fastapi"] = {"status_code": code, "body": payload, "ok": code == 200}

    code, payload = _http_json("GET", f"{ML_API_URL}/model-info", timeout=5.0)
    health["model"] = {"status_code": code, "body": payload, "ok": code == 200}

    code, payload = _http_json("GET", f"{ML_API_URL}/drift", timeout=5.0)
    health["drift"] = {
        "status_code": code,
        "body": payload if code == 200 else {"detail": payload},
        "ok": code == 200,
    }

    code, payload = _http_json("GET", f"{ML_API_URL}/mlops/status", timeout=5.0)
    health["mlops"] = {
        "status_code": code,
        "body": payload if code == 200 else {"detail": payload},
        "ok": code == 200,
    }

    drift_body = health["drift"].get("body") if isinstance(health["drift"].get("body"), dict) else {}
    overall = str(drift_body.get("overall_status", "unknown"))
    max_psi = drift_body.get("max_psi")
    health["summary"] = {
        "api_up": health["services"]["fastapi"]["ok"],
        "model_ok": health["model"]["ok"],
        "drift_status": overall,
        "max_psi": max_psi,
        "retrain_state": (
            health["mlops"]["body"].get("state")
            if isinstance(health["mlops"].get("body"), dict)
            else "unknown"
        ),
    }
    health["ok"] = bool(health["services"]["fastapi"]["ok"])
    return health


def get_campus_realtime_load() -> dict[str, Any]:
    """Fetch live campus load from HorizonX ``GET /api/state``."""
    url = f"{HORIZONX_URL}/api/state"
    code, payload = _http_json("GET", url, timeout=6.0)
    if not code or code >= 400:
        return {
            "ok": False,
            "horizonx_url": HORIZONX_URL,
            "status_code": code,
            "error": payload if isinstance(payload, dict) else {"detail": str(payload)},
        }
    body = payload if isinstance(payload, dict) else {}
    return {
        "ok": True,
        "horizonx_url": HORIZONX_URL,
        "status_code": code,
        "campus_load_kw": body.get("campus_load_kw"),
        "active_rooms": body.get("active_rooms"),
        "mqtt_ready": body.get("mqtt_ready"),
        "total_messages": body.get("total_messages"),
    }


def export_executive_audit(
    *,
    push_notion: bool = True,
    api_base: str | None = None,
    out_dir: str | None = None,
) -> dict[str, Any]:
    """POST ``/audit/generate`` on the ML API and persist the executive PDF."""
    import tempfile
    from pathlib import Path

    body: dict[str, Any] = {"push_notion": push_notion}
    if api_base:
        body["api_base"] = api_base

    url = f"{ML_API_URL}/audit/generate"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/pdf"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60.0) as resp:  # noqa: S310
            pdf_bytes = resp.read()
            status_code = resp.status
            headers = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            detail: Any = json.loads(raw) if raw.strip() else {"detail": str(exc)}
        except json.JSONDecodeError:
            detail = {"detail": raw or str(exc)}
        return {"ok": False, "status_code": exc.code, "error": detail}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status_code": 0, "error": str(exc)}

    filename = "omega_executive_audit.pdf"
    disp = headers.get("content-disposition", "")
    if "filename=" in disp:
        filename = disp.split("filename=", 1)[-1].strip('" ')

    save_dir = Path(out_dir) if out_dir else Path(tempfile.gettempdir()) / "pfe_brain_audits"
    save_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = save_dir / filename
    pdf_path.write_bytes(pdf_bytes)

    notion_ok = headers.get("x-notion-ok") == "1"
    notion_url = headers.get("x-notion-url")

    return {
        "ok": status_code == 200,
        "status_code": status_code,
        "pdf_path": str(pdf_path),
        "filename": filename,
        "pdf_size_bytes": len(pdf_bytes),
        "notion": {"ok": notion_ok, "url": notion_url},
        "push_notion": push_notion,
    }
