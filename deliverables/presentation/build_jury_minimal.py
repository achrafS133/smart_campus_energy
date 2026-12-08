# -*- coding: utf-8 -*-
"""CAMPUS Ω — jury deck ULTRA-MINIMAL (UMI, 31 slides).

Slides = titles + ONE hero figure only. Speaker notes for oral delivery.
Style ref: présentation_pfe.pptx.pdf (Ayoub BAKKOURI — pill sections, sparse visuals).
Rebuild: python deliverables/presentation/build_jury_minimal.py
"""
from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from pptx.dml.color import RGBColor

from build_jury_fsdm_style import (
    ACADEMIC_YEAR,
    BLACK,
    CONTENT_BOTTOM,
    DEFENSE_DATE,
    DOT_GRAY,
    FIGS,
    FONT_SANS,
    FONT_SERIF,
    FOOTER_H,
    LATEX,
    LINE_LT,
    MASTER,
    MUTED,
    NAVY,
    NAVY_LT,
    NB,
    PBI_FB,
    PRES,
    ROOT,
    SH,
    STUDENT,
    SW,
    TITLE,
    WHITE,
    blank,
    corner_triangles,
    decorative_header_line,
    dot_pattern,
    dot_pattern_left_third,
    fit_image,
    fsdm_footer,
    header_logos_row,
    hero_wape,
    kpi_box,
    no_line,
    no_shadow,
    rect,
    right_curve_decor,
    rounded,
    set_notes,
    slide_content,
    slide_plan,
    title_underline,
    txt,
    white_bg,
    _safe_write_pptx,
    GOLD,
    TEAL,
    TEXT,
)

MEDIA = PRES / "_pbi_extract"
REF = Path(r"C:\Users\MSI\Desktop\PFE_IDEA\_ref_rapport_pfe\images")
CAMPUS = LATEX / "pipelines" / "campus"
PIPELINE_DIAG = LATEX / "pipelines" / "diagrams"
SCREENSHOTS = LATEX / "pipelines" / "screenshots"
CH23 = LATEX / "ch2_ch3"

TOTAL = 31
OUT_MINIMAL = PRES / "Presentation_PFE_Energie_ACHRAF_ERRAHOUTI_MINIMAL.pptx"
OUT_DESKTOP = Path(r"C:\Users\MSI\Desktop\Presentation_PFE_ACHRAF_ERRAHOUTI_JURY.pptx")
OUT_DESKTOP_MA7FOUDA = Path(r"C:\Users\MSI\Desktop\Presentation_JURY_MA7FOUDA_2026.pptx")
DESKTOP_ORAL_MD = Path(r"C:\Users\MSI\Desktop\ORAL_JURY_ACHRAF.md")
DESKTOP_ORAL_TXT = Path(r"C:\Users\MSI\Desktop\ORAL_JURY_ACHRAF.txt")
_LOGO_CACHE = PRES / "_logo_cache"

_LOGOS = LATEX
_DLOGOS = ROOT / "assets" / "logos" / "dlogos"
_ICONS = ROOT / "docs" / "architecture" / "drawio" / "icons"

# Dashboard composites from latex_report/dashboards.pdf (rasterized to screenshots/)
DASHBOARD_SLIDES: list[tuple[str, str, str]] = [
    (
        "4-5- Démonstration · Executive Overview",
        "dashboards_page_1.png",
        "campus_energy_CLEAN.pbix · KPIs · charge moyenne · 3 pôles GU / Science / Engineering.",
    ),
    (
        "4-6- Démonstration · Load Trends",
        "dashboards_page_2.png",
        "Actual vs baseline 24h · campus_load_kw · fenêtre replay août 2024.",
    ),
    (
        "4-7- Démonstration · Weather & Features",
        "dashboards_page_3.png",
        "Température vs charge · weekend · break period · features météo.",
    ),
    (
        "4-8- Démonstration · MLOps & Drift",
        "dashboards_page_4.png",
        "WAPE 2.07% · comparaison 8 modèles · PSI drift · API healthy.",
    ),
]

# Honest stack — Ayoub p.10 layout: 4×4 logo grid (16 tools)
TECH_TOOLS: list[tuple[str, list[Path], str]] = [
    ("Kafka", [_DLOGOS / "kafka.png", _ICONS / "apachekafka.png"], "Ingestion streaming · topic campus"),
    (
        "EMQX",
        [
            _DLOGOS / "mqtt.png",
            _ICONS / "emqx.png",
            _ICONS / "emqx.svg",
            _LOGOS / "logos/mqtt.png",
            _LOGOS / "ch2_ch3/logos/mqtt.png",
            _LOGOS / "pipelines/logos/mqtt.png",
            SCREENSHOTS / "10-emqx-dashboard.png",
            ROOT / "assets" / "screenshots" / "emqx_dashboard.png",
        ],
        "IoT edge · télémétrie campus → Kafka · replay démo",
    ),
    ("Python", [_LOGOS / "logos/python.png", ROOT / "logo_python.jpeg"], "Training · preprocessing · API"),
    ("LightGBM", [_LOGOS / "pipelines/logos/lightgbm.png"], "Champion forecast · WAPE 2.07%"),
    ("MLflow", [_LOGOS / "ch2_ch3/logos/mlflow.png"], "Registry · experiments · Production stage"),
    ("FastAPI", [_LOGOS / "ch2_ch3/fastapi.png"], "Serving /predict · /anomaly · /drift"),
    ("Docker", [_LOGOS / "ch2_ch3/docker.png"], "Stack locale · compose MLOps"),
    ("GitLab", [_LOGOS / "logos/gitlab.png"], "CI/CD · validate · test · build"),
    ("Grafana", [_ICONS / "grafana.png"], "Dashboards observabilité · :3000"),
    ("Power BI", [ROOT / "logo_powerbi.png", _DLOGOS / "powerbi.png"], "Executive · campus_energy_CLEAN.pbix"),
    ("Prometheus", [_LOGOS / "ch2_ch3/logos/prometheus.png"], "Métriques API · latence · drift"),
    (
        "Google Cloud",
        [_DLOGOS / "gcp.png", _ICONS / "googlecloud.png", _LOGOS / "logos/gcp.png"],
        "Cloud Run — déploiement CI manuel · MinIO/Kafka ↔ GCS/Pub/Sub",
    ),
    (
        "LangGraph",
        [_LOGOS / "ch2_ch3/logos/langgraph.png", _LOGOS / "ch2_ch3/langgraphlogo.webp"],
        "Brain 6 agents · RAG docs projet",
    ),
    (
        "MinIO",
        [
            _DLOGOS / "minio.png",
            LATEX / "ch2_ch3/logos/minio.pdf",
            LATEX / "logos/minio.pdf",
            LATEX / "pipelines/logos/minio.pdf",
            _ICONS / "minio.svg",
            SCREENSHOTS / "05-minio-console.png",
        ],
        "Bronze/Silver/Gold · Parquet · MLflow artefacts",
    ),
    (
        "Notion",
        [ROOT / "Notion-logo.svg.webp", _LOGOS / "ch2_ch3/logos/notion.png"],
        "Audit export Brain — pas RAG",
    ),
    (
        "Parquet",
        [
            LATEX / "ch2_ch3/logos/parquet.pdf",
            LATEX / "pipelines/logos/parquet.pdf",
            LATEX / "logos/parquet.pdf",
            ROOT / "assets" / "logos" / "parquet.png",
            _DLOGOS / "parquet.png",
        ],
        "Format Gold · exports Power BI · Medallion",
    ),
]

