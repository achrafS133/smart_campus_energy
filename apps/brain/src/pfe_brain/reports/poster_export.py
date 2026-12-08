"""HD branded poster — devi, KPIs, charts, recommendations (UMI/UM6P)."""

from __future__ import annotations

import io
import re
import textwrap
import uuid

from pfe_brain.config import Settings, get_settings
from pfe_brain.reports.energy_analysis import (
    BRANDING,
    MONTHS_FR_NAMES,
    build_energy_context,
    date_label_for_query,
    get_chart_bytes,
    parse_target_date,
)

_POSTER_CACHE: dict[str, bytes] = {}

NAVY = "#032D60"
GOLD = "#C9A227"
GREEN = "#2E844A"
MUTED = "#5C5C5C"
BG = "#FAFBFC"

_DATE_IN_TEXT = re.compile(
    r"(?i)\b(?:le\s+)?(\d{1,2})\s+"
    r"(janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre)"
    r"\s+(20\d{2})\b"
)
_ISO_IN_TEXT = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")


def extract_devi(answer: str) -> str:
    if not answer:
        return ""
    text = answer.replace("\r\n", "\n")
    patterns = [
        r"(?is)\*\*synth[eè]se po[eé]tique[^*]*\*\*\s*(.*?)(?=\n\s*\*\*|\n\s*##|\Z)",
        r"(?is)\*\*devi[^*]*\*\*\s*(.*?)(?=\n\s*\*\*|\n\s*##|\Z)",
        r"(?is)##\s*synth[eè]se po[eé]tique\s*(.*?)(?=\n\s*##|\n\s*\*\*|\Z)",
        r"(?is)##\s*devi\s*(.*?)(?=\n\s*##|\n\s*\*\*|\Z)",
        r"(?is)^devi\s*[—\-:]\s*(.*?)(?=\n\s*\*\*|\n\s*##|\Z)",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            lines = [ln.strip() for ln in m.group(1).strip().splitlines() if ln.strip()]
            if lines:
                return "\n".join(lines[:8])
    return ""


def sanitize_devi(devi: str, query: str) -> str:
    if not devi.strip():
        return ""
    if parse_target_date(query):
        return devi.strip()
    if _DATE_IN_TEXT.search(devi) or _ISO_IN_TEXT.search(devi):
        return ""
    return devi.strip()


def _date_from_text_match(match: re.Match[str]) -> str | None:
    day = int(match.group(1))
    month_key = match.group(2).replace("é", "e").replace("è", "e")
    month = {
        "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
        "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
    }.get(month_key)
    if not month:
        return None
    year = int(match.group(3)) if match.lastindex and match.lastindex >= 3 and match.group(3) else 2025
    return f"{year:04d}-{month:02d}-{day:02d}"


def devi_matches_requested_date(devi: str, iso_date: str, date_label: str) -> bool:
    if not devi.strip():
        return False
    text = devi.lower()
    if date_label.lower() in text:
        return True
    y, m, d = iso_date.split("-")
    day = str(int(d))
    month_name = MONTHS_FR_NAMES.get(int(m), "")
    if day in text and month_name[:4].lower() in text:
        return True
    for match in _DATE_IN_TEXT.finditer(devi):
        found = _date_from_text_match(match)
        if found and found != iso_date:
            return False
    return False


def build_grounded_devi(
    *,
    time_ctx: dict | None = None,
    department: dict | None = None,
    loss: dict | None = None,
    data_grounded: bool = True,
) -> str:
    loss = loss or {}
    dept = (department or {}).get("label", "le campus UM6P Benguerir")
    date_label = (time_ctx or {}).get("date_label")
    period = (time_ctx or {}).get("label") or "cette periode"
    total = float(loss.get("total_kwh") or 0)
    temp = float(loss.get("avg_temperature_c") or 0)
    hum = float(loss.get("avg_humidity_pct") or 0)
    peak_kw = float(loss.get("peak_kw") or 0)
    peak_h = int(loss.get("peak_hour") or 0)
    loss_kwh = float(loss.get("loss_kwh") or 0)
    loss_pct = float(loss.get("loss_pct") or 0)

    if date_label:
        opener = f"Sur {date_label},"
    else:
        opener = f"Sur {period},"

    if not data_grounded:
        return (
            f"{opener}\n"
            f"donnees indisponibles pour cette date au jumeau,\n"
            "UM6P veille, UMI eclaire la voie,\n"
            "Smart Campus — mesure et memoire."
        )

    return (
        f"{opener}\n"
        f"{total:.0f} kWh murmurent a {temp:.0f} degres — {dept},\n"
        f"Pic {peak_kw:.0f} kW a {peak_h:02d}h, humidite {hum:.0f} pour cent,\n"
        f"Pertes {loss_kwh:.0f} kWh ({loss_pct:.1f} %) — UM6P et UMI en science."
    )


def build_dated_devi(
    date_label: str,
    *,
    time_ctx: dict | None = None,
    department: dict | None = None,
) -> str:
    dept = (department or {}).get("label", "le campus UM6P Benguerir")
    slot_l = ((time_ctx or {}).get("label") or "").lower()
    if "matin" in slot_l:
        moment = " a l'aube"
    elif "apr" in slot_l and "midi" in slot_l:
        moment = " en plein apres-midi"
    elif "soir" in slot_l:
        moment = " au crepuscule"
    elif "nuit" in slot_l:
        moment = " sous les etoiles"
    else:
        moment = ""
    return (
        f"Sur {date_label},{moment}\n"
        f"sur {dept},\n"
        "l'energie trace son chemin discret,\n"
        "UM6P veille, UMI eclaire la voie,\n"
        "Smart Campus — l'avenir en joie."
    )


def build_fallback_devi(
    *,
    time_ctx: dict | None = None,
    department: dict | None = None,
) -> str:
    dept = (department or {}).get("label", "le campus UM6P Benguerir")
    slot = (time_ctx or {}).get("label") or ""
    slot_l = slot.lower()
    if "matin" in slot_l:
        opener = f"Ce matin, sur {dept},"
    elif "apr" in slot_l and "midi" in slot_l:
        opener = f"Cet apres-midi, sur {dept},"
    elif "soir" in slot_l:
        opener = f"Ce soir, sur {dept},"
    elif "nuit" in slot_l:
        opener = f"Cette nuit, sur {dept},"
    elif slot.strip() and "24" not in slot_l:
        opener = f"Sur {dept},"
    else:
        opener = f"Sur {dept},"
    return (
        f"{opener}\n"
        "l'energie trace son chemin discret,\n"
        "UM6P veille, UMI eclaire la voie,\n"
        "Smart Campus — l'avenir en joie."
    )


def embed_grounded_devi_in_answer(answer: str, energy_ctx: dict) -> str:
    loss = energy_ctx.get("loss_analysis") or {}
    if loss.get("total_kwh") is None:
        return answer
    grounded = build_grounded_devi(
        time_ctx=energy_ctx.get("time_context"),
        department=energy_ctx.get("department"),
        loss=loss,
        data_grounded=bool(energy_ctx.get("data_grounded", True)),
    )
    header = "**Synthese poetique — jumeau numerique (donnees horaires reelles)**"
    body = answer.replace("\r\n", "\n")
    for pat in (
        r"(?is)\*\*synth[eè]se po[eé]tique[^*]*\*\*\s*.*?(?=\n\s*\*\*|\n\s*##|\Z)",
        r"(?is)\*\*devi[^*]*\*\*\s*.*?(?=\n\s*\*\*|\n\s*##|\Z)",
        r"(?is)##\s*synth[eè]se po[eé]tique\s*.*?(?=\n\s*##|\n\s*\*\*|\Z)",
    ):
        if re.search(pat, body):
            return re.sub(pat, f"{header}\n{grounded}\n\n", body, count=1)
    return f"{header}\n{grounded}\n\n{body.lstrip()}"


def resolve_devi(
    answer: str,
    query: str,
    *,
    time_ctx: dict | None = None,
    department: dict | None = None,
    loss_analysis: dict | None = None,
    data_grounded: bool = True,
) -> str:
    if loss_analysis:
        return build_grounded_devi(
            time_ctx=time_ctx,
            department=department,
            loss=loss_analysis,
            data_grounded=data_grounded,
        )

    iso_date, parsed_label = date_label_for_query(query)
    date_label = (time_ctx or {}).get("date_label") or parsed_label
    raw = extract_devi(answer)

    if iso_date and date_label:
        if raw and devi_matches_requested_date(raw, iso_date, date_label):
            return raw.strip()
        return build_dated_devi(date_label, time_ctx=time_ctx, department=department)

    if raw.strip() and not _DATE_IN_TEXT.search(raw) and not _ISO_IN_TEXT.search(raw):
        return raw.strip()
    return build_fallback_devi(time_ctx=time_ctx, department=department)


def get_poster_bytes(poster_id: str) -> bytes | None:
    return _POSTER_CACHE.get(poster_id)


def generate_hd_poster(
    query: str,
    answer: str = "",
    settings: Settings | None = None,
    *,
    dpi: int = 200,
) -> dict:
    settings = settings or get_settings()
    ctx = build_energy_context(query, settings)
    devi = resolve_devi(
        answer,
        query,
        time_ctx=ctx.get("time_context"),
        department=ctx.get("department"),
        loss_analysis=ctx.get("loss_analysis"),
        data_grounded=bool(ctx.get("data_grounded", True)),
    )

    brand = ctx.get("branding") or BRANDING
    loss = ctx.get("loss_analysis") or {}
    dept = ctx.get("department") or {}
    time_ctx = ctx.get("time_context") or {}
    recs = ctx.get("recommendations") or []
    tariff = settings.energy_tariff_mad_per_kwh
    loss_mad = round(loss.get("loss_kwh", 0) * tariff, 2)
    savings_mad = ctx.get("total_savings_mad", 0)

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.gridspec import GridSpec
    except ImportError as exc:
        raise RuntimeError("matplotlib required for HD poster") from exc

    fig = plt.figure(figsize=(11.69, 16.54), dpi=dpi, facecolor=BG)
    gs = GridSpec(
        6, 2,
        figure=fig,
        height_ratios=[0.9, 1.4, 0.85, 2.2, 2.2, 1.3],
        hspace=0.35,
        wspace=0.25,
        left=0.07,
        right=0.93,
        top=0.96,
        bottom=0.04,
    )

    # Header
    ax_h = fig.add_subplot(gs[0, :])
    ax_h.set_xlim(0, 1)
    ax_h.set_ylim(0, 1)
    ax_h.axis("off")
    ax_h.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax_h.transAxes, color=NAVY, zorder=0))
    ax_h.add_patch(plt.Rectangle((0, 0.92), 1, 0.08, transform=ax_h.transAxes, color=GOLD, zorder=1))
    ax_h.text(0.5, 0.72, brand.get("project", "Smart Campus Energy"), ha="center", va="center",
              fontsize=22, fontweight="bold", color="white", transform=ax_h.transAxes)
    ax_h.text(0.5, 0.48, brand.get("product", "Campus Energy Advisor"), ha="center", va="center",
              fontsize=11, color="#E8EDF3", transform=ax_h.transAxes)
    ax_h.text(0.5, 0.28, f"{brand.get('author', '')}  ·  {brand.get('institutions', 'UMI · UM6P')}",
              ha="center", va="center", fontsize=10, color=GOLD, transform=ax_h.transAxes)
    period = time_ctx.get("label") or "Analyse campus"
    dept_lbl = dept.get("label", "Campus global") if dept else "Campus global"
    ax_h.text(0.5, 0.10, f"{period}  ·  {dept_lbl}  ·  {brand.get('academic_year', '')}",
              ha="center", va="center", fontsize=9, color="#B0C4DE", transform=ax_h.transAxes)

    # Devi
    ax_d = fig.add_subplot(gs[1, :])
    ax_d.axis("off")
    ax_d.text(0.5, 0.95, "SYNTHESE POETIQUE", ha="center", va="top", fontsize=13, fontweight="bold", color=GOLD)
    devi_wrapped = "\n".join(textwrap.fill(ln, width=52) if len(ln) > 52 else ln for ln in devi.splitlines())
    ax_d.text(0.5, 0.48, devi_wrapped, ha="center", va="center", fontsize=12, fontstyle="italic",
              color=NAVY, linespacing=1.55)
    ax_d.add_patch(plt.Rectangle((0.08, 0.02), 0.84, 0.96, fill=False, edgecolor=GOLD, linewidth=1.2))

    # KPI grid
    ax_k = fig.add_subplot(gs[2, :])
    ax_k.axis("off")
    kpis = [
        ("Consommation", f"{loss.get('total_kwh', '-')} kWh"),
        ("Pertes", f"{loss.get('loss_kwh', '-')} kWh ({loss.get('loss_pct', '-')} %)"),
        ("Cout pertes", f"{loss_mad} MAD"),
        ("Pic", f"{loss.get('peak_kw', '-')} kW @ {loss.get('peak_hour', '-')}h"),
        ("Temperature", f"{loss.get('avg_temperature_c', '-')} °C"),
        ("Humidite", f"{loss.get('avg_humidity_pct', '-')} %"),
        ("Optimal", f"{loss.get('optimal_kwh', '-')} kWh"),
        ("Economies poss.", f"{savings_mad} MAD"),
    ]
    for i, (label, val) in enumerate(kpis):
        col, row = i % 4, i // 4
        x = 0.02 + col * 0.24
        y = 0.55 - row * 0.52
        ax_k.add_patch(plt.Rectangle((x, y), 0.22, 0.42, facecolor="white", edgecolor="#D8DDE6"))
        ax_k.text(x + 0.11, y + 0.30, label, ha="center", va="center", fontsize=8, color=MUTED)
        ax_k.text(x + 0.11, y + 0.14, str(val), ha="center", va="center", fontsize=10, fontweight="bold", color=NAVY)

    # Charts
    chart_ids = [c.get("id") for c in ctx.get("charts", []) if c.get("id")]
    chart_titles = ["Consommation & temperature", "Repartition des pertes", "Potentiel d'economie"]
    chart_axes = [
        fig.add_subplot(gs[3, 0]),
        fig.add_subplot(gs[3, 1]),
        fig.add_subplot(gs[4, :]),
    ]
    for idx, ax_c in enumerate(chart_axes):
        cid = chart_ids[idx] if idx < len(chart_ids) else None
        raw = get_chart_bytes(cid) if cid else None
        if raw:
            img = plt.imread(io.BytesIO(raw), format="png")
            ax_c.imshow(img)
        else:
            ax_c.text(0.5, 0.5, "Graphique indisponible", ha="center", va="center")
        ax_c.axis("off")
        ax_c.set_title(chart_titles[idx], fontsize=9, color=NAVY, pad=4)

    # Recommendations
    ax_r = fig.add_subplot(gs[5, :])
    ax_r.axis("off")
    ax_r.text(0, 0.95, "RECOMMANDATIONS — VISION ECONOMISTE", fontsize=10, fontweight="bold", color=NAVY)
    y = 0.78
    for i, rec in enumerate(recs[:4], 1):
        line = f"{i}. [{rec.get('priority', '').upper()}] {rec.get('action', '')}  →  ~{rec.get('savings_kwh_est', '-')} kWh / {rec.get('savings_mad_est', '-')} MAD"
        ax_r.text(0.02, y, line, fontsize=8, color="#333", wrap=True, transform=ax_r.transAxes)
        y -= 0.18
    ax_r.text(0.5, 0.02, "Jumeau numerique UM6P · Donnees ASHRAE + meteo Benguerir · Non substitut compteurs reels",
              ha="center", fontsize=7, color=MUTED, transform=ax_r.transAxes)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=BG, bbox_inches="tight")
    plt.close(fig)

    poster_id = f"poster-{uuid.uuid4().hex[:12]}"
    png = buf.getvalue()
    _POSTER_CACHE[poster_id] = png

    return {
        "poster_id": poster_id,
        "url": f"/report/poster/{poster_id}.png",
        "devi": devi,
        "dpi": dpi,
        "width_px": int(11.69 * dpi),
        "height_px": int(16.54 * dpi),
        "branding": brand,
        "energy_analysis": {
            "time_context": time_ctx,
            "department": dept,
            "loss_analysis": loss,
            "recommendations": recs,
            "charts": ctx.get("charts", []),
        },
    }
