#!/usr/bin/env python3
"""Embed service logos in CAMPUS Omega .drawio files (PNG shape=image, draw.io Desktop safe)."""

from __future__ import annotations

import base64
import io
import re
import shutil
import sys
import html as html_module
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Install PyMuPDF: pip install pymupdf", file=sys.stderr)
    sys.exit(1)

try:
    from PIL import Image
except ImportError:
    print("Install Pillow: pip install pillow", file=sys.stderr)
    sys.exit(1)

DRAWIO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DRAWIO_DIR.parents[2]
LATEX_LOGOS_DIR = REPO_ROOT / "latex_report" / "figures" / "logos"
ICONS_DIR = DRAWIO_DIR / "icons"
PNG_SIZE = 128
ICON_DISPLAY = 48

# Internal icon key -> filename under latex_report/figures/logos/
LATEX_ICON_FILES: dict[str, str] = {
    "apachekafka": "kafka.png",
    "gitlab": "gitlab.png",
    "mlflow": "mlflow.pdf",
    "grafana": "grafana.png",
    "prometheus": "prometheus.png",
    "fastapi": "fastapi.png",
    "python": "python.png",
    "docker": "docker.png",
    "googlecloud": "gcp.png",
    "apachespark": "spark.png",
    "huggingface": "huggingface.pdf",
    "mosquitto": "mqtt.png",
    "emqx": "mqtt.png",
    "minio": "minio.pdf",
    "react": "react.png",
    "ollama": "ollama.png",
    "scikitlearn": "sklearn.png",
    "lightgbm": "lightgbm.pdf",
    "powerbi": "powerbi.png",
    "pubsub": "pubsub.png",
    "cloudstorage": "gcs.png",
    "cloudrun": "cloudrun.png",
    "vertex": "gcp.png",
    "dataproc": "spark.png",
    "cloudsql": "gcp.png",
    "cloudbuild": "gcp.png",
    "artifactregistry": "gcp.png",
    "gold": "parquet.pdf",
}

ICON_SOURCE: dict[str, str] = {}

DOWNLOADS: dict[str, tuple[str, str] | None] = {
    "apachekafka": ("apachekafka", "231F20"),
    "gitlab": ("gitlab", "FC6D26"),
    "mlflow": ("mlflow", "0194E2"),
    "grafana": ("grafana", "F46800"),
    "prometheus": ("prometheus", "E6522C"),
    "fastapi": ("fastapi", "009688"),
    "python": ("python", "3776AB"),
    "docker": ("docker", "2496ED"),
    "googlecloud": ("googlecloud", "4285F4"),
    "apachespark": ("apachespark", "E25A1C"),
    "huggingface": ("huggingface", "FFD21E"),
    "mosquitto": ("eclipsemosquitto", "3C5280"),
    "minio": ("minio", "C72E49"),
    "redis": ("redis", "FF4438"),
    "postgresql": ("postgresql", "4169E1"),
    "react": ("react", "61DAFB"),
    "ollama": ("ollama", "000000"),
    "scikitlearn": ("scikitlearn", "F7931E"),
    "lightgbm": ("python", "00529B"),
    "powerbi": None,
    "emqx": None,
    "iot": None,
    "bronze": None,
    "silver": None,
    "gold": None,
    "delta": None,
    "generic_etl": None,
    "vertex": None,
    "pubsub": None,
    "dataproc": None,
    "cloudstorage": None,
    "cloudsql": None,
    "cloudbuild": None,
    "artifactregistry": None,
    "cloudrun": None,
    "feast": None,
}