JURY_NAMES = [
    "Pr. Oubelkacem",
    "Pr. Bourray",
    "Pr. Lahjouji",
]

# Card tint — subtle navy wash (tools grid hover-card feel)
NAVY_TINT = RGBColor(0xF2, 0xF6, 0xFA)
GOLD_LT = RGBColor(0xE8, 0xD5, 0x9A)

# Ayoub-style stacked boxes — slide 5 (rouge) / slide 6 (vert)
RED_DEFI = RGBColor(0xE8, 0x5D, 0x5D)
GREEN_CONCL = RGBColor(0x5C, 0xA8, 0x5C)

DEFIS_ITEMS: list[str] = [
    "Jumeau AIDA — pas compteurs campus UM6P live.",
    "Analyses liées au filtrage outage (cutoff 15/05/2024).",
    "Agent RAG : index in-memory · adapté au PFE.",
    "PSI élevé en replay = moniteur · WAPE 2,07 % tient.",
]

CONCLUSION_ITEMS: list[str] = [
    "Plateforme MLOps — LightGBM WAPE 2,07 % · gate CI < 3 %.",
    "Pipeline Medallion local + trajectoire GCP documentée.",
    "Power BI · Grafana · agent multi-agents LangGraph.",
    "Chaîne prête pour futurs compteurs réels.",
]

PERSPECTIVES_ITEMS: list[str] = [
    "Compteurs réels · re-baseline PSI · réentraînement.",
    "MLOps : retrain auto · Cloud Run · Gold/Delta continu.",
    "Agent : Qdrant · RAG persistant · Airflow · Feast.",
    "Pilotage charge campus · exploitation des prévisions.",
]


def _first(*paths: Path) -> Path:
    for p in paths:
        if p.is_file():
            return p
    return paths[-1]


def _pipeline_img() -> Path:
    """Mémoire ch.3 fig:pipeline-global-ch3 — Eraser Aug/Sep 2026 (not legacy chart_pipeline_v2)."""
    for p in (
        LATEX / "ch2_ch3/smart_campus_global_pipeline.png",
        PIPELINE_DIAG / "Smart Campus Energy — Global Pipeline (CAMPUS Ω).png",
        PIPELINE_DIAG / "architecture-globale.png",
        PIPELINE_DIAG / "phase1-prototype-local.png",
        FIGS / "chart_pipeline_v2_eraser_4k.png",
        FIGS / "chart_pipeline_v2_eraser.png",
        PIPELINE_DIAG / "pipeline_v2_as_built.png",
        LATEX / "pipelines/methodology/12_architecture_globale.png",
    ):
        if p.is_file() and p.stat().st_size > 100_000:
            return p
    return LATEX / "pipelines/methodology/medallion_architecture.png"


def _phase1_img() -> Path:
    """Ayoub 4-1 — prototype local stack (Phase 1)."""
    return _first(
        PIPELINE_DIAG / "phase1-prototype-local.png",
        ROOT / "rapport_PFE_finalinsperition/images/etl_local_pipeline.png",
    )


def _phase2_img() -> Path:
    """Ayoub 4-2 — cloud GCP hybrid (Phase 2)."""
    return _first(
        PIPELINE_DIAG / "phase2-gcp-cloud.png",
        ROOT / "rapport_PFE_finalinsperition/images/etl_cloud_pipeline.png",
        PIPELINE_DIAG / "architecture-globale.png",
    )


def _rag_pipeline_img() -> Path:
    """Mémoire fig:rag-pipeline — indexation · retrieval · génération grounded."""
    return _first(
        LATEX / "schemas/22_rag_pipeline.png",
        CH23 / "22_rag_pipeline.png",
        CH23 / "22_rag_pipeline_eraser.png",
        LATEX / "pipelines/methodology/22_rag_pipeline.png",
    )


def _brain_unified_pipeline_img() -> Path:
    """Eraser E2OZP7RATjOX40w5KN9D — 6 agents + 5 tools + RAG hybride (slide unique jury)."""
    return _first(
        ROOT / "docs/architecture/exports/brain_unified_pipeline.png",
        LATEX / "schemas/brain_unified_pipeline.png",
        LATEX / "schemas/21_agent_brain.png",
        CH23 / "21_agent_brain.png",
    )


def _ensure_dashboard_pngs() -> None:
    """Rasterize latex_report/dashboards.pdf if page PNGs are missing."""
    pdf = ROOT / "latex_report" / "dashboards.pdf"
    if not pdf.is_file():
        return
    for i in range(1, 5):
        out = SCREENSHOTS / f"dashboards_page_{i}.png"
        if out.is_file() and out.stat().st_size > 50_000:
            continue
        try:
            import fitz

            doc = fitz.open(str(pdf))
            if i - 1 >= doc.page_count:
                doc.close()
                continue
            pix = doc[i - 1].get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
            out.parent.mkdir(parents=True, exist_ok=True)
            pix.save(str(out))
            doc.close()
        except Exception:
            pass


