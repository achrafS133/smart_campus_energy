"""Executive audit report generator (PDF + optional Notion page)."""

from __future__ import annotations

import io
import json
import os
import pickle
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
NOTION_API_KEY = os.getenv("NOTION_API_KEY", "").strip()
NOTION_PARENT_PAGE_ID = os.getenv("NOTION_PARENT_PAGE_ID", "").strip()
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "").strip()
UM6P_MODEL_REGISTRY_NAME = os.getenv("UM6P_REGISTER_NAME", "um6p-lightgbm-campus").strip()

# Brand palette
_TEAL = "#0f766e"
_TEAL_DARK = "#115e59"
_CYAN = "#0891b2"
_AMBER = "#d97706"
_RED = "#dc2626"
_GREEN = "#059669"
_SLATE = "#334155"
_LIGHT = "#f0fdfa"
_WHITE = "#ffffff"
_BORDER = "#99f6e4"


def _fetch_json(url: str, timeout: float = 8.0) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Audit fetch failed for {}: {}", url, exc)
        return None


def _fetch_mlflow_production_metrics(
    model_name: str | None = None,
    stage: str = "Production",
) -> dict[str, Any] | None:
    """Fetch champion run metrics from MLflow registry when configured."""
    if not MLFLOW_TRACKING_URI:
        return None
    name = model_name or UM6P_MODEL_REGISTRY_NAME
    try:
        from mlflow.tracking import MlflowClient

        client = MlflowClient(tracking_uri=MLFLOW_TRACKING_URI)
        versions = client.get_latest_versions(name, stages=[stage])
        if not versions:
            logger.debug("No MLflow version for {} stage {}", name, stage)
            return None
        mv = versions[0]
        run = client.get_run(mv.run_id)
        raw_metrics = dict(run.data.metrics) if run.data.metrics else {}
        metrics: dict[str, Any] = {}
        for key, val in raw_metrics.items():
            metrics[key] = val
            if key in {"WAPE_pct", "wape_pct", "test_wape", "WAPE_%"}:
                metrics.setdefault("wape", val)
            if key in {"RMSE", "rmse", "test_rmse"}:
                metrics.setdefault("rmse", val)
            if key in {"R2", "r2", "test_r2"}:
                metrics.setdefault("r2", val)
        wape = metrics.get("wape") or metrics.get("WAPE_pct") or metrics.get("WAPE_%")
        return {
            "name": mv.name,
            "version": mv.version,
            "stage": mv.current_stage,
            "run_id": mv.run_id,
            "source": "mlflow",
            "metrics": metrics,
            "wape": float(wape) if wape is not None else None,
            "rmse": metrics.get("rmse"),
            "r2": metrics.get("r2"),
        }
    except Exception as exc:  # noqa: BLE001
        logger.debug("MLflow metrics unavailable: {}", exc)
        return None


def _enrich_model_with_mlflow(model: dict[str, Any]) -> dict[str, Any]:
    """Merge MLflow Production metrics into model-info when available."""
    enriched = dict(model)
    mlflow_info = _fetch_mlflow_production_metrics(
        model_name=str(enriched.get("name") or UM6P_MODEL_REGISTRY_NAME),
        stage=str(enriched.get("stage") or "Production"),
    )
    if not mlflow_info:
        return enriched
    existing_metrics = enriched.get("metrics") if isinstance(enriched.get("metrics"), dict) else {}
    merged_metrics = {**existing_metrics, **(mlflow_info.get("metrics") or {})}
    enriched["metrics"] = merged_metrics
    enriched["mlflow"] = {
        "run_id": mlflow_info.get("run_id"),
        "version": mlflow_info.get("version"),
        "stage": mlflow_info.get("stage"),
    }
    for key in ("wape", "rmse", "r2", "version"):
        if enriched.get(key) is None and mlflow_info.get(key) is not None:
            enriched[key] = mlflow_info[key]
    return enriched