CUSTOM_SVGS: dict[str, str] = {
    "emqx": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#5200A4"/><text x="32" y="38" text-anchor="middle" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="#fff">EMQX</text></svg>""",
    "iot": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="28" fill="none" stroke="#4285F4" stroke-width="3"/><circle cx="32" cy="32" r="6" fill="#4285F4"/><path d="M32 8v12M32 44v12M8 32h12M44 32h12" stroke="#4285F4" stroke-width="3"/></svg>""",
    "bronze": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><polygon points="32,4 60,54 4,54" fill="#CD7F32"/><text x="32" y="48" text-anchor="middle" font-size="10" fill="#fff" font-family="Arial">BR</text></svg>""",
    "silver": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><polygon points="32,4 60,54 4,54" fill="#9AA0A6"/><text x="32" y="48" text-anchor="middle" font-size="10" fill="#fff" font-family="Arial">SV</text></svg>""",
    "gold": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><polygon points="32,4 60,54 4,54" fill="#FBBC04"/><text x="32" y="48" text-anchor="middle" font-size="10" fill="#202124" font-family="Arial">GD</text></svg>""",
    "delta": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="28" fill="#00ADD4"/><text x="32" y="38" text-anchor="middle" font-size="14" font-weight="700" fill="#fff" font-family="Arial">Delta</text></svg>""",
    "generic_etl": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="8" y="20" width="48" height="24" rx="4" fill="#5F6368"/><path d="M20 32h24M36 26l6 6-6 6" stroke="#fff" stroke-width="3" fill="none"/></svg>""",
    "feast": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#006E46"/><text x="32" y="38" text-anchor="middle" font-size="13" font-weight="700" fill="#fff" font-family="Arial">Feast</text></svg>""",
    "vertex": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="30" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">Vertex</text><text x="32" y="44" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">AI</text></svg>""",
    "pubsub": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="36" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">Pub/Sub</text></svg>""",
    "dataproc": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="36" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">Dataproc</text></svg>""",
    "cloudstorage": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="30" text-anchor="middle" font-size="10" fill="#fff" font-family="Arial">Cloud</text><text x="32" y="44" text-anchor="middle" font-size="10" fill="#fff" font-family="Arial">Storage</text></svg>""",
    "cloudsql": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="36" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">Cloud SQL</text></svg>""",
    "cloudbuild": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="36" text-anchor="middle" font-size="11" fill="#fff" font-family="Arial">Build</text></svg>""",
    "artifactregistry": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#4285F4"/><text x="32" y="30" text-anchor="middle" font-size="9" fill="#fff" font-family="Arial">Artifact</text><text x="32" y="42" text-anchor="middle" font-size="9" fill="#fff" font-family="Arial">Registry</text></svg>""",
    "powerbi": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="8" fill="#F2C811"/><text x="32" y="28" text-anchor="middle" font-size="11" font-weight="700" fill="#202124" font-family="Arial">Power</text><text x="32" y="42" text-anchor="middle" font-size="11" font-weight="700" fill="#202124" font-family="Arial">BI</text></svg>""",
    "cloudrun": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path fill="#4285F4" d="M8 44 L32 12 L56 44 Z"/><rect x="24" y="38" width="16" height="14" rx="2" fill="#fff"/></svg>""",
}

ICON_MATCHERS: list[tuple[tuple[str, ...], str]] = [
    (("cloud run", "cloud_run"), "cloudrun"),
    (("artifact registry", "artifact"), "artifactregistry"),
    (("cloud build",), "cloudbuild"),
    (("cloud sql", "cloud_sql"), "cloudsql"),
    (("cloud storage", "gcs", "bucket"), "cloudstorage"),
    (("pub/sub", "pubsub", "pub_sub"), "pubsub"),
    (("dataproc",), "dataproc"),
    (("vertex",), "vertex"),
    (("gitlab", "ci/cd", "cicd"), "gitlab"),
    (("kafka",), "apachekafka"),
    (("emqx", "mqtt"), "emqx"),
    (("iot", "sensor", "capteur", "compteur", "energy sensor"), "iot"),
    (("minio", "s3"), "minio"),
    (("bronze",), "bronze"),
    (("silver",), "silver"),
    (("gold parquet", "gold "), "gold"),
    (("delta", "spark"), "apachespark"),
    (("preprocessing", "um6p_pre", ".py", "transform", "aggregate"), "python"),
    (("mlflow", "registry"), "mlflow"),
    (("forecast", "lightgbm", "train_um6p"), "lightgbm"),
    (("anomaly", "isolation"), "scikitlearn"),
    (("fastapi", "/predict", "serving", ":8000"), "fastapi"),
    (("online feature", "feature store", "feature contract", "feast"), "feast"),
    (("prometheus", "/metrics"), "prometheus"),
    (("grafana",), "grafana"),
    (("power bi", "powerbi", "pbi"), "powerbi"),
    (("command center", "react", "vite"), "react"),
    (("brain", "graph-rag", "langgraph", "rag"), "huggingface"),
    (("postgres", "postgresql"), "postgresql"),
    (("redis", "qdrant"), "redis"),
    (("docker", "container"), "docker"),
    (("ollama", "nemotron"), "ollama"),
    (("parquet", "dataset", "catalog", "manifest"), "gold"),
    (("monitoring", "drift", "psi"), "grafana"),
    (("deploy", "workflow", "orchestr"), "gitlab"),
    (("google cloud", "gcp", "gcloud"), "googlecloud"),
]