def _dashboard_img(filename: str) -> Path:
    _ensure_dashboard_pngs()
    return _first(
        SCREENSHOTS / filename,
        PRES / "_dashboards_extract" / filename,
    )


def _pbi(path_names: list[str], fallback: str) -> Path:
    for name in path_names:
        for base in (SCREENSHOTS, MEDIA, CH23, LATEX, PBI_FB):
            p = base / name
            if p.is_file():
                return p
    return SCREENSHOTS / fallback


def _um6p_org() -> Path:
    return _first(
        CAMPUS / "Cadre organisationnel du groupe d'UM6P.png",
        LATEX / "Cadre organisationnel du groupe d'UM6P.png",
        REF / "Cadre_Oganisationnel.png",
    )


def _campus_departments() -> Path:
    """3 pôles GU / Science / Engineering — org-chart campus Benguerir (mémoire ch.3)."""
    return _first(
        CAMPUS / "Departemets_um6p_benguerir.png",
        LATEX / "pipelines/campus/Departemets_um6p_benguerir.png",
        CH23 / "Departemets_um6p_benguerir.png",
        LATEX / "ch01/Departemets_um6p_benguerir.png",
    )


def _jumeau_honesty() -> Path:
    """Digital twin transparency — ASHRAE cyclé + météo Benguerir (oral, not dense flow)."""
    return _first(
        CH23 / "ashrae datset for um6p.png",
        CH23 / "ashrae_dataset_um6p_timeline.png",
        NB / "03_poles_meteo.png",
        LATEX / "pipelines/eda/03_poles_meteo.png",
    )


def _jumeau_cropped_path(src: Path) -> Path:
    """Center-crop jumeau honesty figure — focus on data grid, less margin whitespace."""
    if not src.is_file():
        return src
    _LOGO_CACHE.mkdir(parents=True, exist_ok=True)
    out = _LOGO_CACHE / f"jumeau_crop_{src.stem}.png"
    if out.is_file() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    img = Image.open(src)
    w, h = img.size
    # Center region ≈ 5–6 cols × 8–10 rows of typical grid layout
    cw = int(w * 0.62)
    ch = int(h * 0.70)
    left = (w - cw) // 2
    top = int(h * 0.14)
    cropped = img.crop((left, top, left + cw, min(top + ch, h)))
    cropped.save(out, format="PNG")
    return out


def _jumeau_honesty_img() -> Path:
    """Digital twin transparency — cropped center grid when possible."""
    raw = _jumeau_honesty()
    return _jumeau_cropped_path(raw)


def _screenshot(name: str, *fallbacks: str) -> Path:
    return _first(SCREENSHOTS / name, *(CH23 / f for f in fallbacks), LATEX / name)


def slide_title_minimal(s) -> None:
    """Title slide — UMI hierarchy: gold accent, navy band, balanced jury block."""
    white_bg(s)
    corner_triangles(s)
    # Subtle top navy band
    rect(s, 0, 0, SW, 0.12, NAVY)
    rect(s, 0, 0.12, SW, 0.025, GOLD)
    header_logos_row(s, top=0.28)
    decorative_header_line(s, y=0.92)
    # Gold accent under decorative line
    rect(s, SW / 2 - 1.25, 1.02, 2.50, 0.022, GOLD)
    txt(
        s,
        1.0,
        1.18,
        11.3,
        0.80,
        [
            "Soutenance de Projet",
            "de Fin d'Étude pour l'obtention du diplôme",
        ],
        size=14,
        color=BLACK,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
        space_after=3,
    )
    txt(
        s,
        1.0,
        1.95,
        11.3,
        0.32,
        MASTER,
        size=13,
        bold=True,
        color=BLACK,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
    )
    # Title block — navy with gold top stripe
    rect(s, 0.45, 2.38, SW - 0.90, 0.06, GOLD)
    rect(s, 0.45, 2.44, SW - 0.90, 1.38, NAVY)
    txt(
        s,
        0.65,
        2.50,
        SW - 1.30,
        1.22,
        TITLE,
        size=18,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        1.0,
        3.88,
        11.3,
        0.30,
        DEFENSE_DATE,
        size=13,
        color=MUTED,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
    )
    txt(
        s,
        1.0,
        4.22,
        11.3,
        0.42,
        STUDENT.upper(),
        size=24,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
    )
    rect(s, 4.85, 4.72, 3.60, 0.025, GOLD)
    # Jury block — two columns with subtle divider
    rect(s, 6.55, 5.05, 0.025, 1.55, LINE_LT)
    txt(
        s,
        0.75,
        5.05,
        5.60,
        0.30,
        "Encadré par :",
        size=13,
        bold=True,
        color=NAVY,
        font=FONT_SERIF,
    )
    txt(
        s,
        0.95,
        5.38,
        5.40,
        0.95,
        "Pr. Ali Oubelkacem (UMI)\nPr. Khalid Baba (UM6P)",
        size=12,
        color=TEXT,
        font=FONT_SERIF,
        space_after=5,
    )
    txt(
        s,
        6.85,
        5.05,
        5.80,
        0.30,
        "Membres du jury :",
        size=13,
        bold=True,
        color=NAVY,
        font=FONT_SERIF,
    )
    txt(
        s,
        7.05,
        5.38,
        5.60,
        0.95,
        "\n".join(JURY_NAMES),
        size=12,
        color=TEXT,
        font=FONT_SERIF,
        space_after=5,
    )
    txt(
        s,
        1.0,
        6.72,
        11.3,
        0.30,
        f"Année Académique : {ACADEMIC_YEAR}",
        size=12,
        color=MUTED,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
    )


