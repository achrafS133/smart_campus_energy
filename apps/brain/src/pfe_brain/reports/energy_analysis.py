"""Contextual energy analysis — time/department parsing, loss, charts, recommendations."""

from __future__ import annotations

import base64
import csv
import io
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pfe_brain.config import Settings, get_settings

_CHART_CACHE: dict[str, bytes] = {}

BRANDING = {
    "author": "Achraf ER-RAHOUTI",
    "project": "Smart Campus Energy",
    "product": "Campus Energy Advisor",
    "institutions": "UMI Meknès · UM6P Benguerir",
    "academic_year": "2025–2026",
    "campus": "UM6P Benguerir",
}

DEPARTMENTS: dict[str, dict] = {
    "gu": {
        "id": "GU",
        "label": "GU (Grand U)",
        "share": 8 / 22,
        "load_column": "gu_load_kw",
        "anomalies": 1018,
        "annual_kwh_est": 1_250_000,
    },
    "science": {
        "id": "School of Science",
        "label": "School of Science",
        "share": 8 / 22,
        "load_column": "science_load_kw",
        "anomalies": 2226,
        "annual_kwh_est": 1_150_000,
    },
    "engineering": {
        "id": "School of Engineering",
        "label": "School of Engineering",
        "share": 6 / 22,
        "load_column": "engineering_load_kw",
        "anomalies": 1504,
        "annual_kwh_est": 1_100_000,
    },
}

TIME_SLOTS: dict[str, tuple[int, int, str]] = {
    "matin": (6, 12, "Matin (06h–12h)"),
    "apres-midi": (12, 18, "Après-midi (12h–18h)"),
    "apres midi": (12, 18, "Après-midi (12h–18h)"),
    "soir": (18, 22, "Soirée (18h–22h)"),
    "soiree": (18, 22, "Soirée (18h–22h)"),
    "nuit": (22, 6, "Nuit (22h–06h)"),
    "midi": (11, 14, "Midi (11h–14h)"),
}

MONTHS_FR: dict[str, int] = {
    "janvier": 1,
    "fevrier": 2,
    "février": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "aout": 8,
    "août": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "decembre": 12,
    "décembre": 12,
}

MONTHS_FR_NAMES = {
    1: "janvier",
    2: "février",
    3: "mars",
    4: "avril",
    5: "mai",
    6: "juin",
    7: "juillet",
    8: "août",
    9: "septembre",
    10: "octobre",
    11: "novembre",
    12: "décembre",
}


def _iso_date(year: int, month: int, day: int) -> str:
    return f"{year:04d}-{month:02d}-{day:02d}"


def _french_date_label(iso_date: str) -> str:
    try:
        y, m, d = iso_date.split("-")
        return f"{int(d)} {MONTHS_FR_NAMES.get(int(m), m)} {y}"
    except (ValueError, KeyError):
        return iso_date


def parse_target_date(query: str, default_year: int = 2025) -> str | None:
    """Extract YYYY-MM-DD from French/ISO date phrases in the query."""
    q = query.lower().replace("–", "-").replace("—", "-")
    q = q.replace("février", "fevrier").replace("décembre", "decembre").replace("août", "aout")

    year_in_q = re.search(r"\b(20\d{2})\b", q)
    if year_in_q:
        default_year = int(year_in_q.group(1))

    iso = re.search(r"\b(20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b", q)
    if iso:
        return _iso_date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))

    dmy = re.search(
        r"\b(0?[1-9]|[12]\d|3[01])[/\-.](0?[1-9]|1[0-2])[/\-.](20\d{2})\b",
        q,
    )
    if dmy:
        return _iso_date(int(dmy.group(3)), int(dmy.group(2)), int(dmy.group(1)))

    dmy_short = re.search(r"\b(0?[1-9]|[12]\d|3[01])[/\-.](0?[1-9]|1[0-2])\b", q)
    if dmy_short:
        return _iso_date(default_year, int(dmy_short.group(2)), int(dmy_short.group(1)))

    fr_full = re.search(
        r"\b(?:le|du|la|l'|d')?\s*(0?[1-9]|[12]\d|3[01])\s+"
        r"(janvier|fevrier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)"
        r"\s+(20\d{2})\b",
        q,
    )
    if fr_full:
        day = int(fr_full.group(1))
        month = MONTHS_FR.get(fr_full.group(2).replace("é", "e").replace("è", "e"), 0)
        year = int(fr_full.group(3))
        if month:
            return _iso_date(year, month, day)

    fr_day_month = re.search(
        r"\b(?:le|du|la|l'|d')?\s*(0?[1-9]|[12]\d|3[01])\s+"
        r"(janvier|fevrier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)\b",
        q,
    )
    if fr_day_month:
        day = int(fr_day_month.group(1))
        month_key = fr_day_month.group(2).replace("é", "e").replace("è", "e")
        month = MONTHS_FR.get(month_key) or MONTHS_FR.get(fr_day_month.group(2))
        if month:
            return _iso_date(default_year, month, day)

    return None