def _extract_wape(model: dict[str, Any]) -> float | None:
    """Pull WAPE from model-info / bundle metrics (many key shapes)."""
    if not isinstance(model, dict):
        return None
    metrics = model.get("metrics") if isinstance(model.get("metrics"), dict) else {}
    candidates = [
        model.get("wape"),
        model.get("WAPE_%"),
        model.get("test_wape"),
        model.get("wape_pct"),
        model.get("campus_wape"),
        metrics.get("wape"),
        metrics.get("WAPE_%"),
        metrics.get("WAPE_pct"),
        metrics.get("test_wape"),
        metrics.get("wape_pct"),
    ]
    for raw in candidates:
        if raw is None:
            continue
        try:
            return float(raw)
        except (TypeError, ValueError):
            continue

    # Fallback: read metrics from joblib/pickle bundle on disk.
    source = str(model.get("source") or "")
    if source and Path(source).is_file():
        try:
            import joblib

            bundle = joblib.load(source)
            if isinstance(bundle, dict) and isinstance(bundle.get("metrics"), dict):
                m = bundle["metrics"]
                for key in ("WAPE_%", "wape", "test_wape", "wape_pct"):
                    if key in m:
                        return float(m[key])
        except Exception:  # noqa: BLE001
            try:
                with open(source, "rb") as fh:
                    bundle = pickle.load(fh)  # noqa: S301
                if isinstance(bundle, dict) and isinstance(bundle.get("metrics"), dict):
                    m = bundle["metrics"]
                    for key in ("WAPE_%", "wape", "test_wape"):
                        if key in m:
                            return float(m[key])
            except Exception:  # noqa: BLE001
                pass

    env_wape = os.getenv("AUDIT_WAPE_PCT", "").strip()
    if env_wape:
        try:
            return float(env_wape)
        except ValueError:
            pass
    return None


def _prom_p95_and_co2(api_base: str) -> dict[str, Any]:
    """Parse /metrics for predict latency p95 and CO2 counter."""
    out: dict[str, Any] = {}
    try:
        with urllib.request.urlopen(f"{api_base.rstrip('/')}/metrics", timeout=5) as resp:  # noqa: S310
            text = resp.read().decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return out

    buckets: list[tuple[float, float]] = []
    for line in text.splitlines():
        if "predict_latency_seconds_bucket" in line and 'le="' in line:
            le_m = re.search(r'le="([^"]+)"', line)
            val_m = re.search(r"\s+([\d.eE+-]+)\s*$", line)
            if le_m and val_m and le_m.group(1) != "+Inf":
                buckets.append((float(le_m.group(1)), float(val_m.group(1))))
        if line.startswith("app_estimated_co2_saved_kg "):
            m = re.search(r"\s+([\d.eE+-]+)\s*$", line)
            if m:
                out["co2_saved_kg"] = round(float(m.group(1)), 4)
        if line.startswith("predictions_total ") or line.startswith("predictions_total{"):
            m = re.search(r"\s+([\d.eE+-]+)\s*$", line)
            if m:
                out["predictions_total"] = int(float(m.group(1)))

    if buckets:
        buckets.sort()
        total = buckets[-1][1]
        if total > 0:
            target = total * 0.95
            p95 = buckets[-1][0]
            for le, cum in buckets:
                if cum >= target:
                    p95 = le
                    break
            out["predict_latency_p95_ms"] = round(p95 * 1000, 2)
    return out


def _entsoe_from_redis() -> dict[str, Any] | None:
    try:
        import redis

        client = redis.Redis(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            decode_responses=True,
            socket_timeout=2,
        )
        raw = client.get(os.getenv("ENTSOE_REDIS_LATEST_KEY", "entsoe:grid:latest"))
        if raw:
            return json.loads(raw)
    except Exception:  # noqa: BLE001
        return None
    return None


def _energy_block(campus_kw: float | None = None) -> dict[str, Any]:
    tariff = float(os.getenv("ENERGY_TARIFF_MAD_PER_KWH", "1.10"))
    savings_pct = float(os.getenv("OPTIMIZATION_SAVINGS_PCT", "8.0"))
    # ~0.7 kg CO2 / kWh grid Morocco-ish demo factor
    co2_factor = float(os.getenv("CO2_KG_PER_KWH", "0.70"))
    kw = float(campus_kw if campus_kw is not None else os.getenv("AUDIT_CAMPUS_LOAD_KW", "120"))
    monthly_kwh = kw * 24.0 * 30.0
    monthly_cost = monthly_kwh * tariff
    monthly_savings = monthly_cost * (savings_pct / 100.0)
    monthly_co2 = (monthly_kwh * (savings_pct / 100.0)) * co2_factor
    return {
        "assumed_campus_kw": round(kw, 1),
        "tariff_mad_per_kwh": tariff,
        "optimization_savings_pct": savings_pct,
        "estimated_monthly_kwh": round(monthly_kwh, 1),
        "estimated_monthly_cost_mad": round(monthly_cost, 1),
        "estimated_monthly_savings_mad": round(monthly_savings, 1),
        "estimated_monthly_co2_saved_kg": round(monthly_co2, 1),
        "co2_factor_kg_per_kwh": co2_factor,
    }