def slide_section_pill(s, title: str, page: int, section_num: int) -> None:
    """Section divider — numbered pill (01–07), dots on left third only."""
    white_bg(s)
    dot_pattern_left_third(s)
    right_curve_decor(s)
    pill_w = min(max(len(title) * 0.11 + 2.2, 6.2), 10.2)
    pill_x = (SW - pill_w) / 2
    pill_y = 2.55
    pill_h = 1.05
    rounded(s, pill_x, pill_y, pill_w, pill_h, NAVY, pill=True)
    # Section number — gold circle left of title
    num_d = 0.62
    num_x = pill_x + 0.28
    num_y = pill_y + (pill_h - num_d) / 2
    sp = s.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(num_x), Inches(num_y), Inches(num_d), Inches(num_d)
    )
    sp.fill.solid()
    sp.fill.fore_color.rgb = GOLD
    no_line(sp)
    no_shadow(sp)
    txt(
        s,
        num_x,
        num_y,
        num_d,
        num_d,
        f"{section_num:02d}",
        size=16,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        pill_x + num_d + 0.18,
        pill_y,
        pill_w - num_d - 0.35,
        pill_h,
        title,
        size=32,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    fsdm_footer(s, page)


def slide_ayoub_boxes(
    s,
    section_num: int,
    title: str,
    items: list[str],
    text_color: RGBColor,
    page: int,
    *,
    accent_color: RGBColor | None = None,
) -> None:
    """Ayoub-style — numbered circles, colored left bar, rounded boxes."""
    white_bg(s)
    dot_pattern_left_third(s, top=0.55, rows=12)
    right_curve_decor(s)
    bar_color = accent_color or text_color
    # Section header with colored left bar
    rect(s, 0.55, 0.30, 0.06, 0.52, bar_color)
    txt(
        s,
        0.72,
        0.28,
        11.0,
        0.55,
        f"{section_num:02d} — {title}",
        size=28,
        bold=True,
        color=NAVY,
        font=FONT_SERIF,
    )
    title_underline(s, 0.72, 0.84, 2.4)

    n = len(items)
    gap = 0.18
    top_start = 1.05
    available = CONTENT_BOTTOM - top_start - 0.10
    box_l_margin = 0.55
    total_w = SW - 1.10
    font_size = 13

    def _draw_box(i: int, x: float, y: float, w: float, h: float, line: str) -> None:
        rounded(s, x, y, w, h, WHITE, line_c=LINE_LT)
        rect(s, x, y, 0.07, h, bar_color)
        circle_d = min(h * 0.42, 0.44)
        cx = x + 0.28
        cy = y + 0.22
        sp = s.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(cx), Inches(cy), Inches(circle_d), Inches(circle_d)
        )
        sp.fill.solid()
        sp.fill.fore_color.rgb = bar_color
        no_line(sp)
        no_shadow(sp)
        txt(
            s,
            cx,
            cy,
            circle_d,
            circle_d,
            str(i + 1),
            size=13,
            bold=True,
            color=WHITE,
            align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE,
            font=FONT_SERIF,
        )
        txt(
            s,
            x + 0.28 + circle_d + 0.16,
            y + 0.14,
            w - circle_d - 0.55,
            h - 0.22,
            line,
            size=font_size,
            color=text_color,
            align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP,
            font=FONT_SANS,
        )

    if n == 4:
        # Grille 2×2 — texte lisible, style Ayoub objectifs
        box_w = (total_w - gap) / 2
        box_h = (available - gap) / 2
        for i, line in enumerate(items):
            col = i % 2
            row = i // 2
            x = box_l_margin + col * (box_w + gap)
            y = top_start + row * (box_h + gap)
            _draw_box(i, x, y, box_w, box_h, line)
    else:
        box_w = total_w
        box_h = (available - gap * (n - 1)) / max(n, 1)
        for i, line in enumerate(items):
            y = top_start + i * (box_h + gap)
            _draw_box(i, box_l_margin, y, box_w, box_h, line)

    fsdm_footer(s, page)


def _rasterize_logo(path: Path) -> Path | None:
    """Rasterize PDF/SVG/WebP logos to cached PNG for the tools grid."""
    if path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        return path if path.is_file() else None
    if not path.is_file():
        return None
    _LOGO_CACHE.mkdir(parents=True, exist_ok=True)
    out = _LOGO_CACHE / f"{path.stem}_{path.stat().st_mtime_ns}.png"
    if out.is_file():
        return out
    if path.suffix.lower() == ".webp":
        try:
            img = Image.open(path).convert("RGBA")
            img.save(out, format="PNG")
            return out
        except Exception:
            return None
    try:
        import fitz

        doc = fitz.open(str(path))
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(4, 4), alpha=True)
        pix.save(str(out))
        doc.close()
        return out
    except Exception:
        return None


def _resolve_logo(candidates: list[Path]) -> Path | None:
    """Return first resolvable logo respecting candidate priority order."""
    for p in candidates:
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext in {".png", ".jpg", ".jpeg"}:
            return p
        if ext in {".pdf", ".svg", ".webp"}:
            cached = _rasterize_logo(p)
            if cached is not None:
                return cached
    return None


def _fit_logo_box(iw: int, ih: int, max_w: float, max_h: float) -> tuple[float, float]:
    if iw <= 0 or ih <= 0:
        return max_w, max_h
    scale = min(max_w / iw, max_h / ih)
    return iw * scale, ih * scale


def slide_tools_grid(s, page: int, *, cols: int = 4) -> None:
    """Technologies slide — 4×4 cards with subtle navy tint + consistent logo padding."""
    white_bg(s)
    dot_pattern_left_third(s, top=0.40, rows=10)
    right_curve_decor(s)
    txt(
        s,
        0.55,
        0.26,
        10.5,
        0.55,
        "3- Téchnologies utilisées",
        size=28,
        bold=True,
        color=NAVY,
        font=FONT_SERIF,
    )
    title_underline(s, 0.55, 0.78, 2.2)

    rows = (len(TECH_TOOLS) + cols - 1) // cols
    grid_l, grid_t = 0.48, 0.98
    grid_w = SW - 0.96
    grid_h = CONTENT_BOTTOM - grid_t - 0.10
    cell_w = grid_w / cols
    cell_h = grid_h / rows
    card_pad = 0.07
    label_h = 0.26
    logo_pad = 0.12
    logo_max_h = cell_h - label_h - card_pad * 2 - logo_pad
    logo_max_w = cell_w - card_pad * 2 - logo_pad * 2

    for idx, (label, paths, _note) in enumerate(TECH_TOOLS):
        row, col = divmod(idx, cols)
        cx = grid_l + col * cell_w
        cy = grid_t + row * cell_h
        card_l = cx + card_pad * 0.5
        card_t = cy + card_pad * 0.5
        card_w = cell_w - card_pad
        card_h = cell_h - card_pad
        rounded(s, card_l, card_t, card_w, card_h, NAVY_TINT, line_c=LINE_LT)
        rect(s, card_l, card_t, card_w, 0.04, NAVY)

        logo_path = _resolve_logo(paths)
        if logo_path is not None:
            iw, ih = Image.open(logo_path).size
            lw, lh = _fit_logo_box(iw, ih, logo_max_w, logo_max_h)
            lx = cx + (cell_w - lw) / 2
            ly = cy + card_pad + logo_pad + (logo_max_h - lh) / 2
            s.shapes.add_picture(str(logo_path), Inches(lx), Inches(ly), width=Inches(lw), height=Inches(lh))

        txt(
            s,
            cx,
            cy + cell_h - label_h - card_pad * 0.5,
            cell_w,
            label_h,
            label,
            size=10,
            bold=True,
            color=NAVY,
            align=PP_ALIGN.CENTER,
            font=FONT_SANS,
        )

    fsdm_footer(s, page)