def date_label_for_query(query: str) -> tuple[str | None, str | None]:
    iso = parse_target_date(query)
    if not iso:
        return None, None
    return iso, _french_date_label(iso)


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


def _hour(row: dict[str, str]) -> int:
    try:
        return int(row.get("hour") or 0)
    except (TypeError, ValueError):
        return 0


def _row_load_kw(row: dict[str, str], dept: dict | None = None) -> float:
    if dept:
        col = dept.get("load_column")
        if col and row.get(col) not in (None, ""):
            return _f(row, col)
        return _f(row, "campus_load_kw") * dept.get("share", 1.0)
    return _f(row, "campus_load_kw")


def parse_department(query: str) -> dict | None:
    q = query.lower()
    if re.search(r"\bgu\b|grand u|grand-u", q):
        return DEPARTMENTS["gu"]
    if re.search(r"school of science|facult[eé] des sciences|departement.*science|d[eé]partement.*science", q):
        return DEPARTMENTS["science"]
    if re.search(r"school of engineering|facult[eé] d.?ing[eé]nierie|departement.*ing|d[eé]partement.*ing", q):
        return DEPARTMENTS["engineering"]
    if re.search(r"d[eé]partement|batiment|b[aâ]timent|local|salle|amphi", q):
        return DEPARTMENTS["gu"]
    return None


def parse_time_context(query: str) -> dict:
    q = query.lower()
    target_date = parse_target_date(query)
    date_label = _french_date_label(target_date) if target_date else None
    label = f"Journée du {date_label}" if date_label else "Dernières 24 heures"
    hour_filter: callable | None = None
    slot_label: str | None = None

    for key, (start, end, slot) in TIME_SLOTS.items():
        if key in q:
            slot_label = slot
            if start < end:
                hour_filter = lambda h, s=start, e=end: s <= h < e
            else:
                hour_filter = lambda h, s=start, e=end: h >= s or h < e
            break

    hour_match = re.search(r"(?:à|a|vers|around)\s*(\d{1,2})\s*h", q)
    if hour_match:
        target = int(hour_match.group(1)) % 24
        slot_label = f"Heure ciblée ({target:02d}h ± 2h)"
        hour_filter = lambda h, t=target: abs(h - t) <= 2 or abs(h - t) >= 22

    if slot_label:
        label = f"{date_label} · {slot_label}" if date_label else slot_label

    month_num = None
    if target_date:
        month_num = int(target_date.split("-")[1])
    else:
        month_match = re.search(
            r"\b(janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)\b",
            q,
        )
        if month_match:
            month_num = MONTHS_FR.get(month_match.group(1).lower())

    return {
        "label": label,
        "hour_filter": hour_filter,
        "month": month_num,
        "target_date": target_date,
        "date_label": date_label,
    }


def _filter_rows(rows: list[dict[str, str]], time_ctx: dict) -> tuple[list[dict[str, str]], str]:
    if not rows:
        return rows, ""

    note = ""
    target_date = time_ctx.get("target_date")
    hour_filter = time_ctx.get("hour_filter")
    month = time_ctx.get("month")

    if target_date:
        filtered = [r for r in rows if r.get("date") == target_date]
        if not filtered:
            available = sorted({r.get("date", "") for r in rows if r.get("date", "").startswith(target_date[:4])})
            note = (
                f"Date {target_date} absente du jumeau — fallback sur les dernieres 24h disponibles. "
                f"Dates {target_date[:4]} presentes: {len(available)} jours."
            )
            filtered = rows[-24:] if len(rows) >= 24 else rows
    else:
        filtered = rows[-168:] if len(rows) >= 168 else rows
        if month:
            filtered = [r for r in filtered if str(r.get("month", "")).lstrip("0") == str(month)]

    if hour_filter:
        filtered = [r for r in filtered if hour_filter(_hour(r))]

    min_rows = 1 if (target_date and hour_filter) else 6
    if len(filtered) < min_rows:
        if target_date and hour_filter and not note:
            note = (
                f"Fenetre horaire etroite pour {target_date} — "
                f"{len(filtered)} heure(s) disponible(s) au jumeau."
            )
        else:
            filtered = rows[-24:] if len(rows) >= 24 else rows
            if target_date and not note:
                note = "Fenetre horaire trop etroite — elargissement aux dernieres 24h."

    filtered.sort(key=lambda r: (r.get("date", ""), _hour(r)))
    return filtered, note