def collect_audit_data(api_base: str = "http://127.0.0.1:8000") -> dict[str, Any]:
    """Pull live metrics from the serving API."""
    base = api_base.rstrip("/")
    health = _fetch_json(f"{base}/health") or {}
    model = _fetch_json(f"{base}/model-info") or {}
    drift = _fetch_json(f"{base}/drift")
    mlops = _fetch_json(f"{base}/mlops/status") or {}
    return assemble_audit_data(
        health=health,
        model=model,
        drift=drift if isinstance(drift, dict) else None,
        mlops=mlops,
        api_base=base,
    )


def assemble_audit_data(
    *,
    health: dict[str, Any] | None = None,
    model: dict[str, Any] | None = None,
    drift: dict[str, Any] | None = None,
    mlops: dict[str, Any] | None = None,
    api_base: str = "http://127.0.0.1:8000",
) -> dict[str, Any]:
    """Build the audit payload from in-process snapshots."""
    health = health or {}
    model = _enrich_model_with_mlflow(model or {})
    mlops = mlops or {}

    max_psi = None
    drift_status = "unavailable"
    if isinstance(drift, dict):
        max_psi = drift.get("max_psi")
        drift_status = drift.get("overall_status", "unknown")

    wape = _extract_wape(model)
    prom = _prom_p95_and_co2(api_base)
    entsoe = _entsoe_from_redis()
    energy = _energy_block()

    # Prefer live Prometheus CO2 when available; else use monthly estimate.
    co2_display = prom.get("co2_saved_kg")
    if co2_display is None:
        co2_display = energy.get("estimated_monthly_co2_saved_kg")

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "report_title": "OMEGA OS Executive Audit Report",
        "campus": "UM6P Benguerir — Smart Campus Energy Digital Twin",
        "health": health,
        "model": model,
        "drift": drift if isinstance(drift, dict) else {"error": "drift unavailable"},
        "mlops": mlops,
        "entsoe": entsoe,
        "energy": energy,
        "kpis": {
            "wape": wape,
            "wape_display": f"{wape:.2f}%" if wape is not None else "n/a",
            "drift_status": drift_status,
            "max_psi": max_psi,
            "api_status": health.get("status") or ("up" if health.get("model_loaded") else "down"),
            "retrain_state": mlops.get("state", "idle"),
            "model_name": model.get("name") or health.get("model_name") or "um6p-lightgbm-campus",
            "model_stage": model.get("stage") or health.get("model_stage") or "Production",
            "n_features": model.get("n_features") or 23,
            "anomaly_loaded": health.get("anomaly_loaded"),
            "rmse": model.get("rmse") or (model.get("metrics") or {}).get("RMSE"),
            "r2": model.get("r2") or (model.get("metrics") or {}).get("R2"),
            "mlflow_run_id": (model.get("mlflow") or {}).get("run_id"),
            "predict_latency_p95_ms": prom.get("predict_latency_p95_ms"),
            "predictions_total": prom.get("predictions_total"),
            "co2_saved_kg": co2_display,
            "monthly_savings_mad": energy.get("estimated_monthly_savings_mad"),
        },
    }


def build_audit_pdf(data: dict[str, Any]) -> bytes:
    """Render a stylized executive PDF with ReportLab (fallback to minimal PDF)."""
    try:
        return _build_reportlab_pdf(data)
    except Exception as exc:  # noqa: BLE001
        logger.warning("ReportLab PDF failed ({}), using minimal fallback", exc)
        return _build_minimal_pdf(data)


def _status_color(status: str):
    from reportlab.lib import colors

    s = (status or "").lower()
    if s in {"healthy", "ok", "active", "none", "nominal", "success", "production"}:
        return colors.HexColor(_GREEN)
    if s in {"moderate", "warning", "idle", "running"}:
        return colors.HexColor(_AMBER)
    if s in {"significant", "failed", "down", "anomaly", "error"}:
        return colors.HexColor(_RED)
    return colors.HexColor(_SLATE)


