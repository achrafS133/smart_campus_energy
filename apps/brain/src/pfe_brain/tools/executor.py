"""Natural-language → tool routing for action-oriented queries."""

from __future__ import annotations

import logging
import re
from typing import Any, Callable

from pfe_brain.tools import actions

logger = logging.getLogger(__name__)

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "trigger_retrain",
        "description": "Trigger UM6P energy model retrain (FastAPI /retrain or GitLab pipeline).",
        "parameters": {"force": "bool", "via_gitlab": "bool"},
    },
    {
        "name": "send_slack_alert",
        "description": "Send a custom Slack/Teams/Discord webhook notification.",
        "parameters": {"message": "str"},
    },
    {
        "name": "get_system_health",
        "description": "Check FastAPI health, model info, PSI drift, and MLOps retrain status.",
        "parameters": {},
    },
    {
        "name": "get_campus_realtime_load",
        "description": "Fetch live campus load from HorizonX MQTT dashboard (/api/state).",
        "parameters": {},
    },
    {
        "name": "export_executive_audit",
        "description": "Generate executive audit PDF via ML API /audit/generate.",
        "parameters": {"push_notion": "bool", "api_base": "str", "out_dir": "str"},
    },
]

# Ordered intent matchers: (tool_name, pattern, arg_builder)
_INTENT_RULES: list[tuple[str, re.Pattern[str], Callable[[str], dict[str, Any]]]] = [
    (
        "trigger_retrain",
        re.compile(
            r"\b(retrain|ré[- ]?entraîner|re[- ]?entrainer|relance[rz]?\s+(le\s+)?modèle|"
            r"entraîne[rz]?\s+(à\s+nouveau|maintenant)|trigger\s+retrain|"
            r"lance[rz]?\s+(le\s+)?retrain|pipeline\s+retrain)\b",
            re.I,
        ),
        lambda q: {
            "force": True,
            "via_gitlab": bool(re.search(r"\bgitlab\b", q, re.I)),
        },
    ),
    (
        "send_slack_alert",
        re.compile(
            r"\b(slack|alerte|alert|notif(?:y|ication)?|webhook|"
            r"envoie[rz]?\s+(un\s+)?message|send\s+(a\s+)?(slack\s+)?(alert|message))\b",
            re.I,
        ),
        lambda q: {"message": _extract_slack_message(q)},
    ),
    (
        "get_system_health",
        re.compile(
            r"\b(health|santé|sante|status|statut|drift|psi|mlflow|"
            r"pipeline\s+health|état\s+du\s+système|etat\s+du\s+systeme|"
            r"system\s+health|check\s+(the\s+)?system)\b",
            re.I,
        ),
        lambda _q: {},
    ),
    (
        "get_campus_realtime_load",
        re.compile(
            r"\b(horizonx|campus\s+load|charge\s+campus|real[- ]?time\s+load|"
            r"mqtt\s+ready|live\s+load|capteurs?\s+live|streaming\s+campus)\b",
            re.I,
        ),
        lambda _q: {},
    ),
    (
        "export_executive_audit",
        re.compile(
            r"\b(executive\s+audit|audit\s+report|rapport\s+audit|"
            r"génère[rz]?\s+(le\s+)?audit|generate\s+audit|export\s+audit|"
            r"pdf\s+audit|omega\s+audit)\b",
            re.I,
        ),
        lambda q: {
            "push_notion": not bool(re.search(r"\b(no\s+notion|sans\s+notion|skip\s+notion)\b", q, re.I)),
        },
    ),
]


def _extract_slack_message(query: str) -> str:
    """Pull a quoted message if present; otherwise use a sanitized remainder."""
    m = re.search(r"[«\"'](.+?)[»\"']", query)
    if m:
        return m.group(1).strip()
    cleaned = re.sub(
        r"\b(envoie[rz]?|send|slack|alerte|alert|notif(?:y|ication)?|webhook|un|une|a|the|message)\b",
        "",
        query,
        flags=re.I,
    ).strip(" :,-")
    return cleaned or f"OMEGA OS alert from Campus Energy Advisor: {query[:240]}"


def detect_tools(query: str) -> list[tuple[str, dict[str, Any]]]:
    """Return ordered (tool_name, kwargs) matches for a natural-language query."""
    hits: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()
    for name, pattern, builder in _INTENT_RULES:
        if name in seen:
            continue
        if pattern.search(query):
            hits.append((name, builder(query)))
            seen.add(name)
    return hits


def _dispatch(name: str, kwargs: dict[str, Any]) -> dict[str, Any]:
    if name == "trigger_retrain":
        return actions.trigger_retrain(**kwargs)
    if name == "send_slack_alert":
        return actions.send_slack_alert(**kwargs)
    if name == "get_system_health":
        return actions.get_system_health()
    if name == "get_campus_realtime_load":
        return actions.get_campus_realtime_load()
    if name == "export_executive_audit":
        return actions.export_executive_audit(**kwargs)
    return {"ok": False, "error": f"unknown tool: {name}"}


def execute_tools_for_query(query: str) -> dict[str, Any]:
    """Detect and execute tools; return a structured result for the planner context."""
    planned = detect_tools(query)
    if not planned:
        return {"triggered": False, "tools": [], "results": []}

    results: list[dict[str, Any]] = []
    for name, kwargs in planned:
        logger.info("Tool call: %s(%s)", name, kwargs)
        try:
            out = _dispatch(name, kwargs)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Tool %s failed", name)
            out = {"ok": False, "error": str(exc)}
        results.append({"tool": name, "args": kwargs, "result": out})

    return {"triggered": True, "tools": [r["tool"] for r in results], "results": results}


def format_tool_context(payload: dict[str, Any]) -> str:
    """Human-readable block injected into the LLM context window."""
    if not payload.get("triggered"):
        return ""
    lines = ["## Tool execution results (action-oriented agent)\n"]
    for item in payload.get("results", []):
        lines.append(f"### `{item.get('tool')}`")
        lines.append(f"Args: `{item.get('args')}`")
        lines.append(f"Result:\n```json\n{_safe_json(item.get('result'))}\n```\n")
    return "\n".join(lines)


def _safe_json(obj: Any) -> str:
    try:
        return json_dumps(obj)
    except Exception:  # noqa: BLE001
        return str(obj)


def json_dumps(obj: Any) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False, indent=2, default=str)