DEFAULT_ICON = "generic_etl"


def normalize_png(src: Image.Image, dest: Path) -> None:
    img = src.convert("RGBA")
    w, h = img.size
    scale = min(PNG_SIZE / max(w, 1), PNG_SIZE / max(h, 1), 1.0)
    if scale < 1.0:
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (PNG_SIZE, PNG_SIZE), (0, 0, 0, 0))
    canvas.paste(img, ((PNG_SIZE - img.width) // 2, (PNG_SIZE - img.height) // 2), img)
    canvas.save(dest, format="PNG", optimize=True)


def pdf_to_png(pdf_path: Path, dest: Path) -> None:
    doc = fitz.open(str(pdf_path))
    page = doc[0]
    pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=True)
    normalize_png(Image.open(io.BytesIO(pix.tobytes("png"))), dest)


def rasterize_svg_to_png(svg_path: Path, dest: Path) -> None:
    doc = fitz.open(str(svg_path))
    page = doc[0]
    rect = page.rect
    max_dim = max(rect.width, rect.height, 1.0)
    scale = (PNG_SIZE * 0.85) / max_dim
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=True)
    normalize_png(Image.open(io.BytesIO(pix.tobytes("png"))), dest)


def download_svg(key: str) -> Path:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    out = ICONS_DIR / f"{key}.svg"
    spec = DOWNLOADS.get(key)
    if spec is None:
        svg = CUSTOM_SVGS.get(key, CUSTOM_SVGS["generic_etl"])
        out.write_text(svg, encoding="utf-8")
        return out
    slug, color = spec
    url = f"https://cdn.simpleicons.org/{slug}/{color.lstrip('#')}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "campus-omega-drawio/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            out.write_bytes(resp.read())
    except urllib.error.HTTPError:
        fallback = CUSTOM_SVGS.get(key, CUSTOM_SVGS["generic_etl"])
        out.write_text(fallback, encoding="utf-8")
    return out


def ensure_icon_png(key: str) -> Path:
    dest = ICONS_DIR / f"{key}.png"
    if key in ICON_SOURCE and dest.exists():
        return dest

    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    latex_name = LATEX_ICON_FILES.get(key)
    if latex_name:
        src = LATEX_LOGOS_DIR / latex_name
        if src.is_file():
            if src.suffix.lower() == ".png":
                normalize_png(Image.open(src), dest)
                ICON_SOURCE[key] = f"latex_report/figures/logos/{latex_name}"
                return dest
            if src.suffix.lower() == ".pdf":
                pdf_to_png(src, dest)
                ICON_SOURCE[key] = f"latex_report/figures/logos/{latex_name} (pdf->png)"
                return dest

    svg = ICONS_DIR / f"{key}.svg"
    if not svg.exists() or svg.stat().st_size < 50:
        download_svg(key)
    if svg.exists():
        rasterize_svg_to_png(svg, dest)
        ICON_SOURCE[key] = "fallback (CDN/custom SVG -> png)"
        return dest

    generic = ICONS_DIR / f"{DEFAULT_ICON}.png"
    if not generic.exists():
        download_svg(DEFAULT_ICON)
        rasterize_svg_to_png(ICONS_DIR / f"{DEFAULT_ICON}.svg", generic)
        ICON_SOURCE.setdefault(DEFAULT_ICON, "fallback (CDN/custom SVG -> png)")
    shutil.copy2(generic, dest)
    ICON_SOURCE[key] = f"fallback (generic_etl copy)"
    return dest


def prepare_all_icons() -> None:
    for key in DOWNLOADS:
        ensure_icon_png(key)
    ensure_icon_png(DEFAULT_ICON)


def resolve_icon_key(label: str) -> str:
    text = label.lower()
    for keys, icon_key in ICON_MATCHERS:
        if any(k in text for k in keys):
            return icon_key
    return DEFAULT_ICON


