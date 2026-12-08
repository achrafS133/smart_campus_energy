# -*- coding: utf-8 -*-
"""Build professional PPTX from UM6P_Benguerir_SmartCampus_Energy_ML.ipynb narrative."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
LOGOS = ROOT / "assets" / "logos"
FIGS_NB = ROOT / "assets" / "figures" / "um6p_notebook"
FIGS = ROOT / "assets" / "figures"
SHOTS = ROOT / "assets" / "screenshots"
PRES_DIR = Path(__file__).resolve().parent
OUT = PRES_DIR / "Presentation_PFE_Energie.pptx"
OUT_COMPLETE = PRES_DIR / "Presentation_PFE_Energie_COMPLETE.pptx"

ORANGE = RGBColor(0xC8, 0x4C, 0x31)
DARK = RGBColor(0x2D, 0x34, 0x36)
GRAY = RGBColor(0x5A, 0x68, 0x72)
GREEN = RGBColor(0x2E, 0x7D, 0x5A)
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)
LINE = RGBColor(0xE0, 0xE0, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

UMI = str(LOGOS / "umi_logo.png")
UM6P = str(LOGOS / "um6p_logo.png")

NAV = [
    "1. Contexte",
    "2. Pipeline",
    "3. Données",
    "4. Outage",
    "5. Prévision",
    "6. Fit / IF",
    "7. Bilan",
]

SW, SH = 13.333, 7.5
_page = 0


def _next_page() -> int:
    global _page
    _page += 1
    return _page


def no_line(sh):
    sh.line.fill.background()


def no_shadow(sh):
    try:
        sh.shadow.inherit = False
    except Exception:
        pass


def rect(s, l, t, w, h, color, shape=MSO_SHAPE.RECTANGLE, line_color=None):
    sp = s.shapes.add_shape(shape, Inches(l), Inches(t), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = color
    if line_color is None:
        no_line(sp)
    else:
        sp.line.color.rgb = line_color
        sp.line.width = Pt(1)
    no_shadow(sp)
    return sp


def txt(s, l, t, w, h, runs, size=14, bold=False, color=DARK, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, font=FONT, line_spacing=1.05):
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    if isinstance(runs, str):
        runs = [runs]
    first = True
    for para in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(2)
        if isinstance(para, str):
            parts = [(para, bold, color, size)]
        else:
            parts = para
        for text, b, c, sz in parts:
            r = p.add_run()
            r.text = text
            r.font.name = font
            r.font.size = Pt(sz)
            r.font.bold = b
            r.font.color.rgb = c
    return tb


def logos(s, top=0.32, h_um6p=0.42, h_umi=0.34):
    iw, ih = Image.open(UM6P).size
    w6 = h_um6p * iw / ih
    l6 = SW - 0.35 - w6
    s.shapes.add_picture(UM6P, Inches(l6), Inches(top), height=Inches(h_um6p))
    iw, ih = Image.open(UMI).size
    wi = h_umi * iw / ih
    li = l6 - 0.22 - wi
    s.shapes.add_picture(UMI, Inches(li), Inches(top + (h_um6p - h_umi) / 2), height=Inches(h_umi))


def navbar(s, active):
    rect(s, 0, 0, SW, 0.4, ORANGE)
    cw = SW / len(NAV)
    for i, name in enumerate(NAV):
        b = i == active
        txt(s, i * cw, 0.0, cw, 0.4, name, size=10, bold=b, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if b:
            rect(s, i * cw + cw * 0.28, 0.36, cw * 0.44, 0.035, WHITE)


def heading(s, title):
    txt(s, 0.55, 0.55, 10.2, 0.5, title, size=24, bold=True, color=ORANGE)
    rect(s, 0.55, 1.1, 0.7, 0.04, ORANGE)


def footer(s, page=None):
    txt(s, 0.55, 7.1, 8.5, 0.28,
        "UM6P Benguerir Smart Campus Energy ML  ·  notebook final",
        size=10, color=GRAY)
    if page is not None:
        txt(s, SW - 1.2, 7.1, 0.8, 0.28, str(page), size=10, color=GRAY,
            align=PP_ALIGN.RIGHT)


def content(prs, active, title):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    navbar(s, active)
    heading(s, title)
    logos(s, top=0.48)
    footer(s, _next_page())
    return s


def card(s, l, t, w, h, fill=WHITE, border=LINE):
    sp = rect(s, l, t, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_color=border)
    sp.adjustments[0] = 0.04
    return sp


def caption(s, l, t, w, text):
    txt(s, l, t, w, 0.32, text, size=11, color=GRAY, align=PP_ALIGN.CENTER)


def fit_image(s, path, bl, bt, bw, bh):
    path = str(path)
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Image manquante : {os.path.basename(path)}]",
            size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    iw, ih = Image.open(path).size
    r = iw / ih
    if bw / bh > r:
        h, w = bh, bh * r
    else:
        w, h = bw, bw / r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def fig(name: str) -> Path:
    """Notebook figure first, then general figures/."""
    p = FIGS_NB / name
    if p.is_file():
        return p
    return FIGS / name


def shot(name: str) -> Path:
    return SHOTS / name


def bullet_card(s, l, t, w, h, title, items, title_color=ORANGE):
    card(s, l, t, w, h)
    txt(s, l + 0.22, t + 0.15, w - 0.4, 0.35, title, size=16, bold=True, color=title_color)
    txt(s, l + 0.22, t + 0.55, w - 0.4, h - 0.7,
        ["• " + it for it in items], size=13, color=DARK, line_spacing=1.25)


def section_divider(prs, num, title, subtitle):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 5.2, SH, ORANGE)
    txt(s, 0.55, 2.0, 4.2, 1.3, num, size=84, bold=True, color=WHITE)
    txt(s, 0.55, 3.5, 4.3, 0.7, title, size=26, bold=True, color=WHITE)
    rect(s, 0.55, 4.25, 0.9, 0.05, WHITE)
    txt(s, 0.55, 4.5, 4.2, 1.3, subtitle, size=14, color=WHITE, line_spacing=1.15)
    logos(s)
    footer(s, _next_page())
    return s


def simple_table(s, x, y, headers, rows, cols, row_h=0.48, header_h=0.4):
    hx = x
    for hdr, cw in zip(headers, cols):
        rect(s, hx, y, cw, header_h, ORANGE)
        txt(s, hx, y, cw, header_h, hdr, size=12, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        hx += cw + 0.04
    for ri, row in enumerate(rows):
        ry = y + header_h + 0.06 + ri * (row_h + 0.04)
        fill = LIGHT if ri % 2 == 0 else WHITE
        hx = x
        for i, (val, cw) in enumerate(zip(row, cols)):
            card(s, hx, ry, cw, row_h, fill=fill, border=fill)
            highlight = any(k in str(val) for k in ("2,09", "229", "Bon fit", "0 %", "3 383", "ALL"))
            bold = i == 0 or highlight
            fc = GREEN if highlight and i > 0 else DARK
            txt(s, hx + 0.04, ry, cw - 0.08, row_h, val, size=13, bold=bold, color=fc,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            hx += cw + 0.04


def kpi_row(s, items, y=5.35):
    n = len(items)
    gap = 0.18
    w = (12.2 - gap * (n - 1)) / n
    for i, (v, lbl) in enumerate(items):
        x = 0.55 + i * (w + gap)
        card(s, x, y, w, 1.35, fill=LIGHT, border=LINE)
        txt(s, x, y + 0.18, w, 0.55, v, size=22, bold=True, color=ORANGE, align=PP_ALIGN.CENTER)
        txt(s, x + 0.08, y + 0.8, w - 0.16, 0.4, lbl, size=12, color=GRAY, align=PP_ALIGN.CENTER)


def build():
    global _page
    _page = 0
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    blank = prs.slide_layouts[6]

    # ========== TITLE ==========
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SW, SH, ORANGE)
    rect(s, 0, 0, SW, 1.15, WHITE)
    iw, ih = Image.open(UM6P).size
    s.shapes.add_picture(UM6P, Inches(SW - 0.6 - 0.7 * iw / ih), Inches(0.24), height=Inches(0.7))
    iw, ih = Image.open(UMI).size
    s.shapes.add_picture(UMI, Inches(0.6), Inches(0.30), height=Inches(0.62))
    rect(s, 1.0, 2.45, 1.7, 0.05, WHITE)
    txt(s, 1.0, 1.55, 11.3, 0.4, "SOUTENANCE  ·  PROJET DE FIN D'ÉTUDES",
        size=14, bold=True, color=WHITE)
    txt(s, 1.0, 2.65, 11.3, 1.5,
        "UM6P Benguerir — Smart Campus\nEnergy ML",
        size=36, bold=True, color=WHITE, line_spacing=1.0)
    txt(s, 1.0, 4.4, 11.3, 0.9,
        "Pipeline Medallion · Jumeau UM6P · Outage filtré · XGBoost · Isolation Forest\n"
        "Notebook : UM6P_Benguerir_SmartCampus_Energy_ML.ipynb",
        size=16, color=WHITE, line_spacing=1.2)
    txt(s, 1.0, 5.7, 11.3, 0.4, "Achraf ER-RAHOUTI", size=18, bold=True, color=WHITE)
    txt(s, 1.0, 6.2, 11.3, 0.35,
        "Encadré par : Pr. Ali Oubelkacem (UMI)  ·  Pr. Khalid Baba (UM6P)",
        size=13, color=WHITE)
    txt(s, 1.0, 6.7, 11.3, 0.3, "UM6P  |  UMI  —  2025–2026", size=13, bold=True, color=WHITE)

    # ========== AGENDA ==========
    s = prs.slides.add_slide(blank)
    txt(s, 0.6, 0.5, 10.0, 0.55, "PLAN — pipeline + notebook ML", size=28, bold=True, color=ORANGE)
    rect(s, 0.6, 1.15, 1.1, 0.05, ORANGE)
    logos(s)
    agenda = [
        ("01", "Contexte & honnêteté", "Jumeau numérique ≠ compteurs réels"),
        ("02", "Architecture & Pipeline", "Medallion · MQTT/Kafka · ML · Analytics"),
        ("03", "Données & EDA", "Distributions, profils, poles, météo"),
        ("04", "Qualité — outage", "Filtre early + preuve BEFORE/AFTER"),
        ("05", "Prévision & généralisation", "XGBoost 2,09 % · Train/Test bon fit"),
        ("06", "Anomalies IF", "Isolation Forest MLOps + artefacts"),
        ("07", "Bilan jury", "Chiffres · limites · perspectives"),
    ]
    for i, (n, t, d) in enumerate(agenda):
        y = 1.4 + i * 0.72
        txt(s, 0.75, y, 1.0, 0.55, n, size=26, bold=True, color=ORANGE)
        txt(s, 2.0, y + 0.02, 10.0, 0.32, t, size=17, bold=True, color=DARK)
        txt(s, 2.0, y + 0.35, 10.0, 0.28, d, size=13, color=GRAY)
    footer(s, _next_page())

    # ========== 01 CONTEXTE ==========
    section_divider(prs, "01", "Contexte",
                    "Objectif, stack et phrase d'honnêteté")

    s = content(prs, 0, "Objectif & contrainte méthodologique")
    bullet_card(s, 0.55, 1.35, 6.1, 3.6, "Objectif", [
        "Prévoir la charge campus horaire.",
        "Détecter les anomalies opérationnelles.",
        "Chaîne MLOps : features → modèles → MLflow/ONNX.",
        "Notebook unique, reproductible, prêt pour la soutenance.",
    ])
    bullet_card(s, 6.9, 1.35, 5.85, 3.6, "Contrainte (honnêteté)", [
        "Pas d'accès aux compteurs réels UM6P.",
        "Travaux sur un jumeau numérique.",
        "ASHRAE cyclé + météo Benguerir.",
        "Pipeline prêt pour un branchement meters plus tard.",
    ])
    card(s, 0.55, 5.2, 12.2, 1.45, fill=LIGHT, border=LINE)
    txt(s, 0.8, 5.4, 11.7, 1.1, [
        [("Message jury : ", True, ORANGE, 14),
         ("résultats = jumeau numérique, pas meters campus. "
          "La méthode et le pipeline sont prêts pour le réel.", False, DARK, 14)],
    ], size=14, anchor=MSO_ANCHOR.MIDDLE)

    s = content(prs, 0, "Ce que livre le notebook final")
    kpi_row(s, [
        ("17 544 h", "RAW timeline"),
        ("3 383 h", "outage droppé"),
        ("2,09 %", "WAPE XGBoost"),
        ("+0,84 pt", "gap Train/Test"),
        ("ALL PASS", "validation IF"),
    ], y=1.5)
    bullet_card(s, 0.55, 3.2, 12.2, 3.3, "Ordre logique (identique au notebook)", [
        "1. Setup & chargement  →  2. EDA  →  3. Preuve filtre outage",
        "4. Features + Baseline/Ridge/XGBoost  →  5. Train vs Test (overfit)",
        "6. Isolation Forest MLOps  →  7. Export artefacts  →  8. Récap soutenance",
    ])

    # ========== 02 PIPELINE ==========
    section_divider(prs, "02", "Pipeline",
                    "Medallion · MQTT/Kafka · ML · Analytics · Cloud")

    s = content(prs, 1, "Architecture end-to-end")
    fit_image(s, fig("pipeline_total_architecture.png"), 0.55, 1.25, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2,
            "Sources → MQTT/Kafka → Medallion (Bronze/Silver/Gold) → ML/API → Dashboards")

    s = content(prs, 1, "Pipeline détaillé — vue d'ensemble")
    fit_image(s, fig("chart_pipeline_detailed.png"), 0.55, 1.25, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2,
            "Ingestion MQTT → Kafka → PySpark → features → modèles → FastAPI / Cloud Run")

    s = content(prs, 1, "Trois pipelines complémentaires")
    cols = [
        ("Pipeline 1 — Data", "Ingénierie des données", [
            "EMQX (MQTT) + Kafka topics",
            "PySpark Structured Streaming",
            "Delta Lake ACID",
            "Bronze → Silver → Gold",
        ], ORANGE),
        ("Pipeline 2 — AI", "Prévision & anomalies", [
            "Features lags / rolling / météo",
            "XGBoost campus (WAPE 2,09 %)",
            "Isolation Forest + ONNX",
            "MLflow tracking & registry",
        ], GREEN),
        ("Pipeline 3 — Analytics", "Décision & monitoring", [
            "Power BI (vues métier)",
            "Grafana + Prometheus",
            "HorizonX / MQTT live",
            "API Cloud Run /predict",
        ], DARK),
    ]
    cw = 3.9
    for i, (t, sub, items, c) in enumerate(cols):
        x = 0.55 + i * (cw + 0.25)
        card(s, x, 1.35, cw, 5.2)
        rect(s, x, 1.35, cw, 0.7, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        txt(s, x + 0.1, 1.42, cw - 0.2, 0.55, t, size=14, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        txt(s, x + 0.2, 2.2, cw - 0.4, 0.35, sub, size=12, bold=True, color=c)
        txt(s, x + 0.2, 2.7, cw - 0.4, 3.5,
            ["• " + it for it in items], size=13, color=DARK, line_spacing=1.35)

    s = content(prs, 1, "Couches Medallion — Bronze · Silver · Gold")
    layers = [
        ("Bronze", "Ingestion & tampon", [
            "Atterrissage données brutes",
            "EMQX → topics Kafka",
            "Signature HMAC vérifiée",
        ]),
        ("Silver", "Nettoyage & schéma", [
            "PySpark streaming",
            "Schéma strict, débruitage",
            "UTC → local, watermarks",
        ]),
        ("Gold", "Features & serving", [
            "Agrégats métier prêts ML",
            "Tables analytiques",
            "Consommation API / BI",
        ]),
    ]
    for i, (t, sub, items) in enumerate(layers):
        x = 0.55 + i * 4.15
        card(s, x, 1.4, 3.95, 5.1, fill=LIGHT, border=LINE)
        rect(s, x, 1.4, 3.95, 0.85, ORANGE)
        txt(s, x, 1.48, 3.95, 0.4, t, size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        txt(s, x, 1.9, 3.95, 0.3, sub, size=12, color=WHITE, align=PP_ALIGN.CENTER)
        txt(s, x + 0.25, 2.55, 3.45, 3.5,
            ["• " + it for it in items], size=14, color=DARK, line_spacing=1.4)

    s = content(prs, 1, "Démo Data — Kafka & EMQX")
    fit_image(s, shot("kafka_ui_topics.png"), 0.45, 1.3, 6.2, 5.1)
    caption(s, 0.45, 6.5, 6.2, "Kafka UI — topics raw_consumption / raw_weather")
    fit_image(s, shot("emqx_dashboard.png"), 6.9, 1.3, 5.95, 5.1)
    caption(s, 6.9, 6.5, 5.95, "EMQX — broker MQTT campus")

    s = content(prs, 1, "Démo AI — FastAPI & MLflow")
    fit_image(s, shot("fastapi_swagger_docs.png"), 0.45, 1.3, 6.2, 5.1)
    caption(s, 0.45, 6.5, 6.2, "FastAPI Swagger — endpoint /predict")
    fit_image(s, shot("mlflow_experiments.png"), 6.9, 1.3, 5.95, 5.1)
    caption(s, 6.9, 6.5, 5.95, "MLflow — expériences & tracking")

    s = content(prs, 1, "Démo temps réel & cloud")
    fit_image(s, shot("live_mqtt_dashboard.png"), 0.45, 1.3, 6.2, 4.9)
    caption(s, 0.45, 6.3, 6.2, "Dashboard MQTT live / HorizonX")
    fit_image(s, shot("cloud_run_swagger_api.png"), 6.9, 1.3, 5.95, 4.9)
    caption(s, 6.9, 6.3, 5.95, "Cloud Run — API production HTTPS")

    # ========== 03 DATA & EDA ==========
    section_divider(prs, "03", "Données & EDA",
                    "Comprendre la charge avant de modéliser")

    s = content(prs, 2, "Dataset — jumeau UM6P 2024–2025")
    bullet_card(s, 0.55, 1.35, 6.1, 5.1, "Contenu", [
        "Timeline horaire campus (load kW).",
        "Poles / parts de charge.",
        "Météo Benguerir (température, etc.).",
        "Calendrier : heure, jour, week-end.",
        "Source : jumeau numérique exporté.",
    ])
    bullet_card(s, 6.9, 1.35, 5.85, 5.1, "Contrôle qualité", [
        "Vérification timestamps & couverture.",
        "Diagnostic des zéros RAW (flatline).",
        "Corrélations load ↔ météo / calendrier.",
        "Identification outage Jan–Mai 2024.",
        "Décision : filtrer avant features.",
    ])

    s = content(prs, 2, "EDA — distributions & calendrier")
    fit_image(s, fig("01_distributions.png"), 0.55, 1.3, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2, "Notebook §3.1 — distributions de charge et effets calendrier")

    s = content(prs, 2, "EDA — profils temporels")
    fit_image(s, fig("02_profils_temporels.png"), 0.55, 1.3, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2, "Notebook §3.2 — profils horaires / hebdomadaires et série globale")

    s = content(prs, 2, "EDA — poles & météo Benguerir")
    fit_image(s, fig("03_poles_meteo.png"), 0.55, 1.3, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2, "Notebook §3.3 — contribution des poles et variables météo")

    s = content(prs, 2, "EDA — corrélations & zeros RAW")
    fit_image(s, fig("04_correlations_zeros.png"), 0.55, 1.3, 12.2, 5.4)
    caption(s, 0.55, 6.75, 12.2, "Notebook §3.4 — corrélations + diagnostic des heures à 0 kW")

    # ========== 04 OUTAGE ==========
    section_divider(prs, "04", "Qualité — Outage",
                    "Le flatline Jan–Mai n'est pas une anomalie métier")

    s = content(prs, 3, "Problème — flatline Jan–Mai 2024")
    bullet_card(s, 0.55, 1.35, 6.1, 3.55, "Diagnostic", [
        "~3 172 h à 0 kW (≈18 % du RAW).",
        "Mois 1–4 : souvent >90 % d'heures nulles.",
        "IF croyait que 0 kW = baseline normale.",
        "Cause : outage / mapping jumeau.",
    ])
    bullet_card(s, 6.9, 1.35, 5.85, 3.55, "Correction (early filter)", [
        "Cut : event_ts ≥ 2024-05-15.",
        "Seuil : campus_load_kw > 1 kW.",
        "Appliqué AVANT lags / RobustScaler.",
        "dropped_outage_rows = 3 383 (MLflow).",
    ])
    fit_image(s, fig("05_outage_monthly.png"), 0.55, 5.1, 12.2, 1.7)
    caption(s, 0.55, 6.8, 12.2, "Notebook §4 — profil mensuel des zéros (preuve visuelle)")

    s = content(prs, 3, "Preuve BEFORE / AFTER — Isolation Forest")
    simple_table(
        s, 1.2, 1.4,
        ["Métrique", "BEFORE", "AFTER"],
        [
            ("Lignes train", "17 376", "13 993"),
            ("Mean charge anomalie", "6,2 kW", "229,5 kW"),
            ("Anomalies ≤ 1 kW", "8 %", "0 %"),
            ("dropped_outage_rows", "0", "3 383"),
        ],
        [4.4, 3.1, 3.1],
        row_h=0.55,
    )
    card(s, 0.55, 4.55, 12.2, 2.0, fill=LIGHT, border=LINE)
    txt(s, 0.8, 4.75, 11.7, 1.6, [
        [("Checklist : ALL PASS.", True, GREEN, 16),
         ("  IF détecte des écarts opérationnels,", False, DARK, 16)],
        "plus des flatlines capteur. Preuve dans le notebook §4.",
    ], size=15, line_spacing=1.3)

    s = content(prs, 3, "Visualisation BEFORE vs AFTER")
    fit_image(s, fig("06_if_before.png"), 0.45, 1.3, 6.2, 5.2)
    caption(s, 0.45, 6.55, 6.2, "BEFORE — anomalies biaisées vers le zéro")
    fit_image(s, fig("07_if_after.png"), 6.85, 1.3, 6.0, 5.2)
    caption(s, 6.85, 6.55, 6.0, "AFTER — anomalies sur charge réelle")

    # ========== 05 PREVISION ==========
    section_divider(prs, "05", "Prévision",
                    "Baseline · Ridge · XGBoost — split temporel 80/20")

    s = content(prs, 4, "Feature engineering & split temporel")
    bullet_card(s, 0.55, 1.35, 5.5, 5.15, "Features clés", [
        "load_lag_1h / 24h / 168h",
        "rolling_mean / std 24h",
        "Calendrier cyclique (heure, jour)",
        "Météo Benguerir",
        "Poles bruts exclus (anti-fuite)",
        "Shares poles réservées à l'IF",
    ])
    fit_image(s, fig("08_split_temporel.png"), 6.3, 1.35, 6.5, 5.15)
    caption(s, 6.3, 6.55, 6.5, "Notebook §5.1 — split temporel (pas de shuffle)")

    s = content(prs, 4, "Comparaison des modèles — pourquoi XGBoost ?")
    simple_table(
        s, 0.7, 1.35,
        ["Modèle", "WAPE", "RMSE", "MAE", "R²"],
        [
            ("Baseline (lag 1h)", "3,19 %", "10,7", "7,5", "0,89"),
            ("Ridge", "2,62 %", "8,1", "6,2", "0,94"),
            ("XGBoost", "2,09 %", "6,7", "4,9", "0,96"),
        ],
        [3.6, 1.9, 1.9, 1.9, 1.9],
        row_h=0.55,
    )
    fit_image(s, fig("11_model_comparison.png"), 0.55, 3.7, 12.2, 3.0)
    caption(s, 0.55, 6.75, 12.2, "Notebook §5.3 — comparaison visuelle des modèles")

    s = content(prs, 4, "Diagnostic XGBoost")
    fit_image(s, fig("12_xgb_diagnostic.png"), 0.55, 1.25, 12.2, 5.5)
    caption(s, 0.55, 6.8, 12.2, "Notebook §5.4 — prédiction vs réel, résidus, importance des features")

    # ========== 06 FIT + IF ==========
    section_divider(prs, "06", "Généralisation & Anomalies",
                    "Train vs Test · Isolation Forest MLOps")

    s = content(prs, 5, "Contrôle overfitting / underfitting")
    simple_table(
        s, 0.55, 1.35,
        ["Modèle", "WAPE train", "WAPE test", "Gap", "Verdict"],
        [
            ("Baseline", "3,41 %", "3,19 %", "−0,23", "Bon fit"),
            ("Ridge", "2,67 %", "2,62 %", "−0,05", "Bon fit"),
            ("XGBoost", "1,25 %", "2,09 %", "+0,84", "Bon fit"),
        ],
        [2.5, 2.15, 2.15, 1.9, 2.3],
        row_h=0.52,
    )
    card(s, 0.55, 3.7, 12.2, 2.75, fill=LIGHT, border=LINE)
    txt(s, 0.85, 3.95, 11.6, 2.3, [
        [("Règle :", True, ORANGE, 15),
         (" Train & Test mauvais = underfit · Train ≪ Test = overfit · "
          "écart faible + Test bas = généralisation.", False, DARK, 15)],
        "",
        [("Verdict XGBoost :", True, GREEN, 15),
         (" gap +0,84 pt, R² test 0,96 → pas d'overfit grave (bon fit).", False, DARK, 15)],
    ], size=15, line_spacing=1.2)

    s = content(prs, 5, "Preuve visuelle Train / Test")
    fit_image(s, fig("09_overfit_bars.png"), 0.4, 1.25, 6.4, 5.5)
    caption(s, 0.4, 6.8, 6.4, "Notebook §5.3b — WAPE / RMSE Train vs Test")
    fit_image(s, fig("10_overfit_scatter.png"), 7.0, 1.6, 5.9, 4.6)
    caption(s, 7.0, 6.4, 5.9, "Prédiction vs réel (jeu de test)")

    s = content(prs, 5, "Isolation Forest — anomalies opérationnelles")
    bullet_card(s, 0.55, 1.35, 5.4, 5.15, "Résultats", [
        "~140 anomalies (~1 %).",
        "Mean charge anomalie ~230 kW.",
        "Plus de flatlines 0 kW.",
        "Contamination dynamique ~1 %.",
        "MLflow : UM6P-Campus-Energy.",
        "Export : pkl + ONNX.",
    ])
    fit_image(s, fig("13_isolation_forest.png"), 6.2, 1.35, 6.6, 5.15)
    caption(s, 6.2, 6.55, 6.6, "Notebook §6 — série + flags d'anomalies")

    s = content(prs, 5, "Export artefacts & livrables")
    items = [
        ("um6p_xgb_campus.pkl", "Modèle prévision XGBoost"),
        ("um6p_if_campus.pkl", "Isolation Forest (joblib)"),
        ("um6p_if_campus.onnx", "Inférence ONNX légère"),
        ("um6p_if_campus_meta.json", "Métadonnées / features"),
        ("Notebook final", "UM6P_Benguerir_SmartCampus_Energy_ML.ipynb"),
    ]
    for i, (name, desc) in enumerate(items):
        y = 1.4 + i * 0.95
        card(s, 0.55, y, 12.2, 0.82, fill=LIGHT, border=LINE)
        rect(s, 0.55, y, 0.18, 0.82, ORANGE)
        txt(s, 1.0, y + 0.12, 7.5, 0.55, name, size=16, bold=True, color=DARK)
        txt(s, 8.6, y + 0.2, 3.8, 0.45, desc, size=13, color=GRAY)

    # ========== 07 BILAN ==========
    section_divider(prs, "07", "Bilan",
                    "Chiffres clés, limites et perspectives")

    s = content(prs, 6, "Récapitulatif soutenance")
    simple_table(
        s, 0.7, 1.4,
        ["Bloc", "Résultat"],
        [
            ("Pipeline", "Medallion MQTT/Kafka/Spark · FastAPI · Cloud Run"),
            ("Dataset", "Jumeau UM6P · 17 544 h RAW → ~14 k clean"),
            ("Outage", "3 383 h droppées · ALL PASS (6 → ~230 kW)"),
            ("XGBoost", "WAPE 2,09 % · R² 0,96 · meilleur vs Baseline/Ridge"),
            ("Généralisation", "Gap Train/Test +0,84 pt → bon fit"),
            ("IF", "Anomalies opérationnelles · MLflow + ONNX"),
        ],
        [3.2, 8.5],
        row_h=0.5,
    )
    card(s, 0.55, 5.5, 12.2, 1.2, fill=GREEN, border=GREEN)
    txt(s, 0.85, 5.7, 11.6, 0.85, [
        [("1 phrase jury : ", True, WHITE, 14),
         ("après filtre outage, XGBoost ~2 % WAPE et IF détecte des écarts "
          "réels — sur un jumeau, prêt pour compteurs réels.", False, WHITE, 14)],
    ], size=14, anchor=MSO_ANCHOR.MIDDLE)

    s = content(prs, 6, "Limites & perspectives")
    bullet_card(s, 0.55, 1.35, 6.1, 5.15, "Limites (honnêtes)", [
        "Jumeau ≠ audit ONEE / meters campus.",
        "IF unsupervised : pas de F1 terrain.",
        "Contamination ~1 % = hypothèse.",
        "Spikes courts 2025 flaggés (OK).",
    ])
    bullet_card(s, 6.9, 1.35, 5.85, 5.15, "Perspectives", [
        "Brancher compteurs réels UM6P.",
        "Actuateurs HVAC + économies MAD.",
        "Power BI sur couche Gold.",
        "Calibration IF avec labels terrain.",
    ])

    # ========== MERCI ==========
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SW, SH, ORANGE)
    rect(s, 0, 0, SW, 1.15, WHITE)
    iw, ih = Image.open(UM6P).size
    s.shapes.add_picture(UM6P, Inches(SW - 0.6 - 0.7 * iw / ih), Inches(0.24), height=Inches(0.7))
    iw, ih = Image.open(UMI).size
    s.shapes.add_picture(UMI, Inches(0.6), Inches(0.30), height=Inches(0.62))
    rect(s, SW / 2 - 1.4, 2.7, 2.8, 0.04, WHITE)
    txt(s, 0.6, 3.0, 12.1, 1.0, "MERCI", size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, 0.6, 4.2, 12.1, 0.45, "Questions et discussion", size=22, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, 0.6, 5.2, 12.1, 0.4, "Achraf ER-RAHOUTI", size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, 0.6, 5.7, 12.1, 0.35,
        "Encadré par : Pr. Ali Oubelkacem (UMI)  ·  Pr. Khalid Baba (UM6P)",
        size=14, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, 0.6, 6.3, 12.1, 0.35,
        "Démo : UM6P_Benguerir_SmartCampus_Energy_ML.ipynb",
        size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    saved = []
    for target in (OUT, OUT_COMPLETE):
        try:
            prs.save(str(target))
            saved.append(target)
            print(f"SAVED: {target} ({len(prs.slides)} slides)")
        except PermissionError:
            alt = PRES_DIR / f"{target.stem}_NEW.pptx"
            prs.save(str(alt))
            saved.append(alt)
            print(f"LOCKED {target.name} -> saved {alt.name}")

    dated = PRES_DIR / "Presentation_PFE_Energie_2026-07-22.pptx"
    try:
        shutil.copy2(saved[0], dated)
        print(f"COPIED: {dated}")
    except Exception as e:
        print(f"dated copy skip: {e}")

    return saved


if __name__ == "__main__":
    build()