def slide_champion_lightgbm(s, page: int) -> None:
    """Champion slide — podium layout, gold star accent, crisp hero WAPE."""
    top = slide_content(
        s,
        "Modèle champion — LightGBM",
        page,
        subtitle="Vainqueur du benchmark · 8 modèles · hold-out test · gate CI < 3 %",
    )
    content_h = CONTENT_BOTTOM - top - 0.10
    panel_l, panel_w = 0.55, 3.00
    hero_l, hero_w = 3.72, 5.85
    kpi_l, kpi_w = 9.78, 3.00
    block_t = top + 0.06

    # Left — benchmark context
    rect(s, panel_l, block_t, panel_w, content_h, WHITE, line_c=LINE_LT)
    rect(s, panel_l, block_t, panel_w, 0.06, NAVY)
    txt(
        s,
        panel_l + 0.16,
        block_t + 0.12,
        panel_w - 0.32,
        0.30,
        "Benchmark campus UM6P",
        size=14,
        bold=True,
        color=NAVY,
        font=FONT_SERIF,
    )
    txt(
        s,
        panel_l + 0.16,
        block_t + 0.46,
        panel_w - 0.32,
        1.30,
        [
            "8 algorithmes comparés",
            "Split temporel 80 / 20",
            "23 features · Um6pFeatures",
            "Filtre outage · 15/05/2024",
            "→ LightGBM : WAPE minimal",
        ],
        size=12,
        color=TEXT,
        font=FONT_SANS,
        space_after=4,
    )
    logo = _LOGOS / "pipelines/logos/lightgbm.png"
    if logo.is_file():
        fit_image(s, logo, panel_l + 0.58, block_t + 1.95, 1.85, 0.82, frame=False)
    gate_y = block_t + content_h - 0.58
    rounded(s, panel_l + 0.14, gate_y, panel_w - 0.28, 0.44, GREEN_CONCL, pill=True)
    txt(
        s,
        panel_l + 0.14,
        gate_y,
        panel_w - 0.28,
        0.44,
        "Gate CI validée · WAPE < 3 %",
        size=11,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SANS,
    )

    # Center — hero card with gold accent + star
    rect(s, hero_l, block_t, hero_w, 0.10, GOLD)
    rect(s, hero_l, block_t + 0.10, hero_w, content_h - 0.10, NAVY)
    badge_w = 2.75
    rounded(
        s,
        hero_l + (hero_w - badge_w) / 2,
        block_t + 0.22,
        badge_w,
        0.40,
        GOLD,
        pill=True,
    )
    txt(
        s,
        hero_l + (hero_w - badge_w) / 2,
        block_t + 0.22,
        badge_w,
        0.40,
        "★  CHAMPION  ★",
        size=12,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        hero_l,
        block_t + 0.82,
        hero_w,
        content_h * 0.40,
        "2.07%",
        size=78,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        hero_l,
        block_t + content_h * 0.50,
        hero_w,
        0.32,
        "WAPE · hold-out test",
        size=16,
        bold=True,
        color=GOLD_LT,
        align=PP_ALIGN.CENTER,
        font=FONT_SANS,
    )
    txt(
        s,
        hero_l,
        block_t + content_h * 0.62,
        hero_w,
        0.28,
        "um6p-lightgbm-campus",
        size=12,
        color=NAVY_LT,
        align=PP_ALIGN.CENTER,
        font=FONT_SANS,
    )
    txt(
        s,
        hero_l,
        block_t + content_h * 0.74,
        hero_w,
        0.26,
        "Meilleur score · 8 modèles campus",
        size=11,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        font=FONT_SANS,
    )

    # Right — metric cards
    kpi_h = (content_h - 0.28) / 3
    gap = 0.14
    kpi_box(s, kpi_l, block_t, kpi_w, kpi_h, "6.529 kW", "RMSE · test set")
    kpi_box(s, kpi_l, block_t + kpi_h + gap, kpi_w, kpi_h, "0.9603", "R² · test set")
    kpi_box(s, kpi_l, block_t + 2 * (kpi_h + gap), kpi_w, kpi_h, "Production", "MLflow Registry")

    fsdm_footer(s, page)


def slide_figure(
    s,
    title: str,
    page: int,
    *,
    subtitle: str | None = None,
    img: Path | None = None,
    show_wape_hero: bool = False,
    big_question: bool = False,
    full_bleed: bool = False,
    diagram_cover: bool = False,
) -> None:
    """Content slide — title (+ optional subtitle) + single visual, no body text."""
    top = slide_content(s, title, page, subtitle)
    if full_bleed:
        fig_l, fig_top = 0.08, top - 0.06
        fig_w = SW - 0.16
        fig_h = CONTENT_BOTTOM - fig_top + 0.02
        frame = False
    else:
        fig_l, fig_top = 0.35, top + 0.04
        fig_w = SW - 0.70
        fig_h = CONTENT_BOTTOM - fig_top - 0.03
        frame = True

    if show_wape_hero:
        hero_wape(s, fig_l + 0.35, fig_top, fig_w - 0.70, fig_h)
    elif big_question:
        q_top = fig_top + fig_h * 0.04
        q_h = fig_h * 0.48
        txt(
            s,
            0,
            q_top,
            SW,
            q_h,
            "?",
            size=200,
            bold=True,
            color=NAVY,
            align=PP_ALIGN.CENTER,
            anchor=MSO_ANCHOR.MIDDLE,
            font=FONT_SERIF,
        )
        txt(
            s,
            1.15,
            q_top + q_h + 0.06,
            SW - 2.30,
            fig_h * 0.38,
            [
                "Pas d'accès aux compteurs campus UM6P en temps réel.",
                "Dataset équipe AIDA (encadrement) · 385 968 lignes brutes · filtre outage Jan–Mai 2024.",
                "Objectif : supervision reproductible (jumeau numérique + MLOps) · gate WAPE < 3 %.",
            ],
            size=17,
            color=MUTED,
            align=PP_ALIGN.CENTER,
            font=FONT_SANS,
            space_after=6,
        )
    elif img is not None:
        fit_image(
            s,
            img,
            fig_l,
            fig_top,
            fig_w,
            fig_h,
            frame=frame,
            cover=diagram_cover,
        )

    fsdm_footer(s, page)


