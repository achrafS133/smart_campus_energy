"""Campus daily energy report — consumption, budget, savings (jumeau numerique UM6P)."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from pfe_brain.config import Settings, get_settings


def _load_timeline(root: Path) -> list[dict[str, str]]:
    candidates = [
        root / "data" / "um6p_hourly_timeline.csv",
        root / "apps" / "iot-edge" / "data" / "um6p_hourly_timeline.csv",
    ]
    for path in candidates:
        if not path.exists():
            continue
        with path.open(encoding="utf-8", errors="replace") as fh:
            return list(csv.DictReader(fh))
    return []


def _f(row: dict[str, str], key: str) -> float:
    try:
        return float(row.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


def _load_ml_metrics(root: Path) -> dict:
    path = root / "platform" / "eda" / "model_comparison_metrics.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def build_campus_report(
    settings: Settings | None = None,
    *,
    question: str = "",
    answer: str = "",
    citations: list[dict] | None = None,
    model: str = "",
    task_type: str = "",
    critic_verdict: str = "",
    grounded: bool = True,
) -> dict:
    settings = settings or get_settings()
    root = settings.repo_root
    rows = _load_timeline(root)

    tariff = getattr(settings, "energy_tariff_mad_per_kwh", 1.10)
    savings_pct = getattr(settings, "optimization_savings_pct", 8.0)

    last24 = rows[-24:] if len(rows) >= 24 else rows
    last168 = rows[-168:] if len(rows) >= 168 else rows

    kwh_24h = sum(_f(r, "campus_load_kw") for r in last24)
    kwh_7d = sum(_f(r, "campus_load_kw") for r in last168)
    peak_kw = max((_f(r, "campus_load_kw") for r in last24), default=0.0)
    avg_temp = (
        sum(_f(r, "temperature_c") for r in last24) / len(last24) if last24 else 0.0
    )
    avg_humidity = (
        sum(_f(r, "relative_humidity_pct") for r in last24) / len(last24) if last24 else 0.0
    )

    period_end = last24[-1].get("date", "") if last24 else ""
    period_label = f"24h se terminant le {period_end}" if period_end else "Dernieres 24h jumeau"

    cost_24h_mad = round(kwh_24h * tariff, 2)
    cost_7d_mad = round(kwh_7d * tariff, 2)
    monthly_est_mad = round((kwh_7d / 7) * 30 * tariff, 2)
    annual_est_mad = round(sum(_f(r, "campus_load_kw") for r in rows) / max(len(rows) / 24 / 365, 1) * 365 * tariff, 2) if rows else 0

    savings_kwh_24h = round(kwh_24h * savings_pct / 100, 1)
    savings_mad_24h = round(savings_kwh_24h * tariff, 2)
    savings_mad_month = round((kwh_7d / 7) * 30 * savings_pct / 100 * tariff, 2)

    metrics = _load_ml_metrics(root)
    prod_model = "XGBoost"
    prod_mape = "~8 %"
    baseline_mape = "7,5 %"
    for m in metrics.get("models", []):
        name = m.get("model", "")
        if "Persistence" in name:
            baseline_mape = f"{m.get('MAPE', 7.5):.1f} %"
        if "XGBoost" in name and "prod" not in name.lower():
            prod_mape = f"{m.get('MAPE', 11):.1f} % (CV)"

    buildings = [
        {"id": "GU", "kwh_est": 1_250_000, "anomalies": 1018},
        {"id": "School of Science", "kwh_est": 1_150_000, "anomalies": 2226},
        {"id": "School of Engineering", "kwh_est": 1_100_000, "anomalies": 1504},
    ]

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "title": "Rapport energetique campus — UM6P Benguerir",
        "subtitle": "Jumeau numerique ASHRAE · Smart Campus Energy PFE",
        "period": period_label,
        "disclaimer": (
            "Donnees issues du jumeau numerique (profils ASHRAE cyclés + meteo Benguerir). "
            "Non substitut aux compteurs reels campus."
        ),
        "energy": {
            "consumption_kwh_24h": round(kwh_24h, 1),
            "consumption_kwh_7d": round(kwh_7d, 1),
            "peak_kw_24h": round(peak_kw, 1),
            "avg_temperature_c": round(avg_temp, 1),
            "avg_humidity_pct": round(avg_humidity, 1),
            "total_timeline_kwh": round(sum(_f(r, "campus_load_kw") for r in rows), 0) if rows else 0,
            "hours_in_timeline": len(rows),
        },
        "budget": {
            "tariff_mad_per_kwh": tariff,
            "cost_mad_24h": cost_24h_mad,
            "cost_mad_7d": cost_7d_mad,
            "monthly_estimate_mad": monthly_est_mad,
            "annual_estimate_mad": round(annual_est_mad, 0),
            "currency": "MAD",
        },
        "savings": {
            "optimization_target_pct": savings_pct,
            "savings_kwh_24h": savings_kwh_24h,
            "savings_mad_24h": savings_mad_24h,
            "savings_mad_month_est": savings_mad_month,
            "scenario": f"Optimisation HVAC / pilotage intelligent ({savings_pct} % — objectif projet)",
        },
        "ml": {
            "production_model": prod_model,
            "production_mape": prod_mape,
            "baseline_persistence_mape": baseline_mape,
            "api_predict_sample_kwh": 112.09,
        },
        "buildings": buildings,
        "conclusion": {
            "question": question,
            "answer": answer,
            "task_type": task_type,
            "model": model,
            "critic_verdict": critic_verdict,
            "grounded": grounded,
            "citations": citations or [],
        },
    }