def _baseline_kw(rows: list[dict[str, str]], dept: dict | None = None) -> float:
    loads = sorted(_row_load_kw(r, dept) for r in rows if _row_load_kw(r, dept) > 0)
    if not loads:
        return 0.0
    idx = max(0, int(len(loads) * 0.25) - 1)
    return loads[idx]


def _compute_loss(rows: list[dict[str, str]], baseline_kw: float, dept: dict | None = None) -> dict:
    total_kwh = sum(_row_load_kw(r, dept) for r in rows)
    optimal_kwh = sum(min(_row_load_kw(r, dept), baseline_kw) for r in rows)
    loss_kwh = max(0.0, total_kwh - optimal_kwh)
    loss_pct = (loss_kwh / total_kwh * 100) if total_kwh else 0.0

    peak_row = max(rows, key=lambda r: _row_load_kw(r, dept), default={})
    peak_kw = _row_load_kw(peak_row, dept) if peak_row else 0.0
    peak_hour = _hour(peak_row)

    avg_temp = sum(_f(r, "temperature_c") for r in rows) / len(rows) if rows else 0.0
    avg_humidity = sum(_f(r, "relative_humidity_pct") for r in rows) / len(rows) if rows else 0.0

    hvac_loss = loss_kwh * (0.45 if avg_temp > 22 or avg_temp < 14 else 0.35)
    peak_loss = loss_kwh * 0.28
    standby_loss = loss_kwh * 0.17
    anomaly_loss = loss_kwh * 0.10

    return {
        "total_kwh": round(total_kwh, 1),
        "optimal_kwh": round(optimal_kwh, 1),
        "loss_kwh": round(loss_kwh, 1),
        "loss_pct": round(loss_pct, 1),
        "peak_kw": round(peak_kw, 1),
        "peak_hour": peak_hour,
        "avg_temperature_c": round(avg_temp, 1),
        "avg_humidity_pct": round(avg_humidity, 1),
        "breakdown": {
            "hvac_overshoot_kwh": round(hvac_loss, 1),
            "peak_demand_kwh": round(peak_loss, 1),
            "standby_idle_kwh": round(standby_loss, 1),
            "anomalies_kwh": round(anomaly_loss, 1),
        },
    }


def _recommendations(
    loss: dict,
    dept: dict | None,
    tariff: float,
    savings_pct: float,
) -> list[dict[str, str]]:
    recs: list[dict[str, str]] = []
    temp = loss["avg_temperature_c"]
    humidity = loss["avg_humidity_pct"]
    dept_label = dept["label"] if dept else "campus global"

    if temp > 24:
        recs.append(
            {
                "priority": "haute",
                "action": f"Relever le setpoint HVAC de {dept_label} à 24 °C en heures creuses",
                "savings_kwh_est": round(loss["loss_kwh"] * 0.18, 1),
                "savings_mad_est": round(loss["loss_kwh"] * 0.18 * tariff, 2),
            }
        )
    elif temp < 12:
        recs.append(
            {
                "priority": "haute",
                "action": f"Programmer le pre-chauffage intelligent ({dept_label}) avant 07h",
                "savings_kwh_est": round(loss["loss_kwh"] * 0.12, 1),
                "savings_mad_est": round(loss["loss_kwh"] * 0.12 * tariff, 2),
            }
        )

    if humidity > 65:
        recs.append(
            {
                "priority": "moyenne",
                "action": "Activer la ventilation hygro-regulée pour reduire la charge CVC",
                "savings_kwh_est": round(loss["loss_kwh"] * 0.08, 1),
                "savings_mad_est": round(loss["loss_kwh"] * 0.08 * tariff, 2),
            }
        )

    recs.append(
        {
            "priority": "haute",
            "action": f"Pilotage XGBoost + persistence — objectif {savings_pct} % sur {dept_label}",
            "savings_kwh_est": round(loss["total_kwh"] * savings_pct / 100, 1),
            "savings_mad_est": round(loss["total_kwh"] * savings_pct / 100 * tariff, 2),
        }
    )

    if loss["peak_hour"] in range(11, 16):
        recs.append(
            {
                "priority": "moyenne",
                "action": f"Decaler les charges non critiques hors pic ({loss['peak_hour']:02d}h)",
                "savings_kwh_est": round(loss["breakdown"]["peak_demand_kwh"] * 0.4, 1),
                "savings_mad_est": round(loss["breakdown"]["peak_demand_kwh"] * 0.4 * tariff, 2),
            }
        )

    if dept and dept.get("anomalies", 0) > 1000:
        recs.append(
            {
                "priority": "haute",
                "action": f"Traiter {dept['anomalies']} anomalies IoT detectees — {dept['label']}",
                "savings_kwh_est": round(loss["breakdown"]["anomalies_kwh"] * 0.6, 1),
                "savings_mad_est": round(loss["breakdown"]["anomalies_kwh"] * 0.6 * tariff, 2),
            }
        )

    return recs[:5]