def slide_solution_light(s, page: int) -> None:
    """Problématique § solution — texte court, sans diagramme pipeline global."""
    top = slide_content(
        s,
        "Solution proposée",
        page,
        subtitle="Jumeau numérique AIDA + plateforme MLOps campus",
    )
    txt(
        s,
        0.85,
        top + 0.35,
        SW - 1.70,
        CONTENT_BOTTOM - top - 0.45,
        [
            "Réponse : une plateforme MLOps reproductible autour du campus UM6P Benguerir.",
            "Prévision de charge (LightGBM · gate WAPE < 3 %) + détection d'anomalies (Isolation Forest).",
            "Chaîne IoT → Medallion → MLflow → FastAPI → observabilité (Grafana · Power BI · Brain).",
            "Prototype Docker local · trajectoire GCP documentée — détail pipeline = Partie 4.",
        ],
        size=18,
        color=TEXT,
        align=PP_ALIGN.LEFT,
        font=FONT_SANS,
        space_after=10,
    )
    fsdm_footer(s, page)


def slide_merci_minimal(s, page: int) -> None:
    """Closing slide — clean layout, WAPE seal bottom-right."""
    white_bg(s)
    corner_triangles(s)
    rect(s, 0, 0, SW, 0.10, NAVY)
    rect(s, 0, 0.10, SW, 0.022, GOLD)
    header_logos_row(s, top=0.28, h_left=0.45, h_right=0.42)
    decorative_header_line(s, y=0.86)
    txt(
        s,
        1.0,
        2.35,
        11.3,
        0.95,
        "Merci",
        size=58,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        1.0,
        3.35,
        11.3,
        0.45,
        "Questions & discussion",
        size=22,
        color=NAVY_LT,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
    )
    rect(s, 5.90, 3.88, 1.50, 0.025, GOLD)
    rect(s, 5.90, 3.91, 1.50, 0.018, NAVY)
    txt(
        s,
        1.0,
        4.20,
        11.3,
        1.10,
        [
            STUDENT,
            "Pr. Ali Oubelkacem  ·  Pr. Khalid Baba",
            f"Année Académique : {ACADEMIC_YEAR}",
        ],
        size=15,
        color=TEXT,
        align=PP_ALIGN.CENTER,
        font=FONT_SERIF,
        space_after=7,
    )
    # WAPE seal — compact badge bottom-right (above footer)
    seal_w, seal_h = 2.35, 0.95
    seal_l = SW - seal_w - 0.55
    seal_t = SH - FOOTER_H - seal_h - 0.18
    rounded(s, seal_l, seal_t, seal_w, seal_h, NAVY, pill=True)
    rect(s, seal_l, seal_t, seal_w, 0.06, GOLD)
    txt(
        s,
        seal_l,
        seal_t + 0.10,
        seal_w,
        0.48,
        "2.07%",
        size=26,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
        font=FONT_SERIF,
    )
    txt(
        s,
        seal_l,
        seal_t + 0.52,
        seal_w,
        0.32,
        "WAPE · CAMPUS Ω",
        size=9,
        bold=True,
        color=GOLD_LT,
        align=PP_ALIGN.CENTER,
        font=FONT_SANS,
    )
    fsdm_footer(s, page)


