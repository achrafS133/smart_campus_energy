"""In-process MLOps retrain status (shared by /retrain, /mlops/status, SSE)."""

from __future__ import annotations

import threading
import time
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Callable

_lock = threading.Lock()
_subscribers: list[Callable[[dict[str, Any]], None]] = []

_STATE: dict[str, Any] = {
    "state": "idle",  # idle | running | success | failed
    "reason": "",
    "source": "",
    "started_at": None,
    "finished_at": None,
    "message": "No retrain activity",
    "nodes": {
        "lgbm": "idle",
        "fastapi": "idle",
        "mlflow": "idle",
    },
    "updated_at": datetime.now(UTC).isoformat(),
}


def get_status() -> dict[str, Any]:
    with _lock:
        return deepcopy(_STATE)


def _publish(snapshot: dict[str, Any]) -> None:
    for cb in list(_subscribers):
        try:
            cb(snapshot)
        except Exception:  # noqa: BLE001
            pass


def subscribe(callback: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
    with _lock:
        _subscribers.append(callback)

    def _unsub() -> None:
        with _lock:
            if callback in _subscribers:
                _subscribers.remove(callback)

    return _unsub


def set_status(
    state: str,
    *,
    reason: str = "",
    source: str = "",
    message: str = "",
    node_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Update retrain lifecycle and derived node colors for OMEGA OS."""
    now = datetime.now(UTC).isoformat()
    with _lock:
        _STATE["state"] = state
        _STATE["reason"] = reason
        if source:
            _STATE["source"] = source
        if message:
            _STATE["message"] = message
        _STATE["updated_at"] = now

        if state == "running":
            _STATE["started_at"] = now
            _STATE["finished_at"] = None
            # Red/warning while retraining.
            _STATE["nodes"] = {"lgbm": "anomaly", "fastapi": "warning", "mlflow": "warning"}
        elif state == "success":
            _STATE["finished_at"] = now
            _STATE["nodes"] = {"lgbm": "active", "fastapi": "active", "mlflow": "active"}
        elif state == "failed":
            _STATE["finished_at"] = now
            _STATE["nodes"] = {"lgbm": "anomaly", "fastapi": "warning", "mlflow": "offline"}
        elif state == "idle":
            _STATE["nodes"] = {"lgbm": "idle", "fastapi": "idle", "mlflow": "idle"}

        if node_override:
            _STATE["nodes"].update(node_override)

        snap = deepcopy(_STATE)
    _publish(snap)
    return snap


def mark_running(reason: str, source: str = "api") -> dict[str, Any]:
    return set_status(
        "running",
        reason=reason,
        source=source,
        message=f"Retrain in progress ({reason})",
    )


def mark_success(message: str = "Retrain completed") -> dict[str, Any]:
    return set_status("success", message=message)


def mark_failed(message: str = "Retrain failed") -> dict[str, Any]:
    return set_status("failed", message=message)


def wait_until_idle(timeout: float = 0.0) -> bool:
    """Optional helper for tests; returns True if idle/success/failed."""
    deadline = time.time() + timeout if timeout else None
    while True:
        st = get_status()["state"]
        if st != "running":
            return True
        if deadline is not None and time.time() >= deadline:
            return False
        time.sleep(0.05)
