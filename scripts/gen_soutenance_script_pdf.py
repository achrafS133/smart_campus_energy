"""Generate PDF from docs/soutenance-script.md using reportlab."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def md_inline_to_reportlab(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', text)
    text = text.replace("&", "&amp;").replace("<b>", "§B§").replace("</b>", "§/B§")
    text = (
        text.replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("§B§", "<b>")
        .replace("§/B§", "</b>")
    )
    return text


def parse_markdown(md_path: Path) -> list:
    text = md_path.read_text(encoding="utf-8")
    story: list = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=16,
        spaceAfter=8,
        textColor=colors.HexColor("#1a365d"),
    )
    h2_style = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=6,
        textColor=colors.HexColor("#2c5282"),
    )
    slide_style = ParagraphStyle(
        "Slide",
        parent=styles["Heading3"],
        fontSize=10,
        spaceBefore=8,
        spaceAfter=4,
        textColor=colors.HexColor("#2d3748"),
        backColor=colors.HexColor("#edf2f7"),
        borderPadding=4,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        alignment=TA_LEFT,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.grey,
        spaceAfter=2,
    )
    dur_style = ParagraphStyle(
        "Dur",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#4a5568"),
        spaceAfter=4,
        leftIndent=6,
    )

    lines = text.splitlines()
    i = 0
    in_qr = False
    qr_rows: list[list[str]] = []

    while i < len(lines):
        line = lines[i]

        if line.startswith("# "):
            story.append(Paragraph(md_inline_to_reportlab(line[2:]), title_style))
            i += 1
            continue

        if line.startswith("## "):
            heading = line[3:]
            if heading.startswith("Aide-mémoire"):
                in_qr = True
            story.append(Paragraph(md_inline_to_reportlab(heading), h2_style))
            i += 1
            continue

        if line.startswith("|") and not in_qr:
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            rows = []
            for ti, tl in enumerate(table_lines):
                if re.match(r"^\|[-:\s|]+\|$", tl):
                    continue
                cells = [c.strip() for c in tl.strip("|").split("|")]
                rows.append(cells)
            if rows:
                t = Table(rows, repeatRows=1)
                t.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 4),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                            ("TOPPADDING", (0, 0), (-1, -1), 3),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                        ]
                    )
                )
                story.append(t)
                story.append(Spacer(1, 6))
            continue

        if in_qr and line.startswith("|"):
            if re.match(r"^\|[-:\s|]+\|$", line):
                i += 1
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            qr_rows.append(cells)
            i += 1
            continue

        if in_qr and qr_rows and not line.startswith("|"):
            t = Table(qr_rows, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(t)
            qr_rows = []
            in_qr = False

        if line.startswith("--- Slide"):
            slide_title = line.replace("---", "").strip()
            story.append(Spacer(1, 4))
            story.append(Paragraph(md_inline_to_reportlab(slide_title), slide_style))
            i += 1
            continue

        if line.strip() == "---":
            i += 1
            continue

        if line.startswith("**Orateur") or line.startswith("**Établissement") or line.startswith("**Projet") or line.startswith("**Support") or line.startswith("**Encadrement"):
            story.append(Paragraph(md_inline_to_reportlab(line), meta_style))
            i += 1
            continue

        if line.startswith("**Durée :"):
            story.append(Paragraph(md_inline_to_reportlab(line), dur_style))
            i += 1
            continue

        if line.startswith("> "):
            story.append(
                Paragraph(
                    f"<i>{md_inline_to_reportlab(line[2:])}</i>",
                    ParagraphStyle("Quote", parent=body_style, textColor=colors.HexColor("#4a5568")),
                )
            )
            i += 1
            continue

        if line.startswith("**Chiffres"):
            story.append(Paragraph(md_inline_to_reportlab(line), body_style))
            i += 1
            continue

        if line.startswith("*Script"):
            story.append(Spacer(1, 8))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
            story.append(Paragraph(f"<i>{md_inline_to_reportlab(line.strip('*'))}</i>", meta_style))
            i += 1
            continue

        if line.strip():
            story.append(Paragraph(md_inline_to_reportlab(line), body_style))
        i += 1

    if qr_rows:
        t = Table(qr_rows, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ]
            )
        )
        story.append(t)

    return story


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    md_path = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "docs" / "soutenance-script.md"
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "docs" / "soutenance-script.pdf"

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Script oral — Soutenance PFE CAMPUS Ω",
        author="Achraf ER-RAHOUTI",
    )
    story = parse_markdown(md_path)
    doc.build(story)
    print(f"PDF written: {out_path}")


if __name__ == "__main__":
    main()
