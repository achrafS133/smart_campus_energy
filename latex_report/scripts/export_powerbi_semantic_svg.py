"""Export powerbi_semantic_model.svg -> PDF for pdflatex."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SVG = ROOT / "latex_report" / "figures" / "ch2_ch3" / "powerbi_semantic_model.svg"
PDF = SVG.with_suffix(".pdf")
PDF_COPY = ROOT / "latex_report" / "figures" / "pipelines" / "screenshots" / "powerbi_semantic_model.pdf"


def main() -> None:
    if not SVG.exists():
        raise FileNotFoundError(SVG)

    from reportlab.graphics import renderPDF
    from svglib.svglib import svg2rlg

    drawing = svg2rlg(str(SVG))
    if drawing is None:
        raise RuntimeError(f"Failed to parse SVG: {SVG}")

    PDF.parent.mkdir(parents=True, exist_ok=True)
    renderPDF.drawToFile(drawing, str(PDF))
    PDF_COPY.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PDF, PDF_COPY)
    print(f"Wrote {PDF} ({PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
