# -*- coding: utf-8 -*-
"""Page de garde jury — 1 slide PPTX + PDF (noms corrigés Oubelkacem)."""
from __future__ import annotations

import sys
from pathlib import Path

# Allow imports from deliverables/presentation
PRES = Path(__file__).resolve().parents[1] / "deliverables" / "presentation"
sys.path.insert(0, str(PRES))

from pptx import Presentation  # noqa: E402
from pptx.util import Inches  # noqa: E402

from build_jury_minimal import slide_title_minimal  # noqa: E402
from build_jury_fsdm_style import SH, SW, blank  # noqa: E402

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_PPTX = ROOT / "deliverables" / "presentation" / "PAGE_DE_GARDE_JURY_ACHRAF.pptx"
OUT_PDF = ROOT / "docs" / "PAGE_DE_GARDE_JURY_ACHRAF.pdf"
DESKTOP_PPTX = Path(r"C:\Users\MSI\Desktop\PAGE_DE_GARDE_JURY_ACHRAF.pptx")
DESKTOP_PDF = Path(r"C:\Users\MSI\Desktop\PAGE_DE_GARDE_JURY_ACHRAF.pdf")


def build_pptx() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    s = blank(prs)
    slide_title_minimal(s)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


def build_pdf() -> Path:
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "T",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1a365d"),
        alignment=1,
        spaceAfter=12,
    )
    sub = ParagraphStyle(
        "S",
        parent=styles["Normal"],
        fontSize=12,
        alignment=1,
        spaceAfter=8,
        leading=16,
    )
    body = ParagraphStyle("B", parent=styles["Normal"], fontSize=11, alignment=1, leading=14)
    warn = ParagraphStyle(
        "W",
        parent=styles["Normal"],
        fontSize=10,
        alignment=1,
        textColor=colors.HexColor("#c53030"),
        spaceBefore=10,
    )

    story = [
        Spacer(1, 2.5 * cm),
        Paragraph("Soutenance de Projet de Fin d'Études", sub),
        Paragraph(
            "Master Sciences des Données et Intelligence Artificielle (SDIA)<br/>"
            "Université Moulay Ismaïl de Meknès",
            body,
        ),
        Spacer(1, 0.8 * cm),
        Paragraph(
            "<b>Plateforme d'Analyse Énergétique Dynamique</b><br/>"
            "d'un Smart Campus basée sur le Jumeau Numérique et le MLOps",
            title,
        ),
        Spacer(1, 0.5 * cm),
        Paragraph("Soutenu le <b>8 septembre 2026</b>", body),
        Spacer(1, 0.8 * cm),
        Paragraph("<b>ACHRAF ER-RAHOUTI</b>", ParagraphStyle("N", parent=body, fontSize=14)),
        Spacer(1, 1.2 * cm),
        Paragraph(
            "<b>Encadré par :</b><br/>"
            "Pr. Ali Oubelkacem (UMI)<br/>"
            "Pr. Khalid Baba (UM6P — AIDA)",
            body,
        ),
        Spacer(1, 0.6 * cm),
        Paragraph(
            "<b>Membres du jury :</b><br/>"
            "Pr. Oubelkacem<br/>"
            "Pr. Bourray<br/>"
            "Pr. Lahjouji",
            body,
        ),
        Spacer(1, 0.8 * cm),
        Paragraph("Année universitaire 2025/2026", body),
        Paragraph("<b>❌ Ne pas écrire « Oubelkasem » — toujours Oubelkacem</b>", warn),
    ]

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    doc.build(story)
    return OUT_PDF


def main() -> None:
    pptx = build_pptx()
    pdf = build_pdf()
    import shutil

    for src, dst in ((pptx, DESKTOP_PPTX), (pdf, DESKTOP_PDF)):
        shutil.copy2(src, dst)
        print("OUT", dst)
    print("OK — page de garde corrigée (Oubelkacem)")


if __name__ == "__main__":
    main()