def build() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    pg = 1

    # 1 — Title
    s = blank(prs)
    slide_title_minimal(s)
    set_notes(s, "CAMPUS Ω — jumeau numérique UM6P. Dire d'emblée : pas de compteurs live.")
    pg += 1

    # 2 — Plan
    s = blank(prs)
    slide_plan(s, pg)
    set_notes(s, "6 blocs · 15 min oral + démo + Q&R. Ne pas lire les pills.")
    pg += 1

    # 3 — Section Contexte
    s = blank(prs)
    slide_section_pill(s, "Contexte général", pg, section_num=1)
    set_notes(s, "Partie 1 — contexte UM6P et campus.")
    pg += 1

    # 4 — UM6P org (HD org-chart)
    s = blank(prs)
    slide_figure(
        s,
        "1- Contexte Général",
        pg,
        subtitle="1-1- Présentation UM6P",
        img=_um6p_org(),
        full_bleed=True,
    )
    set_notes(s, "UM6P : recherche, innovation, campus Benguerir. Cadre organisationnel.")
    pg += 1

    # 5 — Campus Benguerir · départements (3 pôles — org-chart HD)
    s = blank(prs)
    slide_figure(
        s,
        "1- Contexte Général",
        pg,
        subtitle="1-2- Campus Benguerir · départements · 22 salles",
        img=_campus_departments(),
        full_bleed=True,
    )
    set_notes(
        s,
        "22 salles · 3 pôles GU / Science / Engineering · météo Benguerir réelle. "
        "Montrer l'org-chart — le jury demande les départements à l'oral.",
    )
    pg += 1

    # 6 — Section Problématique
    s = blank(prs)
    slide_section_pill(s, "Problématique & Solution Proposée", pg, section_num=2)
    set_notes(s, "Partie 2 — problème → qualité données → solution. Diagramme pipeline global = Partie 4.")
    pg += 1

    # 7 — Problématique
    s = blank(prs)
    slide_figure(s, "Problématique", pg, big_question=True)
    set_notes(
        s,
        "Pas d'accès compteurs UM6P · dataset équipe AIDA (encadrement) · "
        "385 968 bruts · outage Jan–Mai · objectif WAPE < 3 %.",
    )
    pg += 1

    # 8 — Outage cutoff (contrainte données — avant la solution)
    s = blank(prs)
    slide_figure(
        s,
        "Qualité données — outage Jan–Mai",
        pg,
        subtitle="operational_start = 2024-05-15",
        img=_first(
            NB / "05_outage_monthly.png",
            CAMPUS / "um6p_notebook-05_outage_monthly.png",
            LATEX / "pipelines/eda/05_outage_monthly.png",
        ),
    )
    set_notes(
        s,
        "Flatline Jan–Mai · cutoff 15/05/2024 · 3 383 h écartées (19 %) · "
        "sans filtre IF confond outage et anomalie · charge ~6 vs ~230 kW.",
    )
    pg += 1

    # 9 — Solution proposée (texte — diagramme global = Partie 4 · slide 17)
    s = blank(prs)
    slide_solution_light(s, pg)
    set_notes(
        s,
        "Annoncer la solution sans zoom pipeline · vue globale complète = slide 17 Partie 4 · "
        "jumeau + MLOps · détail ASHRAE = oral si question.",
    )
    pg += 1

    # 10 — Section Technologies
    s = blank(prs)
    slide_section_pill(s, "Technologies utilisées", pg, section_num=3)
    set_notes(s, "Partie 3 — modèles et MLOps.")
    pg += 1

    # 11 — Logo grid (Ayoub p.10 — 4×4, 16 outils incl. EMQX/MQTT + Parquet)
    s = blank(prs)
    slide_tools_grid(s, pg)
    tech_notes = " · ".join(f"{lab} : {note}" for lab, _, note in TECH_TOOLS)
    set_notes(
        s,
        f"Stack MLOps campus (honnête — pas Kubernetes). {tech_notes}",
    )
    pg += 1

    # 12 — Comparaison 8 modèles (avant slide champion)
    s = blank(prs)
    slide_figure(
        s,
        "Comparaison — 8 modèles",
        pg,
        subtitle="Hold-out test · gate CI WAPE < 3 %",
        img=_first(
            FIGS / "chart_um6p_model_comparison_extended.png",
            FIGS / "chart_um6p_model_comparison.png",
            CAMPUS / "um6p_notebook-11_model_comparison.png",
            NB / "11_model_comparison.png",
        ),
    )
    set_notes(
        s,
        "Montrer le classement · oral : « slide suivante = vainqueur LightGBM » · "
        "8 modèles campus · filtre outage 2024-05-15.",
    )
    pg += 1

    # 13 — Champion LightGBM (après comparaison — podium pro)
    s = blank(prs)
    slide_champion_lightgbm(s, pg)
    set_notes(
        s,
        "WAPE 2.07% · R² 0.9603 · RMSE 6.529 kW · um6p-lightgbm-campus Production · "
        "gate CI < 3 % · vainqueur benchmark slide précédente.",
    )
    pg += 1

    # 14 — Isolation Forest
    s = blank(prs)
    slide_figure(
        s,
        "Isolation Forest",
        pg,
        img=_first(
            CAMPUS / "um6p_notebook-13_isolation_forest.png",
            CH23 / "19_isolation_forest.png",
            LATEX / "pipelines/eda/19_isolation_forest.png",
            NB / "13_isolation_forest.png",
        ),
    )
    set_notes(s, "~140 événements (~1 % contamination) · non supervisé · pas F1 terrain.")
    pg += 1

    # 15 — MLflow (single static figure — Experiments WAPE; Registry = demo live)
    s = blank(prs)
    slide_figure(
        s,
        "MLOps — MLflow",
        pg,
        subtitle="WAPE 2.07% · 22 runs · demo live Registry v21",
        img=_first(
            CAMPUS / "um6p_mlflow.png",
            CH23 / "um6p_mlflow.png",
            ROOT / "um6p_mlflow.png",
            SCREENSHOTS / "models-mlflow.png",
            ROOT / "models-mlflow.png",
        ),
    )
    set_notes(
        s,
        "Slide statique = Experiments UM6P-Campus-Energy · WAPE_pct · R2 · RMSE · "
        "DEMO live : Models → um6p-anomaly-if v21 · ne pas montrer v22 copie.",
    )
    pg += 1

    # 16 — FastAPI
    s = blank(prs)
    slide_figure(
        s,
        "FastAPI — Serving",
        pg,
        img=_screenshot("06-ml-api-swagger.png", "06-ml-api-swagger.png"),
    )
    set_notes(s, "/predict · /anomaly · /drift · :8000/docs")
    pg += 1

    # 17 — Section Implémentation (Ayoub Partie 4)
    s = blank(prs)
    slide_section_pill(s, "Implémentation & Démonstration", pg, section_num=4)
    set_notes(
        s,
        "Partie 4 — vue globale pipeline · Phase 1/2 · Grafana (ops) · Power BI (métier) · Agent.",
    )
    pg += 1

    # 18 — Architecture globale (ouverture pipeline — zoom out avant Phase 1/2)
    s = blank(prs)
    slide_figure(
        s,
        "4- Implémentation & Démonstration",
        pg,
        subtitle="4-1- Architecture globale · MQTT / Kafka → Medallion → MLflow → FastAPI",
        img=_pipeline_img(),
        full_bleed=True,
        diagram_cover=True,
    )
    set_notes(
        s,
        "Vue d'ensemble du pipeline hybride local/GCP · Medallion Bronze-Silver-Gold · "
        "slides suivantes = zoom Phase 1 puis Phase 2.",
    )
    pg += 1

    # 19 — Pipeline Phase 1 local
    s = blank(prs)
    slide_figure(
        s,
        "4- Implémentation & Démonstration",
        pg,
        subtitle="4-2- Solution locale (Phase 1)",
        img=_phase1_img(),
        full_bleed=True,
        diagram_cover=True,
    )
    set_notes(
        s,
        "Zoom Phase 1 · stack Docker locale · EMQX/Kafka · MinIO Medallion · MLflow · "
        "FastAPI · Grafana/Prometheus · replay télémétrie.",
    )
    pg += 1

    # 20 — Pipeline Phase 2 GCP
    s = blank(prs)
    slide_figure(
        s,
        "4- Implémentation & Démonstration",
        pg,
        subtitle="4-3- Solution Cloud GCP (Phase 2)",
        img=_phase2_img(),
        full_bleed=True,
        diagram_cover=True,
    )
    set_notes(
        s,
        "Zoom Phase 2 · mapping hybride · MinIO/Kafka local ↔ GCS/Pub/Sub · "
        "Cloud Run CI manuel · même image API · scalabilité cloud.",
    )
    pg += 1

    # 21 — Grafana (observabilité ops — avant Power BI métier)
    s = blank(prs)
    slide_figure(
        s,
        "Grafana — Observabilité",
        pg,
        subtitle="4-4- Dashboard campus · Prometheus · latence API",
        img=_screenshot("11-grafana-campus-dashboard.png", "27_grafana.png"),
        full_bleed=True,
    )
    set_notes(s, "Observabilité Prometheus · latence /predict · santé API · démo live avant Power BI.")
    pg += 1

    # 22–25 — Dashboards Power BI (latex_report/dashboards.pdf — 4 pages pro)
    for dash_title, dash_file, dash_notes in DASHBOARD_SLIDES:
        s = blank(prs)
        slide_figure(
            s,
            dash_title,
            pg,
            img=_dashboard_img(dash_file),
            full_bleed=True,
        )
        set_notes(s, dash_notes)
        pg += 1

    # 25 — Brain · Pipeline Graph-RAG unifié (Eraser — 6 agents + 5 tools + RAG)
    s = blank(prs)
    slide_figure(
        s,
        "4- Implémentation & Démonstration",
        pg,
        subtitle="4-9- Agent · Pipeline Graph-RAG unifié",
        img=_brain_unified_pipeline_img(),
        full_bleed=True,
        diagram_cover=True,
    )
    set_notes(
        s,
        "Pipeline unique : Orchestrator → (Tool Executor 5 outils MLOps) → Memory Manager RAG "
        "(MiniLM + FlashRank + graphe 28 entités) → Graph Navigator → Planner LLM → Critic revise x2 · "
        ":8091 · Nemotron/Ollama · Notion = audit only PAS RAG · index in-memory.",
    )
    pg += 1

    # 26 — Brain · démo chat (screenshot live)
    s = blank(prs)
    slide_figure(
        s,
        "4- Implémentation & Démonstration",
        pg,
        subtitle="Agent · Démonstration chat",
        img=_screenshot("30_brain_chat_sse.png", "07-brain-dashboard.png"),
        full_bleed=True,
    )
    set_notes(s, "Demo live agent · query stream · WAPE campus.")
    pg += 1

    # 28 — Défis & Limitations (Ayoub — boîtes rouges)
    s = blank(prs)
    slide_ayoub_boxes(s, 5, "Défis & Limitations", DEFIS_ITEMS, RED_DEFI, pg, accent_color=RED_DEFI)
    set_notes(
        s,
        "Honnêteté jury : jumeau pas live · RAG limitations · PSI = moniteur · "
        "Power BI refresh manuel si question.",
    )
    pg += 1

    # 29 — Perspectives d'évolution (Ayoub — boîtes bleu navy) [jumeau slide retiré — couvert par Défis + oral]
    s = blank(prs)
    slide_ayoub_boxes(
        s, 6, "Perspectives d'évolution", PERSPECTIVES_ITEMS, NAVY_LT, pg, accent_color=NAVY
    )
    set_notes(
        s,
        "Roadmap post-PFE : meters réels · retrain auto · cloud · "
        "pilotage charge · aligné conclusion mémoire § perspectives.",
    )
    pg += 1

    # 31 — Conclusion (Ayoub — boîtes vertes)
    s = blank(prs)
    slide_ayoub_boxes(
        s, 7, "Conclusion", CONCLUSION_ITEMS, GREEN_CONCL, pg, accent_color=GREEN_CONCL
    )
    set_notes(
        s,
        "Synthèse WAPE 2.07% · stack complète · chaîne prête meters réels · "
        "remercier encadrants + jury.",
    )
    pg += 1

    # 32 — Merci
    s = blank(prs)
    slide_merci_minimal(s, pg)
    set_notes(s, "Q&R : jumeau vs meters, PSI, LightGBM, agent RAG, coûts scénario.")

    assert len(prs.slides) == TOTAL, f"Expected {TOTAL} slides, got {len(prs.slides)}"
    return prs