def _render_charts(
    rows: list[dict[str, str]],
    loss: dict,
    dept: dict | None,
    time_label: str,
    savings_pct: float,
) -> list[dict[str, str]]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []

    chart_specs: list[dict[str, str]] = []
    navy = "#032D60"
    gold = "#C9A227"
    dept_label = dept["label"] if dept else "Campus UM6P"

    # Chart 1 — consumption curve
    fig, ax1 = plt.subplots(figsize=(8, 3.2), dpi=120)
    chart_rows = rows if len(rows) <= 24 else rows[-24:]
    x_labels = [_hour(r) for r in chart_rows]
    loads = [_f(r, "campus_load_kw") for r in chart_rows]
    temps = [_f(r, "temperature_c") for r in chart_rows]
    ax1.plot(x_labels, loads, color=navy, linewidth=2, label="Charge kW")
    ax1.fill_between(x_labels, loads, alpha=0.12, color=navy)
    ax1.set_ylabel("kW", color=navy)
    ax1.set_xlabel("Heure (0–23h)")
    ax2 = ax1.twinx()
    ax2.plot(x_labels, temps, color=gold, linestyle="--", linewidth=1.5, label="Temp °C")
    ax2.set_ylabel("°C", color=gold)
    fig.suptitle(f"Consommation — {dept_label} · {time_label}", fontsize=11, color=navy)
    fig.tight_layout()
    chart_specs.append(_save_chart(fig, "consumption"))

    # Chart 2 — loss breakdown
    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=120)
    bd = loss["breakdown"]
    labels = ["HVAC", "Pic", "Veille", "Anomalies"]
    values = [
        bd["hvac_overshoot_kwh"],
        bd["peak_demand_kwh"],
        bd["standby_idle_kwh"],
        bd["anomalies_kwh"],
    ]
    colors = [navy, gold, "#5B7FA6", "#BA0517"]
    ax.bar(labels, values, color=colors)
    ax.set_ylabel("kWh perdus")
    ax.set_title(f"Pertes energetiques — {loss['loss_kwh']} kWh ({loss['loss_pct']} %)", fontsize=11)
    fig.tight_layout()
    chart_specs.append(_save_chart(fig, "loss"))

    # Chart 3 — savings potential
    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=120)
    current = loss["total_kwh"]
    optimized = max(0, current - current * savings_pct / 100)
    ax.bar(
        ["Actuel", f"Optimise ({savings_pct}%)"],
        [current, optimized],
        color=[navy, "#2E844A"],
    )
    ax.set_ylabel("kWh")
    ax.set_title("Potentiel d'economie — pilotage intelligent", fontsize=11)
    fig.tight_layout()
    chart_specs.append(_save_chart(fig, "savings"))

    return chart_specs


def _save_chart(fig, kind: str) -> dict[str, str]:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    plt_close(fig)
    chart_id = f"{kind}-{uuid.uuid4().hex[:10]}"
    _CHART_CACHE[chart_id] = buf.getvalue()
    return {"id": chart_id, "kind": kind, "url": f"/report/chart/{chart_id}.png"}


def plt_close(fig) -> None:
    import matplotlib.pyplot as plt

    plt.close(fig)


def get_chart_bytes(chart_id: str) -> bytes | None:
    return _CHART_CACHE.get(chart_id)