def strip_html(text: str) -> str:
    t = html_module.unescape(text or "")
    t = re.sub(r"<br\s*/?>", " ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def label_for_icon_cell(cell: ET.Element, by_id: dict[str, ET.Element]) -> str:
    geo = cell.find("mxGeometry")
    if geo is None:
        return ""
    ix = float(geo.get("x", 0))
    iy = float(geo.get("y", 0))
    ih = float(geo.get("height", ICON_DISPLAY))
    parent_id = cell.get("parent")
    best, best_d = "", 1e9
    for sib in by_id.values():
        if sib.get("parent") != parent_id or sib is cell:
            continue
        if "ellipse" in (sib.get("style") or ""):
            continue
        val = sib.get("value") or ""
        if not val.strip():
            continue
        sg = sib.find("mxGeometry")
        if sg is None:
            continue
        sx = float(sg.get("x", 0))
        sy = float(sg.get("y", 0))
        if sx >= ix - 5 and abs(sy - iy) < 25:
            plain = strip_html(val)
            if plain and len(plain) > 1:
                d = abs(sy - iy) + abs(sx - (ix + ih))
                if d < best_d:
                    best_d = d
                    best = plain
    return best


def image_style_relative(rel_path: str) -> str:
    return (
        "shape=image;html=1;labelBackgroundColor=none;imageAspect=0;aspect=fixed;"
        "verticalLabelPosition=bottom;verticalAlign=top;shadow=0;"
        f"image={rel_path};"
    )


def set_page_background(root: ET.Element) -> None:
    mg = root.find(".//mxGraphModel")
    if mg is not None:
        mg.set("background", "#ffffff")


def patch_drawio(path: Path) -> tuple[int, set[str]]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    set_page_background(root)
    by_id = {c.get("id"): c for c in root.findall(".//mxCell") if c.get("id")}
    patched = 0
    used_keys: set[str] = set()
    for cell in by_id.values():
        style = cell.get("style") or ""
        if "shape=image" not in style and "shape=mxgraph" not in style:
            continue
        label = label_for_icon_cell(cell, by_id)
        if not label:
            label = strip_html(cell.get("value") or "")
        icon_key = resolve_icon_key(label)
        ensure_icon_png(icon_key)
        used_keys.add(icon_key)
        rel = f"icons/{icon_key}.png"
        cell.set("style", image_style_relative(rel))
        geo = cell.find("mxGeometry")
        if geo is not None:
            geo.set("width", str(ICON_DISPLAY))
            geo.set("height", str(ICON_DISPLAY))
        patched += 1
    if patched:
        out = ET.tostring(root, encoding="unicode")
        path.write_text(out, encoding="utf-8")
    return patched, used_keys


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs="*", help="Specific drawio basenames or paths")
    args = parser.parse_args()

    if not LATEX_LOGOS_DIR.is_dir():
        print(f"WARN: latex logos dir missing: {LATEX_LOGOS_DIR}", file=sys.stderr)

    prepare_all_icons()
    print(f"Latex logos dir: {LATEX_LOGOS_DIR}")
    print(f"Prepared {len(list(ICONS_DIR.glob('*.png')))} PNG in {ICONS_DIR}")

    if args.files:
        targets = []
        for f in args.files:
            p = Path(f)
            targets.append(p if p.is_absolute() else DRAWIO_DIR / p.name if f.endswith(".drawio") else DRAWIO_DIR / f)
    else:
        targets = sorted(DRAWIO_DIR.glob("campus_omega_*.drawio"))

    all_used: set[str] = set()
    for path in targets:
        n, used = patch_drawio(path)
        all_used |= used
        print(f"{path.name}: patched {n} image cells")

    print("\n=== Logo source report (icons used in patched files) ===")
    for key in sorted(all_used):
        ensure_icon_png(key)
        print(f"  {key}: {ICON_SOURCE.get(key, '?')}")

    print("\n=== Full mapping (internal key -> latex file if any) ===")
    for key in sorted(DOWNLOADS):
        latex = LATEX_ICON_FILES.get(key, "-")
        src = ICON_SOURCE.get(key, "(not built)")
        print(f"  {key}: latex={latex} | source={src}")


if __name__ == "__main__":
    main()