def backup_main() -> Path | None:
    if not OUT_MINIMAL.is_file():
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = PRES / f"Presentation_PFE_Energie_ACHRAF_ERRAHOUTI_MINIMAL.backup.{stamp}.pptx"
    shutil.copy2(OUT_MINIMAL, bak)
    return bak


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    bak = backup_main()
    if bak:
        print("BACKUP", bak)

    prs = build()
    tmp = PRES / "_build_minimal_tmp.pptx"
    prs.save(str(tmp))
    print("BUILT", tmp, tmp.stat().st_size)
    print("SLIDES", len(prs.slides))

    for dest in (OUT_MINIMAL, OUT_DESKTOP, OUT_DESKTOP_MA7FOUDA):
        try:
            out = _safe_write_pptx(tmp, dest)
            print("OUT", out, out.stat().st_size)
        except PermissionError:
            print("ERR could not write", dest, "— close PowerPoint and rerun")

    oral_md = PRES / "ORAL_JURY_ACHRAF.md"
    oral_txt = PRES / "ORAL_JURY_ACHRAF.txt"
    for src, dest in ((oral_md, DESKTOP_ORAL_MD), (oral_txt, DESKTOP_ORAL_TXT)):
        if src.is_file():
            try:
                shutil.copy2(src, dest)
                print("ORAL", dest)
            except PermissionError:
                print("ERR could not copy", dest)

    chk_path = tmp
    chk = Presentation(str(chk_path))
    for i, slide in enumerate(chk.slides, 1):
        title = ""
        for sh in slide.shapes:
            if sh.has_text_frame and sh.top < Inches(2.0):
                t = sh.text_frame.text.strip().split("\n")[0]
                if len(t) > len(title):
                    title = t
        print(f"  {i:02d}. {title[:70]}")


if __name__ == "__main__":
    main()
