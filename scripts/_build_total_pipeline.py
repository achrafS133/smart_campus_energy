# -*- coding: utf-8 -*-
"""Total pipeline — style 'Architecture Globale Optimisee' (reference layout)."""
import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PRES = os.path.join(ROOT, "deliverables", "presentation")
LOGOS = os.path.join(ROOT, "assets", "logos")
L = os.path.join(LOGOS, "dlogos")

ORANGE = RGBColor(0xC8, 0x4C, 0x31)
BLUE = RGBColor(0x1F, 0x3A, 0x5F)
GCP_BLUE = RGBColor(0x42, 0x85, 0xF4)
GCP_DARK = RGBColor(0x1A, 0x56, 0xC4)
GCP_LIGHT = RGBColor(0xE8, 0xF0, 0xFE)
AI_DARK = RGBColor(0x1B, 0x2A, 0x4A)
DARK = RGBColor(0x2D, 0x34, 0x36)
GRAY = RGBColor(0x6E, 0x76, 0x80)
GREEN = RGBColor(0x2E, 0x7D, 0x5A)
GOV_GREEN = RGBColor(0xD4, 0xED, 0xDA)
OPS_ORANGE = RGBColor(0xFD, 0xE8, 0xD4)
LIGHT = RGBColor(0xF3, 0xF5, 0xF8)
TOP_GREY = RGBColor(0xEC, 0xEE, 0xF2)
LINE = RGBColor(0xC9, 0xCD, 0xD3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PG = RGBColor(0x33, 0x67, 0x91)
BRONZE = RGBColor(0xB0, 0x7A, 0x3C)
SILVER = RGBColor(0x9A, 0xA4, 0xAD)
GOLD_C = RGBColor(0xC9, 0xA8, 0x4C)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
PURPLE = RGBColor(0x6B, 0x3F, 0xA0)
FONT = "Segoe UI"

SW, SH = 13.333, 10.5
M = 0.25

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
s = prs.slides.add_slide(prs.slide_layouts[6])


def ensure_gcp_service_icons():
    specs = [("gcs.png", "#4285F4", "GCS"), ("pubsub.png", "#34A853", "Pub"), ("cloudrun.png", "#FBBC04", "Run")]
    for fname, color, label in specs:
        path = os.path.join(L, fname)
        if os.path.isfile(path):
            continue
        img = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([6, 6, 122, 122], radius=22, fill=color)
        try:
            font = ImageFont.truetype("arialbd.ttf", 34)
        except OSError:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(((128 - tw) / 2, (128 - th) / 2 - 4), label, fill="white", font=font)
        img.save(path)


ensure_gcp_service_icons()


def no_shadow(sp):
    try:
        sp.shadow.inherit = False
    except Exception:
        pass


def box(l, t, w, h, fill=WHITE, border=LINE, bw=1.0, rounded=True, radius=0.06):
    shp = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sp = s.shapes.add_shape(shp, Inches(l), Inches(t), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if border is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = border
        sp.line.width = Pt(bw)
    if rounded:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    no_shadow(sp)
    return sp


def can(l, t, w, h, fill):
    sp = s.shapes.add_shape(MSO_SHAPE.CAN, Inches(l), Inches(t), Inches(w), Inches(h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = fill
    sp.line.color.rgb = WHITE
    sp.line.width = Pt(1)
    no_shadow(sp)
    return sp


def medallion_cyl(l, t, w, h, fill, label):
    can(l, t, w, h, fill)
    text(l - 0.02, t + h + 0.02, w + 0.04, 0.16, label,
         size=7.5, bold=True, color=DARK, align=PP_ALIGN.CENTER)


def text(l, t, w, h, runs, size=12, bold=False, color=DARK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.MIDDLE, ls=1.0):
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if isinstance(runs, str):
        runs = [runs]
    first = True
    for para in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.line_spacing = ls
        p.space_after = Pt(0)
        parts = [(para, bold, color, size)] if isinstance(para, str) else para
        for txt, b, c, sz in parts:
            r = p.add_run()
            r.text = txt
            r.font.name = FONT
            r.font.size = Pt(sz)
            r.font.bold = b
            r.font.color.rgb = c
    return tb


def logo(path, cx, cy, h):
    if not path or not os.path.isfile(path):
        return
    iw, ih = Image.open(path).size
    w = h * iw / ih
    s.shapes.add_picture(path, Inches(cx - w / 2), Inches(cy - h / 2), height=Inches(h))


def arrow(x1, y1, x2, y2, color=GRAY, w=1.4, head=True):
    cn = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    cn.line.color.rgb = color
    cn.line.width = Pt(w)
    if head:
        ln = cn.line._get_or_add_ln()
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    no_shadow(cn)


def ortho(points, color=GRAY, w=1.4):
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        arrow(x1, y1, x2, y2, color=color, w=w, head=(i == len(points) - 2))


def right_logo(path, right_x, cy, h):
    if not os.path.isfile(path):
        return 0
    iw, ih = Image.open(path).size
    w = h * iw / ih
    s.shapes.add_picture(path, Inches(right_x - w), Inches(cy - h / 2), height=Inches(h))
    return w


def service_box(l, t, w, h, logo_path, title, subtitle="", border=GCP_BLUE, logo_h=0.26):
    box(l, t, w, h, fill=WHITE, border=border, bw=1.2)
    if logo_path:
        logo(logo_path, l + w / 2, t + h * 0.35, logo_h)
    text(l + 0.04, t + h * 0.55, w - 0.08, h * 0.22, title,
         size=7, bold=True, color=DARK, align=PP_ALIGN.CENTER)
    if subtitle:
        text(l + 0.04, t + h * 0.74, w - 0.08, h * 0.20, subtitle,
             size=6, color=GRAY, align=PP_ALIGN.CENTER, ls=0.95)


def section_bar(l, t, w, h, title, fill, title_color=DARK):
    box(l, t, w, h, fill=fill, border=None, radius=0.03)
    text(l + 0.12, t, w - 0.24, h, title, size=8, bold=True, color=title_color, align=PP_ALIGN.LEFT)


def source_tile(l, t, w, h, label, color):
    box(l, t, w, h, fill=WHITE, border=color, bw=1.2)
    box(l + w / 2 - 0.14, t + 0.10, 0.28, 0.28, fill=color, border=None, radius=0.25)
    text(l, t + 0.42, w, h - 0.46, label, size=6.5, bold=True, color=DARK, align=PP_ALIGN.CENTER, ls=0.95)


CY_W, CY_H = 0.62, 0.78

# ═══════════════════════════════════════════════════════════════
# TITLE
# ═══════════════════════════════════════════════════════════════
text(0, 0.08, SW, 0.38,
     "Architecture Globale Optimisee — Plateforme d'Analyse Energetique de Pointe",
     size=17, bold=True, color=ORANGE, align=PP_ALIGN.CENTER)
box(SW / 2 - 0.75, 0.48, 1.50, 0.025, fill=ORANGE, border=None, rounded=False)

# ═══════════════════════════════════════════════════════════════
# TOP ZONE — Sources | Ingestion | Pipeline 1
# ═══════════════════════════════════════════════════════════════
TOP_T, TOP_H = 0.55, 2.55
box(M, TOP_T, SW - 2 * M, TOP_H, fill=TOP_GREY, border=LINE, bw=1.0)

# --- Sources ---
SRC_L, SRC_W = M + 0.12, 2.35
text(SRC_L, TOP_T + 0.06, SRC_W, 0.22, "SOURCES DE DONNEES", size=8, bold=True, color=DARK, align=PP_ALIGN.CENTER)
box(SRC_L, TOP_T + 0.30, SRC_W, 0.95, fill=WHITE, border=LINE)
source_tile(SRC_L + 0.10, TOP_T + 0.38, 0.95, 0.78, "Campus IoT\n(Real-time)", ORANGE)
source_tile(SRC_L + 1.25, TOP_T + 0.38, 0.95, 0.78, "Meteo\n(External API)", TEAL)
box(SRC_L, TOP_T + 1.32, SRC_W, 0.95, fill=WHITE, border=LINE)
source_tile(SRC_L + 0.10, TOP_T + 1.40, 0.95, 0.78, "Donnees\nBatiments", PURPLE)
source_tile(SRC_L + 1.25, TOP_T + 1.40, 0.95, 0.78, "ASHRAE\n(Historical/Bulk)", GREEN)
text(SRC_L + SRC_W + 0.04, TOP_T + 0.55, 0.55, 1.5,
     "Metadata:\nCompteurs\nMeteo\nASHRAE\nBatiments", size=5.5, color=GRAY, ls=1.15)

# --- Ingestion & Gateway ---
ING_L, ING_W = SRC_L + SRC_W + 0.65, 1.55
text(ING_L, TOP_T + 0.06, ING_W, 0.22, "INGESTION & GATEWAY", size=8, bold=True, color=DARK, align=PP_ALIGN.CENTER)
box(ING_L, TOP_T + 0.55, ING_W, 1.55, fill=WHITE, border=ORANGE, bw=1.3)
logo(os.path.join(L, "mqtt.png"), ING_L + ING_W / 2, TOP_T + 0.95, 0.22)
text(ING_L, TOP_T + 1.12, ING_W, 0.22, "Edge Gateway", size=7.5, bold=True, color=DARK, align=PP_ALIGN.CENTER)
text(ING_L, TOP_T + 1.34, ING_W, 0.18, "HMAC-SHA256", size=6, color=GRAY, align=PP_ALIGN.CENTER)
text(ING_L, TOP_T + 1.55, ING_W, 0.18, "Delta Lake", size=6.5, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# --- Pipeline 1 ---
P1_L = ING_L + ING_W + 0.35
P1_W = SW - P1_L - M - 0.12
text(P1_L, TOP_T + 0.06, P1_W, 0.22,
     "PIPELINE 1 — Smart Realtime Streaming (local)", size=8, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
box(P1_L, TOP_T + 0.30, P1_W, 2.05, fill=WHITE, border=BLUE, bw=1.5)
text(P1_L, TOP_T + 0.36, P1_W, 0.20, "Local Real-time Streaming (Edge-Aligned)",
     size=7.5, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

ly = TOP_T + 0.62
for name, path, x in [("MQTT", "mqtt.png", P1_L + 0.55), ("Kafka", "kafka.png", P1_L + 1.55),
                       ("Spark", "spark.png", P1_L + 2.55), ("ONNX", "onnx.png", P1_L + 3.55)]:
    logo(os.path.join(L, path), x, ly, 0.24)
    text(x - 0.28, ly + 0.18, 0.56, 0.14, name, size=6, bold=True, color=DARK, align=PP_ALIGN.CENTER)

cy_t = TOP_T + 1.05
for name, col, x in [("Bronze", BRONZE, P1_L + 0.75), ("Silver", SILVER, P1_L + 2.05), ("Gold", GOLD_C, P1_L + 3.35)]:
    medallion_cyl(x, cy_t, CY_W, CY_H, col, name)
arrow(P1_L + 1.37, cy_t + CY_H / 2, P1_L + 2.05, cy_t + CY_H / 2, color=GREEN, w=1.1)
arrow(P1_L + 2.67, cy_t + CY_H / 2, P1_L + 3.35, cy_t + CY_H / 2, color=GREEN, w=1.1)
text(P1_L + 0.55, cy_t + CY_H + 0.20, P1_W - 1.1, 0.16,
     "Delta Lake (ACID)  ·  Partitioning by date/sensor type", size=6, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# Top arrows
ortho([(SRC_L + SRC_W, TOP_T + 0.75), (ING_L, TOP_T + 0.75)], color=GRAY)
ortho([(ING_L + ING_W, TOP_T + 1.20), (P1_L, TOP_T + 1.20)], color=GRAY)

# ═══════════════════════════════════════════════════════════════
# GOVERNANCE + DATAOPS BARS
# ═══════════════════════════════════════════════════════════════
GOV_T = TOP_T + TOP_H + 0.12
section_bar(M, GOV_T, SW - 2 * M, 0.30,
            "DATA GOVERNANCE & CATALOG  —  Schema registry  ·  Data lineage tracking",
            GOV_GREEN, GREEN)
OPS_T = GOV_T + 0.34
section_bar(M, OPS_T, SW - 2 * M, 0.30,
            "DATAOPS & MONITORING  —  Prometheus / Grafana  ·  GCP Monitoring (Real-time status)",
            OPS_ORANGE, ORANGE)

# ═══════════════════════════════════════════════════════════════
# PIPELINE 2 — GCP
# ═══════════════════════════════════════════════════════════════
P2_T = OPS_T + 0.38
P2_H = 6.55
box(M, P2_T, SW - 2 * M, P2_H, fill=GCP_LIGHT, border=GCP_DARK, bw=2.0, radius=0.04)
box(M, P2_T, SW - 2 * M, 0.28, fill=GCP_DARK, border=None, radius=0.03)
logo(os.path.join(L, "gcp.png"), M + 0.30, P2_T + 0.14, 0.20)
text(M, P2_T, SW - 2 * M, 0.28,
     "PIPELINE 2 — GOOGLE CLOUD PLATFORM  (Batch & Advanced Processing)  ·  pfe-smart-eng-achraf  ·  europe-west1",
     size=8.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

INNER_T = P2_T + 0.38
INNER_H = P2_H - 0.48
AI_H = 0.95
MAIN_H = INNER_H - AI_H - 0.12

# --- Left: bulk ingest ---
ing_x = M + 0.35
service_box(ing_x, INNER_T + 0.15, 1.35, 0.88, os.path.join(L, "gcs.png"),
            "GCS Data Ingest", "Bulk upload ASHRAE", logo_h=0.26)
text(ing_x + 0.15, INNER_T + 1.10, 1.05, 0.55, "Bulk\n~2.8 GB", size=7, bold=True, color=DARK, align=PP_ALIGN.CENTER)

# --- Center: orchestration + spark refin ---
orc_x = ing_x + 1.75
service_box(orc_x, INNER_T + 0.30, 1.55, 0.95, os.path.join(L, "gcp.png"),
            "Batch Orchestration", "Medallion pipeline", logo_h=0.24)
service_box(orc_x - 0.15, INNER_T + 1.45, 1.05, 0.72, os.path.join(L, "spark.png"),
            "Refin. Bronze", "-> Silver", border=GREEN, logo_h=0.22)
service_box(orc_x + 0.65, INNER_T + 1.45, 1.05, 0.72, os.path.join(L, "spark.png"),
            "Refin. Silver", "-> Gold", border=GREEN, logo_h=0.22)

# --- Medallion row ---
med_t = INNER_T + 2.35
med_xs = [5.85, 6.65, 7.45]
for name, col, x in zip(["Bronze", "Silver", "Gold"], [BRONZE, SILVER, GOLD_C], med_xs):
    medallion_cyl(x, med_t, CY_W, CY_H, col, name)
arrow(med_xs[0] + CY_W, med_t + CY_H / 2, med_xs[1], med_t + CY_H / 2, color=GREEN, w=1.1)
arrow(med_xs[1] + CY_W, med_t + CY_H / 2, med_xs[2], med_t + CY_H / 2, color=GREEN, w=1.1)
text(5.65, med_t + CY_H + 0.18, 2.65, 0.16, "Parquet Medallion", size=6.5, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# --- Storage boxes ---
stor_t = INNER_T + 0.20
service_box(8.55, stor_t, 1.30, 0.85, os.path.join(L, "gcs.png"),
            "GCS Bucket", "Raw · Clean · Agg.", logo_h=0.24)
service_box(8.55, stor_t + 1.05, 1.30, 0.85, os.path.join(L, "gcs.png"),
            "GCS Delta Bucket", "Silver / Gold", logo_h=0.24)

# --- Right: Power BI + PostgreSQL ---
RX = SW - M - 2.35
service_box(RX, INNER_T + 0.15, 2.05, 1.05, os.path.join(L, "powerbi.png"),
            "Power BI", "RLS (Row-Level Security)", border=ORANGE, logo_h=0.30)
box(RX, INNER_T + 1.35, 2.05, 0.95, fill=WHITE, border=PG, bw=1.4)
logo(os.path.join(L, "postgres.png"), RX + 0.42, INNER_T + 1.82, 0.42)
text(RX + 0.78, INNER_T + 1.48, 1.20, 0.70, [
    [("PostgreSQL", True, PG, 9)],
    [("Schema en etoile", False, DARK, 7)],
    [("(fact + dimensions)", False, GRAY, 6)],
], ls=1.05)

# --- Stats ---
STATS_T = INNER_T + 2.55
box(8.20, STATS_T, 3.85, 0.88, fill=WHITE, border=GREEN, bw=1.2)
text(8.28, STATS_T + 0.08, 3.70, 0.34,
     "Bronze: 20.2M    Silver: 12.1M    Gold: 12.1M",
     size=7, bold=True, color=DARK, align=PP_ALIGN.CENTER, ls=1.1)
text(8.28, STATS_T + 0.46, 3.70, 0.30,
     "Format Parquet  ·  Region europe-west1",
     size=6.5, color=GRAY, align=PP_ALIGN.CENTER)

# --- Vertex AI / MLOps strip (bottom inside GCP) ---
AI_T = P2_T + P2_H - AI_H - 0.18
box(M + 0.12, AI_T, SW - 2 * M - 0.24, AI_H, fill=AI_DARK, border=None, radius=0.04)
text(M + 0.25, AI_T + 0.04, 3.5, 0.18, "Vertex AI Platform / MLOps", size=7.5, bold=True, color=WHITE)

ai_y = AI_T + 0.28
ai_w = 1.45
ai_gap = 0.18
ai_x = M + 0.35
ai_svcs = [
    (ai_x, "MLflow / DVC", "Model registry", None, LINE),
    (ai_x + ai_w + ai_gap, "Pub/Sub", "Event Streaming", os.path.join(L, "pubsub.png"), GCP_BLUE),
    (ai_x + 2 * (ai_w + ai_gap), "ONNX", "ML Training XGB/LSTM", os.path.join(L, "onnx.png"), GOLD_C),
    (ai_x + 3 * (ai_w + ai_gap), "Cloud Run", "Inference API", os.path.join(L, "cloudrun.png"), TEAL),
]
for ax, title, sub, lg, border in ai_svcs:
    service_box(ax, ai_y, ai_w, 0.58, lg, title, sub, border=border, logo_h=0.22)

# --- GCP flow arrows ---
ym1 = INNER_T + 0.59
ortho([(ing_x + 1.35, ym1), (orc_x, ym1)], color=GCP_BLUE)
ortho([
    (orc_x + 0.77, INNER_T + 1.25),
    (orc_x + 0.77, med_t + CY_H / 2),
    (med_xs[0], med_t + CY_H / 2),
], color=GCP_BLUE)
ortho([(med_xs[-1] + CY_W, med_t + CY_H / 2), (8.55, stor_t + 0.42)], color=GCP_BLUE)
ortho([(8.55 + 0.65, stor_t + 0.85), (RX + 1.02, INNER_T + 0.68)], color=GRAY, w=1.2)
ortho([(RX + 1.02, INNER_T + 1.35), (RX + 1.02, INNER_T + 1.20)], color=GRAY, w=1.2)

# ASHRAE shared source (left lane)
ashrae_y = TOP_T + 1.78
link_x = 0.07
ortho([(SRC_L + 0.56, ashrae_y), (link_x, ashrae_y), (link_x, ym1), (ing_x, ym1)], color=GREEN, w=1.1)
text(link_x + 0.02, (ashrae_y + ym1) / 2 - 0.10, 0.65, 0.24, "meme source\nASHRAE", size=5.5, bold=True, color=GREEN)

# P1 Gold -> PostgreSQL (orthogonal via right margin)
gold_x = P1_L + 3.35 + CY_W / 2
pg_mid = INNER_T + 1.82
route_r = SW - M - 0.08
ortho([
    (gold_x, cy_t + CY_H),
    (gold_x, GOV_T + 0.15),
    (route_r, GOV_T + 0.15),
    (route_r, pg_mid),
    (RX, pg_mid),
], color=GRAY, w=1.2)
text(route_r - 0.55, GOV_T + 0.02, 0.9, 0.14, "Delta / Parquet", size=5.5, bold=True, color=GRAY)

# Footer
FOOT = SH - 0.38
text(M, FOOT, 8.5, 0.20,
     "Plateforme d'Analyse Energetique  ·  PFE  ·  UMI | UM6P  ·  achraferrahouti47@gmail.com",
     size=7, color=GRAY)
w6 = right_logo(os.path.join(LOGOS, "um6p_logo.png"), SW - M, FOOT + 0.02, 0.34)
right_logo(os.path.join(LOGOS, "umi_logo.png"), SW - M - w6 - 0.18, FOOT + 0.02, 0.28)

OUT_PPTX = os.path.join(PRES, "Pipeline_Total_Optimise.pptx")
OUT_PNG = os.path.join(PRES, "Pipeline_Total.png")
prs.save(OUT_PPTX)
print("SAVED", OUT_PPTX)
