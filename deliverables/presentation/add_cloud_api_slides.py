# -*- coding: utf-8 -*-
"""Append Cloud Run / Swagger screenshot slides before MERCI (notebook slides unchanged)."""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

from PIL import Image
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

import build_presentation_um6p_notebook as bpn

OUT = bpn.OUT
API_SHOTS = (
    bpn.ROOT
    / "Smart-Eng"
    / "project"
    / "docs"
    / "screenshots"
    / "swagger-cloud-run"
)

API_SLIDES = [
    (
        "01_api_overview.png",
        "API — Vue d'ensemble",
        "FastAPI sur Cloud Run · LightGBM · IF · drift PSI",
    ),
    (
        "02_health_validate.png",
        "GET /health?validate=true",
        "Health-check + prédiction smoke test en production",
    ),
    (
        "03_model_info.png",
        "GET /model-info",
        "Métadonnées du modèle actif (LightGBM campus)",
    ),
    (
        "04_predict_realistic.png",
        "POST /predict",
        "Prévision horaire campus (~233 kW, features UM6P)",
    ),
    (
        "05_anomaly_normal.png",
        "POST /anomaly — charge normale",
        "Isolation Forest · score normal (~235 kW)",
    ),
    (
        "06_anomaly_detected.png",
        "POST /anomaly — anomalie détectée",
        "Charge nulle / parts invalides → flag anomalie",
    ),
    (
        "07_swagger_live_docs.png",
        "Documentation Swagger live",
        "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs",
    ),
]


def _delete_last_slide(prs) -> None:
    sld_lst = prs.slides._sldIdLst
    r_id = sld_lst[-1].rId
    prs.part.drop_rel(r_id)
    sld_lst.remove(sld_lst[-1])


def _add_merci_slide(prs) -> None:
    blank = prs.slide_layouts[6]
    s = prs.slides.add_slide(blank)
    bpn.rect(s, 0, 0, bpn.SW, bpn.SH, bpn.ORANGE)
    bpn.rect(s, 0, 0, bpn.SW, 1.15, bpn.WHITE)
    iw, ih = Image.open(bpn.UM6P).size
    s.shapes.add_picture(
        bpn.UM6P,
        Inches(bpn.SW - 0.6 - 0.7 * iw / ih),
        Inches(0.24),
        height=Inches(0.7),
    )
    iw, ih = Image.open(bpn.UMI).size
    s.shapes.add_picture(bpn.UMI, Inches(0.6), Inches(0.30), height=Inches(0.62))
    bpn.rect(s, bpn.SW / 2 - 1.4, 2.7, 2.8, 0.04, bpn.WHITE)
    bpn.txt(
        s, 0.6, 3.0, 12.1, 1.0, "MERCI",
        size=52, bold=True, color=bpn.WHITE, align=PP_ALIGN.CENTER,
    )
    bpn.txt(
        s, 0.6, 4.2, 12.1, 0.45, "Questions et discussion",
        size=22, color=bpn.WHITE, align=PP_ALIGN.CENTER,
    )
    bpn.txt(
        s, 0.6, 5.2, 12.1, 0.4, "Achraf ER-RAHOUTI",
        size=20, bold=True, color=bpn.WHITE, align=PP_ALIGN.CENTER,
    )
    bpn.txt(
        s, 0.6, 5.7, 12.1, 0.35,
        "Encadré par : Pr. Ali Oubelkacem (UMI)  ·  Pr. Khalid Baba (UM6P)",
        size=14, color=bpn.WHITE, align=PP_ALIGN.CENTER,
    )
    bpn.txt(
        s, 0.6, 6.3, 12.1, 0.35,
        "Démo : UM6P_Benguerir_SmartCampus_Energy_ML.ipynb",
        size=14, bold=True, color=bpn.WHITE, align=PP_ALIGN.CENTER,
    )


def add_cloud_api_slides(source: Path | None = None) -> Path:
    src = source or OUT
    if not src.is_file():
        raise FileNotFoundError(f"Presentation not found: {src}")

    if src == OUT:
        backup = OUT.with_name(f"{OUT.stem}_backup_{date.today().isoformat()}.pptx")
        shutil.copy2(OUT, backup)
        print(f"BACKUP: {backup}")

    prs = bpn.Presentation(str(src))
    original_count = len(prs.slides)
    print(f"LOADED: {original_count} slides from {src.name}")

    _delete_last_slide(prs)
    bpn._page = original_count - 1

    bpn.section_divider(
        prs,
        "08",
        "Déploiement",
        "MLOps · Google Cloud Run\nFastAPI · MLflow · monitoring drift",
    )

    s = bpn.content(prs, 6, "Pipeline MLOps en production")
    bpn.bullet_card(
        s,
        0.55,
        1.35,
        5.85,
        5.15,
        "Stack servie",
        [
            "Image Docker → Cloud Run (europe-west1).",
            "Modèle : LightGBM campus (WAPE ~2,07 %).",
            "Anomaly : Isolation Forest (Production).",
            "Drift : PSI via GET /drift + Prometheus.",
        ],
    )
    bpn.bullet_card(
        s,
        6.9,
        1.35,
        5.85,
        5.15,
        "Endpoints clés",
        [
            "GET /health · /model-info · /drift",
            "POST /predict · /anomaly",
            "GET /metrics (Grafana)",
            "Swagger : /docs (capture live)",
        ],
    )
    bpn.kpi_row(
        s,
        [
            ("~2,07 %", "WAPE test"),
            ("22", "Features forecast"),
            ("Cloud Run", "Production"),
        ],
        y=5.35,
    )

    for fname, title, cap in API_SLIDES:
        img = API_SHOTS / fname
        s = bpn.content(prs, 6, title)
        bpn.card(s, 0.55, 1.35, 12.2, 5.45)
        bpn.fit_image(s, img, 0.65, 1.45, 12.0, 5.25)
        bpn.caption(s, 0.55, 6.85, 12.2, cap)

    _add_merci_slide(prs)

    try:
        prs.save(str(OUT))
        saved = OUT
    except PermissionError:
        alt = OUT.with_name(f"{OUT.stem}_with_api.pptx")
        prs.save(str(alt))
        saved = alt
        print(f"LOCKED {OUT.name} -> saved {alt.name}")

    print(f"SAVED: {saved} ({len(prs.slides)} slides, +{len(prs.slides) - original_count} new)")
    return saved


if __name__ == "__main__":
    backup = OUT.with_name(f"{OUT.stem}_backup_{date.today().isoformat()}.pptx")
    source = backup if backup.is_file() else OUT
    add_cloud_api_slides(source)
