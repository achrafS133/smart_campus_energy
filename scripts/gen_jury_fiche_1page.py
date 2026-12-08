# -*- coding: utf-8 -*-
"""One-page jury cheat sheet PDF."""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs" / "jury-fiche-1page.pdf"
    desktop = Path(r"C:\Users\MSI\Desktop\jury-fiche-1page.pdf")

    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "T",
        parent=styles["Heading1"],
        fontSize=14,
        textColor=colors.HexColor("#1a365d"),
        spaceAfter=4,
    )
    warn = ParagraphStyle(
        "W",
        parent=styles["Normal"],
        fontSize=9,
        leading=11,
        backColor=colors.HexColor("#fff5f5"),
        borderPadding=6,
    )
    h = ParagraphStyle(
        "H",
        parent=styles["Heading2"],
        fontSize=9,
        textColor=colors.HexColor("#2c5282"),
        spaceBefore=5,
        spaceAfter=2,
    )
    body = ParagraphStyle("B", parent=styles["Normal"], fontSize=7.5, leading=9)

    story = [
        Paragraph("FICHE JURY — CAMPUS Ω — Achraf ER-RAHOUTI — 08/09/2026", title),
        Spacer(1, 0.15 * cm),
        Paragraph(
            "<b>⚠ NOMS :</b> Encadrants : <b>Pr. Ali Oubelkacem</b> (UMI) · "
            "<b>Pr. Khalid Baba</b> (UM6P). Jury : <b>Pr. Oubelkacem</b> · Bourray · Lahjouji. "
            "<b>❌ PAS « Oubelkasem »</b> (avec s). Remerciements slide 30 : Oubelkacem + Baba + AIDA.",
            warn,
        ),
        Paragraph("CHIFFRES", h),
        Paragraph(
            "WAPE <b>2,07 %</b> · RMSE 6,53 kW · R² 0,96 · gate &lt; 3 % · IF ~140 (~1 %) · "
            "cutoff <b>2024-05-15</b> · 23 Um6pFeatures · 385 968 lignes brutes",
            body,
        ),
        Paragraph("URLS · FASTAPI SAFE", h),
        Paragraph(
            ":8000/docs · :5000 · :3000 · :8091 · Live : <b>/health?validate=true</b> → "
            "/model-info → /drift · jamais /retrain",
            body,
        ),
    ]

    slides = [
        ("1", "Bonjour · titre · Oubelkacem + Baba"),
        ("2", "Plan 6 blocs"),
        ("3-5", "Contexte UM6P · campus"),
        ("6-7", "Problématique · pas live · WAPE < 3 %"),
        ("8", "Outage · cutoff 15/05"),
        ("9", "Solution MLOps · LGBM + IF"),
        ("10-11", "16 outils"),
        ("12-13", "8 modèles → LightGBM"),
        ("14", "IF · ~1 %"),
        ("15", "MLflow"),
        ("16", "FastAPI (capture)"),
        ("17-18", "Partie 4 · 3 phases"),
        ("19", "P1 local Docker"),
        ("20", "P2 cloud GCP"),
        ("21", "Grafana"),
        ("22-25", "Power BI · PSI moniteur"),
        ("26-27", "P3 agent"),
        ("28-29", "Défis · Perspectives"),
        ("30", "Conclusion · Oubelkacem"),
        ("31", "Merci · Q&R"),
    ]
    tbl = Table([["#", "Dis"]] + slides, colWidths=[1.0 * cm, 16.5 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story += [
        Paragraph("FIL SLIDES", h),
        tbl,
        Paragraph("Q&R", h),
        Paragraph(
            "Données = jumeau AIDA · LGBM = 8 modèles · IF = non supervisé · "
            "PSI = moniteur · split 80/20 temporel sans shuffle",
            body,
        ),
    ]

    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.0 * cm,
        bottomMargin=1.0 * cm,
    )
    doc.build(story)
    print("PDF:", out)
    try:
        import shutil

        shutil.copy2(out, desktop)
        print("COPY:", desktop)
    except OSError as e:
        print("WARN copy desktop:", e)


if __name__ == "__main__":
    main()