def build_energy_context(query: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    root = settings.repo_root
    rows = _load_timeline(root)
    tariff = settings.energy_tariff_mad_per_kwh
    savings_pct = settings.optimization_savings_pct

    time_ctx = parse_time_context(query)
    dept = parse_department(query)
    filtered, filter_note = _filter_rows(rows, time_ctx)
    baseline = _baseline_kw(filtered if len(filtered) >= 12 else rows[-168:], dept)
    loss = _compute_loss(filtered, baseline, dept)
    recommendations = _recommendations(loss, dept, tariff, savings_pct)
    charts = _render_charts(filtered, loss, dept, time_ctx["label"], savings_pct)

    total_savings_kwh = sum(r["savings_kwh_est"] for r in recommendations)
    total_savings_mad = sum(r["savings_mad_est"] for r in recommendations)

    context_lines = [
        "## Donnees energetiques contextualisees (jumeau numerique UM6P Benguerir)",
        "Source : um6p_hourly_timeline.csv (ASHRAE + meteo Benguerir 2024-2025, charges par batiment)",
        f"Periode analysee : {time_ctx['label']}",
    ]
    if time_ctx.get("target_date"):
        context_lines.append(f"Date ISO : {time_ctx['target_date']} ({time_ctx.get('date_label', '')})")
        context_lines.append(
            "Consigne devi : composer un poeme en francais (4 vers) ancre sur les chiffres EXACTS "
            f"ci-dessous (kWh, kW, °C, %). Ouvrir par « Sur {time_ctx.get('date_label', 'cette date')}, »."
        )
    else:
        context_lines.append(
            "Consigne devi : composer un poeme en francais (4 vers) avec les chiffres EXACTS "
            "du contexte (kWh, kW, °C, %). Ne pas inventer de date calendaire."
        )
    context_lines.extend(
        [
            "",
            "### Faits devi (jumeau numerique — a integrer dans le poeme)",
            f"- Periode : {time_ctx['label']}",
            f"- Consommation : {loss['total_kwh']} kWh",
            f"- Pertes : {loss['loss_kwh']} kWh ({loss['loss_pct']} %)",
            f"- Pic : {loss['peak_kw']} kW a {loss['peak_hour']:02d}h",
            f"- Temperature : {loss['avg_temperature_c']} °C",
            f"- Humidite : {loss['avg_humidity_pct']} %",
        ]
    )
    if filter_note:
        context_lines.append(f"Note : {filter_note}")
    context_lines.append(f"Departement / zone : {dept['label'] if dept else 'Campus global (tous batiments)'}")
    if dept and dept.get("load_column"):
        context_lines.append(f"Charge departement : colonne CSV `{dept['load_column']}` (jumeau 22 salles)")
    context_lines.extend(
        [
            "",
            "### Consommation",
            f"- Total : {loss['total_kwh']} kWh",
            f"- Optimal estime : {loss['optimal_kwh']} kWh",
            f"- Pertes : {loss['loss_kwh']} kWh ({loss['loss_pct']} % du total)",
            f"- Pic : {loss['peak_kw']} kW a {loss['peak_hour']:02d}h",
            f"- Temperature moyenne : {loss['avg_temperature_c']} °C",
            f"- Humidite moyenne : {loss['avg_humidity_pct']} %",
            "",
            "### Repartition des pertes (kWh)",
        ]
    )
    for key, val in loss["breakdown"].items():
        context_lines.append(f"- {key}: {val} kWh")

    context_lines.extend(
        [
            "",
            f"### Cout (tarif {tariff} MAD/kWh)",
            f"- Cout pertes : {round(loss['loss_kwh'] * tariff, 2)} MAD",
            f"- Economies cumulees recommandees : {round(total_savings_kwh, 1)} kWh / {round(total_savings_mad, 2)} MAD",
            "",
            "### Recommandations",
        ]
    )
    for i, rec in enumerate(recommendations, 1):
        context_lines.append(
            f"{i}. [{rec['priority']}] {rec['action']} → ~{rec['savings_kwh_est']} kWh ({rec['savings_mad_est']} MAD)"
        )

    data_grounded = (
        not bool(filter_note)
        or "Fenetre horaire etroite" in filter_note
    ) and len(filtered) >= 1

    return {
        "branding": BRANDING,
        "time_context": {
            "label": time_ctx["label"],
            "month": time_ctx.get("month"),
            "target_date": time_ctx.get("target_date"),
            "date_label": time_ctx.get("date_label"),
        },
        "department": dept,
        "loss_analysis": loss,
        "recommendations": recommendations,
        "charts": charts,
        "context_text": "\n".join(context_lines),
        "filter_note": filter_note,
        "data_grounded": data_grounded,
        "total_savings_kwh": round(total_savings_kwh, 1),
        "total_savings_mad": round(total_savings_mad, 2),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def chart_to_base64(chart_id: str) -> str | None:
    data = get_chart_bytes(chart_id)
    if not data:
        return None
    return base64.b64encode(data).decode("ascii")