def _fmt(v: Any, suffix: str = "", digits: int = 2) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.{digits}f}{suffix}"
    return f"{v}{suffix}"


def _build_reportlab_pdf(data: dict[str, Any]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm, mm
    from reportlab.platypus import (
        HRFlowable,
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.6 * cm,
        title="OMEGA OS Executive Audit",
        author="Smart Campus Energy — PFE UM6P",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "OmegaTitle",
        parent=styles["Title"],
        textColor=colors.white,
        fontSize=22,
        leading=26,
        alignment=TA_CENTER,
        spaceAfter=2,
        fontName="Helvetica-Bold",
    )
    subtitle = ParagraphStyle(
        "OmegaSub",
        parent=styles["Normal"],
        textColor=colors.HexColor("#ccfbf1"),
        fontSize=10,
        alignment=TA_CENTER,
        spaceAfter=2,
    )
    meta = ParagraphStyle(
        "OmegaMeta",
        parent=styles["Normal"],
        textColor=colors.HexColor("#99f6e4"),
        fontSize=8,
        alignment=TA_CENTER,
        spaceAfter=0,
    )
    h_style = ParagraphStyle(
        "OmegaH",
        parent=styles["Heading2"],
        textColor=colors.HexColor(_TEAL_DARK),
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
        fontName="Helvetica-Bold",
    )
    body = ParagraphStyle(
        "OmegaBody",
        parent=styles["BodyText"],
        textColor=colors.HexColor(_SLATE),
        fontSize=9,
        leading=12,
        spaceAfter=4,
    )
    exec_style = ParagraphStyle(
        "OmegaExec",
        parent=styles["BodyText"],
        textColor=colors.HexColor(_SLATE),
        fontSize=9.5,
        leading=13,
        spaceAfter=6,
        leftIndent=4,
        rightIndent=4,
    )
    foot = ParagraphStyle(
        "OmegaFoot",
        parent=styles["Normal"],
        textColor=colors.HexColor("#64748b"),
        fontSize=7.5,
        alignment=TA_CENTER,
    )

    kpis = data.get("kpis", {})
    energy = data.get("energy", {})
    drift = data.get("drift", {})
    model = data.get("model", {})
    mlops = data.get("mlops", {})
    entsoe = data.get("entsoe") or {}
    health = data.get("health", {})

    drift_status = str(kpis.get("drift_status", "unknown"))
    wape = kpis.get("wape")
    max_psi = kpis.get("max_psi")
    gen_at = str(data.get("generated_at", ""))[:19].replace("T", " ") + " UTC"

    # Executive summary text
    if drift_status == "significant":
        verdict = (
            f"<b>Action required.</b> Feature drift is <b>significant</b> "
            f"(max PSI {_fmt(max_psi, digits=3)}). Retrain the campus forecast model "
            f"and rebuild the drift baseline before the next promotion gate."
        )
    elif drift_status == "moderate":
        verdict = (
            f"<b>Monitor closely.</b> Moderate drift detected "
            f"(max PSI {_fmt(max_psi, digits=3)}). Keep Production champion; "
            f"schedule a dry-run retrain review."
        )
    else:
        verdict = (
            "<b>System nominal.</b> No significant drift. Production LightGBM champion "
            "remains valid; continue closed-loop monitoring."
        )

    wape_line = (
        f"Champion WAPE is <b>{_fmt(wape, '%')}</b> (gate &lt; 3%)."
        if wape is not None
        else "Champion WAPE unavailable from model-info — verify artifact metrics."
    )

    story: list[Any] = []

    # ── Cover banner ─────────────────────────────────────────────────────────
    banner = Table(
        [
            [Paragraph("OMEGA OS", title_style)],
            [Paragraph("Executive Energy &amp; MLOps Audit", subtitle)],
            [Paragraph(data.get("campus", "UM6P Benguerir"), subtitle)],
            [Paragraph(f"Generated {gen_at}", meta)],
        ],
        colWidths=[18 * cm],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(_TEAL_DARK)),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("BOX", (0, 0), (-1, -1), 0, colors.HexColor(_TEAL_DARK)),
                ("ROUNDEDCORNERS", [4, 4, 4, 4]),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 8 * mm))

    # ── KPI scorecards (2x3) ─────────────────────────────────────────────────
    story.append(Paragraph("1. Executive KPI Dashboard", h_style))

    def _card(label: str, value: str, accent: str) -> Table:
        inner = Table(
            [
                [Paragraph(f"<font color='{accent}'><b>{label}</b></font>", body)],
                [
                    Paragraph(
                        f"<font size='14' color='{_TEAL_DARK}'><b>{value}</b></font>",
                        ParagraphStyle("cardv", parent=body, alignment=TA_LEFT, fontSize=13),
                    )
                ],
            ],
            colWidths=[5.7 * cm],
        )
        inner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(_LIGHT)),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(accent)),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        return inner

    drift_accent = _GREEN if drift_status in {"none", "nominal"} else (
        _AMBER if drift_status == "moderate" else _RED
    )
    api_ok = str(kpis.get("api_status", "")).lower() in {"healthy", "up", "true", "1"}
    cards = Table(
        [
            [
                _card("Model WAPE", kpis.get("wape_display", "n/a"), _CYAN),
                _card("Drift status", drift_status, drift_accent),
                _card("Max PSI", _fmt(max_psi, digits=3), drift_accent),
            ],
            [
                _card(
                    "API / Serving",
                    "healthy" if api_ok else str(kpis.get("api_status")),
                    _GREEN if api_ok else _RED,
                ),
                _card(
                    "Latency p95",
                    (
                        f"{kpis.get('predict_latency_p95_ms')} ms"
                        if kpis.get("predict_latency_p95_ms") is not None
                        else "n/a"
                    ),
                    _CYAN,
                ),
                _card(
                    "Monthly savings",
                    f"{_fmt(kpis.get('monthly_savings_mad'), digits=0)} MAD",
                    _GREEN,
                ),
            ],
        ],
        colWidths=[6.0 * cm, 6.0 * cm, 6.0 * cm],
    )
    cards.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
    story.append(cards)
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("2. Executive Summary", h_style))
    story.append(
        Paragraph(
            f"{verdict}<br/><br/>"
            f"{wape_line} Model <b>{kpis.get('model_name')}</b> "
            f"stage <b>{kpis.get('model_stage')}</b> · "
            f"{kpis.get('n_features')} features · "
            f"Anomaly IF: <b>{'loaded' if kpis.get('anomaly_loaded') else 'n/a'}</b> · "
            f"Retrain loop: <b>{kpis.get('retrain_state')}</b>.",
            exec_style,
        )
    )

    # ── Model & serving ──────────────────────────────────────────────────────
    story.append(Paragraph("3. Model &amp; Serving Inventory", h_style))
    inv_rows = [
        ["Field", "Value"],
        ["Model name", str(kpis.get("model_name"))],
        ["Stage / version", f"{kpis.get('model_stage')} / {model.get('version', 'bundled')}"],
        ["Features", str(kpis.get("n_features"))],
        ["WAPE", kpis.get("wape_display", "n/a")],
        ["Predictions (session)", str(kpis.get("predictions_total") or "n/a")],
        ["Telemetry loop", str(health.get("telemetry_loop", "n/a"))],
        ["Artifact", str(model.get("source", ""))[:70]],
    ]
    inv = Table(inv_rows, colWidths=[5 * cm, 13 * cm])
    inv.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_TEAL)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor(_BORDER)),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor(_LIGHT), colors.white]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(inv)

    # ── Drift table ──────────────────────────────────────────────────────────
    story.append(Paragraph("4. Feature Drift Monitor (PSI)", h_style))
    story.append(
        Paragraph(
            "PSI thresholds: &lt; 0.10 none · 0.10-0.25 moderate · >= 0.25 significant. "
            "Closed-loop retrain triggers at PSI >= 0.25.",
            body,
        )
    )
    if isinstance(drift, dict) and isinstance(drift.get("features"), dict):
        feat_rows = [["Feature", "PSI", "Status"]]
        for name, sc in sorted(
            (drift.get("features") or {}).items(),
            key=lambda kv: float((kv[1] or {}).get("psi") or 0),
            reverse=True,
        ):
            feat_rows.append(
                [
                    str(name),
                    _fmt((sc or {}).get("psi"), digits=4),
                    str((sc or {}).get("status", "")),
                ]
            )
        ft = Table(feat_rows, colWidths=[8 * cm, 4 * cm, 6 * cm])
        style_cmds: list[Any] = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_CYAN)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]
        for i, row in enumerate(feat_rows[1:], start=1):
            style_cmds.append(("TEXTCOLOR", (2, i), (2, i), _status_color(row[2])))
            style_cmds.append(("FONTNAME", (2, i), (2, i), "Helvetica-Bold"))
        ft.setStyle(TableStyle(style_cmds))
        story.append(ft)
    else:
        story.append(Paragraph("Drift monitor unavailable or disabled.", body))

    # ── Energy / ROI ─────────────────────────────────────────────────────────
    story.append(Paragraph("5. Energy, Financial ROI &amp; CO2", h_style))
    e_rows = [
        ["Metric", "Value"],
        ["Assumed campus load", f"{energy.get('assumed_campus_kw')} kW"],
        ["Tariff", f"{energy.get('tariff_mad_per_kwh')} MAD/kWh"],
        ["Optimization target", f"{energy.get('optimization_savings_pct')}%"],
        ["Est. monthly consumption", f"{energy.get('estimated_monthly_kwh')} kWh"],
        ["Est. monthly cost", f"{energy.get('estimated_monthly_cost_mad')} MAD"],
        ["Est. monthly savings", f"{energy.get('estimated_monthly_savings_mad')} MAD"],
        [
            "Est. monthly CO2 avoided",
            f"{energy.get('estimated_monthly_co2_saved_kg')} kg "
            f"(@ {energy.get('co2_factor_kg_per_kwh')} kg/kWh)",
        ],
        [
            "Runtime CO2 counter",
            f"{kpis.get('co2_saved_kg')} kg" if kpis.get("co2_saved_kg") is not None else "n/a",
        ],
    ]
    et = Table(e_rows, colWidths=[7 * cm, 11 * cm])
    et.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_GREEN)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#a7f3d0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#ecfdf5"), colors.white]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("BACKGROUND", (0, 6), (-1, 6), colors.HexColor("#d1fae5")),
                ("FONTNAME", (0, 6), (-1, 6), "Helvetica-Bold"),
            ]
        )
    )
    story.append(et)

    # ── ENTSO-E ──────────────────────────────────────────────────────────────
    story.append(Paragraph("6. External Grid Context (ENTSO-E)", h_style))
    if entsoe:
        story.append(
            Paragraph(
                f"Domain <b>{entsoe.get('domain_code', 'n/a')}</b> · "
                f"Load <b>{_fmt(entsoe.get('value'), ' MW', 1)}</b> · "
                f"Event <b>{str(entsoe.get('event_ts', ''))[:19]}</b> · "
                f"Source Redis <font face='Courier'>entsoe:grid:latest</font>",
                body,
            )
        )
    else:
        story.append(
            Paragraph(
                "No ENTSO-E cache in Redis. Run "
                "<font face='Courier'>python -m src.ingestion.entsoe_worker --once</font>.",
                body,
            )
        )

    # ── MLOps ────────────────────────────────────────────────────────────────
    story.append(Paragraph("7. Closed-Loop MLOps Status", h_style))
    state_hex = {
        "idle": _SLATE,
        "running": _AMBER,
        "success": _GREEN,
        "failed": _RED,
    }.get(str(mlops.get("state", "idle")).lower(), _SLATE)
    story.append(
        Paragraph(
            f"State: <b><font color='{state_hex}'>{mlops.get('state', 'idle')}</font></b><br/>"
            f"Message: {mlops.get('message') or 'No retrain activity'}<br/>"
            f"Source: {mlops.get('source') or '-'} · "
            f"Reason: {mlops.get('reason') or '-'}",
            body,
        )
    )

    # ── Recommendations ──────────────────────────────────────────────────────
    story.append(Paragraph("8. Recommendations", h_style))
    recs: list[str] = []
    if drift_status == "significant":
        recs.append(
            "Trigger closed-loop retrain "
            "(<font face='Courier'>drift_retrain_loop.py</font>) and refresh PSI baseline."
        )
    elif drift_status == "moderate":
        recs.append("Increase monitoring cadence; prepare retrain if PSI crosses 0.25.")
    else:
        recs.append("Keep Production champion; continue PSI + anomaly-rate monitoring.")
    recs.append("Enforce WAPE gate &lt; 3% before any MLflow Production promotion.")
    recs.append("Keep Slack webhook + GitLab pipeline trigger armed for autonomous remediation.")
    recs.append("Publish daily executive audit to Notion for jury / stakeholder traceability.")
    for r in recs:
        story.append(Paragraph(f"- {r}", body))

    story.append(Spacer(1, 8 * mm))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor(_BORDER)))
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            "Confidential — PFE Smart Campus Energy · OMEGA OS Command Center · UM6P Benguerir",
            foot,
        )
    )

    def _footer(canvas, _doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#94a3b8"))
        canvas.setFont("Helvetica", 7)
        canvas.drawString(1.6 * cm, 1.0 * cm, "OMEGA OS · Executive Audit")
        canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {_doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


def _build_minimal_pdf(data: dict[str, Any]) -> bytes:
    """Tiny valid PDF without ReportLab (ASCII-safe)."""
    text = (
        f"OMEGA OS Executive Audit\\n"
        f"Generated: {data.get('generated_at')}\\n"
        f"KPIs: {json.dumps(data.get('kpis', {}))}\\n"
        f"Energy: {json.dumps(data.get('energy', {}))}\\n"
    )
    safe = text.replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 11 Tf 50 750 Td ({safe[:1200]}) Tj ET"
    objects = [
        "1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
        "2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
        "3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj\n",
        f"4 0 obj<< /Length {len(stream)} >>stream\n{stream}\nendstream\nendobj\n",
        "5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj.encode("latin-1", errors="replace"))
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(
        f"trailer<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    )
    return bytes(out)


def publish_to_notion(data: dict[str, Any]) -> dict[str, Any]:
    """Create a Notion page under NOTION_PARENT_PAGE_ID when configured."""
    if not NOTION_API_KEY or not NOTION_PARENT_PAGE_ID:
        return {
            "ok": False,
            "skipped": True,
            "reason": "Set NOTION_API_KEY and NOTION_PARENT_PAGE_ID to enable Notion sync",
        }
    try:
        from notion_client import Client  # type: ignore[import-untyped]

        client = Client(auth=NOTION_API_KEY)
        kpis = data.get("kpis", {})
        energy = data.get("energy", {})
        title = f"OMEGA Audit — {data.get('generated_at', '')[:10]}"
        children = [
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"type": "text", "text": {"content": "KPIs"}}]},
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "type": "text",
                            "text": {
                                "content": (
                                    f"WAPE={kpis.get('wape_display')} · drift={kpis.get('drift_status')} · "
                                    f"PSI={kpis.get('max_psi')} · savings={kpis.get('monthly_savings_mad')} MAD"
                                )[:1900]
                            },
                        }
                    ]
                },
            },
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [{"type": "text", "text": {"content": "Energy savings"}}]
                },
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "type": "text",
                            "text": {
                                "content": (
                                    f"Monthly savings ≈ {energy.get('estimated_monthly_savings_mad')} MAD · "
                                    f"CO2 ≈ {energy.get('estimated_monthly_co2_saved_kg')} kg"
                                )[:1900]
                            },
                        }
                    ]
                },
            },
        ]
        page = client.pages.create(
            parent={"page_id": NOTION_PARENT_PAGE_ID},
            properties={
                "title": {
                    "title": [{"type": "text", "text": {"content": title}}],
                },
            },
            children=children,
        )
        return {"ok": True, "page_id": page.get("id"), "url": page.get("url")}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Notion publish failed: {}", exc)
        return {"ok": False, "error": str(exc)}


def generate_audit(
    api_base: str = "http://127.0.0.1:8000",
    *,
    push_notion: bool = True,
    out_dir: Path | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Collect metrics, build PDF, optionally sync Notion; return paths + metadata."""
    payload = data if data is not None else collect_audit_data(api_base)
    pdf = build_audit_pdf(payload)
    notion = publish_to_notion(payload) if push_notion else {"ok": False, "skipped": True}

    saved_path = None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        path = out_dir / f"omega_executive_audit_{stamp}.pdf"
        path.write_bytes(pdf)
        saved_path = str(path)

    return {
        "data": payload,
        "pdf_bytes": pdf,
        "pdf_path": saved_path,
        "notion": notion,
        "filename": "omega_executive_audit.pdf",
    }
