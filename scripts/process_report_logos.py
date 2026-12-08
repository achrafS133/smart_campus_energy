"""Process local logo assets for latex_report/figures/ch2_ch3/logos/."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "latex_report" / "figures" / "ch2_ch3" / "logos"
TMP = Path(__import__("tempfile").gettempdir()) / "campus_omega_logo_local"
DRAWIO = REPO / "docs" / "architecture" / "drawio" / "icons"
PIPELINE = REPO / "latex_report" / "figures" / "pipelines" / "icons"
MAX_PX = 512

SVG_MAP = {
    "kafka.pdf": ["apachekafka.svg", "kafka.svg"],
    "spark.pdf": ["apachespark.svg", "spark.svg"],
    "mqtt.pdf": ["mosquitto.svg", "eclipsemosquitto.svg"],
    "gcp.pdf": ["googlecloud.svg", "gcp.svg"],
    "pubsub.pdf": ["pubsub.svg", "googlecloud.svg"],
    "powerbi.pdf": ["powerbi.svg"],
    "mlflow.pdf": ["mlflow.svg"],
    "huggingface.pdf": ["huggingface.svg"],
    "lightgbm.pdf": ["lightgbm.svg"],
    "minio.pdf": ["minio.svg"],
    "qdrant.pdf": ["qdrant.svg"],
    "parquet.pdf": ["parquet.svg", "apacheparquet.svg"],
    "langgraph.pdf": ["langgraph.svg"],
}

PNG_OVERRIDES = {
    "powerbi.png": REPO / "logo_powerbi.png",
    "nvidia.png": REPO / "Nvidia-Logo-2006-present.jpg",
}


def resize_png(path: Path) -> None:
    img = Image.open(path)
    if path.suffix.lower() in {".jpg", ".jpeg"} or img.mode == "RGB":
        img = img.convert("RGB")
    elif img.mode != "RGBA":
        img = img.convert("RGBA")
    w, h = img.size
    if max(w, h) > MAX_PX:
        ratio = MAX_PX / max(w, h)
        img = img.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)
    if path.suffix.lower() in {".jpg", ".jpeg"}:
        out = path.with_suffix(".png")
        if path.suffix.lower() in {".jpg", ".jpeg"} and path.name.startswith("nvidia"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img)
            bg.save(out, "PNG", optimize=True)
        else:
            img.save(out, "PNG", optimize=True)
        return
    img.save(path, "PNG", optimize=True)


def png_from_local(name: str, src: Path) -> None:
    dst = OUT / name
    if not src.exists():
        print(f"SKIP missing {src}", file=sys.stderr)
        return
    if src.suffix.lower() in {".jpg", ".jpeg"}:
        img = Image.open(src)
        if name == "nvidia.png":
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
            bg.save(dst, "PNG", optimize=True)
        else:
            img.convert("RGB").save(dst, "PNG", optimize=True)
    else:
        dst.write_bytes(src.read_bytes())
    resize_png(dst)
    print(f"PNG override {name} <- {src.name}")


def find_svg(candidates: list[str]) -> Path | None:
    for name in candidates:
        for base in (TMP, DRAWIO, PIPELINE):
            p = base / name
            if p.exists() and p.stat().st_size > 100:
                return p
    return None


def svg_to_pdf(pdf_name: str, candidates: list[str]) -> bool:
    svg = find_svg(candidates)
    if svg is None:
        print(f"SKIP PDF {pdf_name}: no SVG", file=sys.stderr)
        return False
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPDF

    drawing = svg2rlg(str(svg))
    if drawing is None:
        print(f"SKIP PDF {pdf_name}: svg2rlg failed for {svg}", file=sys.stderr)
        return False
    renderPDF.drawToFile(drawing, str(OUT / pdf_name))
    print(f"PDF {pdf_name} <- {svg}")
    return True


def mlflow_from_png() -> None:
    src = REPO / "MLflow-logo-final-black.png"
    if not src.exists():
        src = TMP / "mlflow_local.png"
    if not src.exists():
        return
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    img = Image.open(src)
    w, h = img.size
    scale = min(200 / w, 200 / h)
    pw, ph = w * scale, h * scale
    pdf = OUT / "mlflow.pdf"
    c = canvas.Canvas(str(pdf), pagesize=(pw + 4, ph + 4))
    c.drawImage(ImageReader(str(src)), 2, 2, width=pw, height=ph, mask="auto")
    c.save()
    print(f"PDF mlflow.pdf <- {src.name} (official black logo)")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    for name, src in PNG_OVERRIDES.items():
        png_from_local(name, src)

    for png in OUT.glob("*.png"):
        if png.name not in PNG_OVERRIDES:
            try:
                resize_png(png)
            except Exception as exc:
                print(f"WARN resize {png.name}: {exc}", file=sys.stderr)

    mlflow_from_png()

    for pdf_name, candidates in SVG_MAP.items():
        if pdf_name == "mlflow.pdf":
            continue
        svg_to_pdf(pdf_name, candidates)

    # Also refresh PNG versions for tools referenced as .png in tex where we have drawio SVG
    png_from_svg = {
        "kafka.png": ["apachekafka.svg"],
        "spark.png": ["apachespark.svg"],
        "mqtt.png": ["mosquitto.svg", "eclipsemosquitto.svg"],
        "gcp.png": ["googlecloud.svg"],
        "pubsub.png": ["pubsub.svg", "googlecloud.svg"],
    }
    has_cairo = False
    try:
        import cairosvg  # noqa: F401

        has_cairo = True
    except (ImportError, OSError):
        has_cairo = False

    if has_cairo:
        for png_name, candidates in png_from_svg.items():
            svg = find_svg(candidates)
            if svg:
                dst = OUT / png_name
                cairosvg.svg2png(url=str(svg), write_to=str(dst), output_width=512)
                resize_png(dst)
                print(f"PNG {png_name} <- {svg.name} (cairo)")

    print(f"Done -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
