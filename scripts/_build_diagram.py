# -*- coding: utf-8 -*-
"""Professional architecture/pipeline diagram for the energy analytics project."""
import os, sys
from pathlib import Path
BARE = "--bare" in sys.argv
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LOGOS = os.path.join(ROOT, "assets", "logos")
PRES = os.path.join(ROOT, "deliverables", "presentation")
L = os.path.join(LOGOS, "dlogos")

ORANGE = RGBColor(0xC8, 0x4C, 0x31)
BLUE = RGBColor(0x1F, 0x3A, 0x5F)
DARK = RGBColor(0x2D, 0x34, 0x36)
GRAY = RGBColor(0x6E, 0x76, 0x80)
GREEN = RGBColor(0x2E, 0x7D, 0x5A)
LIGHT = RGBColor(0xF3, 0xF5, 0xF8)
LINE = RGBColor(0xC9, 0xCD, 0xD3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PG = RGBColor(0x33, 0x67, 0x91)
BRONZE = RGBColor(0xB0, 0x7A, 0x3C)
SILVER = RGBColor(0x9AA, 0x0, 0x0) if False else RGBColor(0x9A, 0xA4, 0xAD)
GOLD = RGBColor(0xC9, 0xA8, 0x4C)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
PURPLE = RGBColor(0x6B, 0x3F, 0xA0)
FONT = "Quattrocento Sans"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = 13.333, 7.5
s = prs.slides.add_slide(prs.slide_layouts[6])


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
        sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if border is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = border; sp.line.width = Pt(bw)
    if rounded:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    no_shadow(sp)
    return sp


def can(l, t, w, h, fill):
    sp = s.shapes.add_shape(MSO_SHAPE.CAN, Inches(l), Inches(t), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = fill
    sp.line.color.rgb = WHITE; sp.line.width = Pt(1)
    no_shadow(sp)
    return sp


def text(l, t, w, h, runs, size=12, bold=False, color=DARK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.MIDDLE, ls=1.0):
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    if isinstance(runs, str):
        runs = [runs]
    first = True
    for para in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align; p.line_spacing = ls; p.space_after = Pt(0)
        parts = [(para, bold, color, size)] if isinstance(para, str) else para
        for (txt, b, c, sz) in parts:
            r = p.add_run(); r.text = txt
            r.font.name = FONT; r.font.size = Pt(sz); r.font.bold = b; r.font.color.rgb = c
    return tb


def logo(path, cx, cy, h):
    iw, ih = Image.open(path).size
    w = h * iw / ih
    s.shapes.add_picture(path, Inches(cx - w / 2), Inches(cy - h / 2), height=Inches(h))


def arrow(x1, y1, x2, y2, color=GRAY, w=1.75, head=True):
    cn = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    cn.line.color.rgb = color; cn.line.width = Pt(w)
    if head:
        ln = cn.line._get_or_add_ln()
        tail = ln.makeelement(qn('a:tailEnd'), {'type': 'triangle', 'w': 'med', 'len': 'med'})
        ln.append(tail)
    no_shadow(cn)
    return cn


# ---------- Title ----------
if not BARE:
    text(0, 0.25, SW, 0.55, "Architecture de la Plateforme d'Analyse Énergétique",
         size=24, bold=True, color=ORANGE, align=PP_ALIGN.CENTER)
    box(SW / 2 - 0.9, 0.85, 1.8, 0.045, fill=ORANGE, border=None, rounded=False)

# ---------- SOURCES DE DONNEES ----------
box(0.3, 1.95, 2.55, 3.25, fill=LIGHT, border=LINE)
text(0.3, 2.05, 2.55, 0.35, "SOURCES DE DONNÉES", size=11, bold=True, color=DARK, align=PP_ALIGN.CENTER)
tiles = [("Compteurs\nIoT", ORANGE), ("Météo", TEAL),
         ("Données\nASHRAE", GREEN), ("Métadonnées\nbâtiments", PURPLE)]
tx = [0.45, 1.62, 0.45, 1.62]
ty = [2.5, 2.5, 3.62, 3.62]
for (lbl, c), x, y in zip(tiles, tx, ty):
    box(x, y, 1.05, 0.98, fill=WHITE, border=c, bw=1.5)
    box(x + 0.37, y + 0.14, 0.31, 0.31, fill=c, border=None, radius=0.25)
    text(x, y + 0.5, 1.05, 0.45, lbl, size=8.5, bold=True, color=DARK, align=PP_ALIGN.CENTER, ls=0.95)

# ---------- EDGE GATEWAY ----------
box(3.02, 3.0, 1.0, 1.1, fill=WHITE, border=ORANGE, bw=1.5)
box(3.42, 3.16, 0.2, 0.28, fill=ORANGE, border=None, radius=0.45)
box(3.34, 3.32, 0.36, 0.16, fill=ORANGE, border=None, radius=0.2)
text(3.02, 3.52, 1.0, 0.35, "Edge\nGateway", size=9.5, bold=True, color=DARK, align=PP_ALIGN.CENTER, ls=0.9)
text(3.02, 3.85, 1.0, 0.22, "HMAC-SHA256", size=7, bold=False, color=GRAY, align=PP_ALIGN.CENTER)

# ---------- PIPELINE CONTAINER ----------
box(4.25, 1.35, 5.15, 4.05, fill=WHITE, border=BLUE, bw=1.75)
text(4.25, 1.45, 5.15, 0.4, "Pipeline de Streaming Temps Réel", size=14, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
# engines row
logo(os.path.join(L, "mqtt.png"), 5.15, 2.35, 0.34)
logo(os.path.join(L, "kafka.png"), 6.75, 2.32, 0.55)
logo(os.path.join(L, "spark.png"), 8.35, 2.35, 0.42)
text(6.55, 2.68, 0.5, 0.2, "Kafka", size=7.5, bold=True, color=DARK, align=PP_ALIGN.CENTER)
text(4.25, 2.92, 5.15, 0.22, "Ingestion temps réel  ·  EMQX / MQTT  →  Apache Kafka  →  Spark Structured Streaming",
     size=8.5, color=GRAY, align=PP_ALIGN.CENTER)
# medallion cylinders
cyl = [("Bronze", BRONZE, 4.85), ("Silver", SILVER, 6.45), ("Gold", GOLD, 8.05)]
for name, col, x in cyl:
    can(x, 3.45, 0.95, 1.25, col)
    text(x - 0.05, 4.78, 1.05, 0.3, name, size=11, bold=True, color=DARK, align=PP_ALIGN.CENTER)
# delta lake arrows between cylinders
arrow(5.8, 4.05, 6.45, 4.05, color=GREEN, w=1.5)
arrow(7.4, 4.05, 8.05, 4.05, color=GREEN, w=1.5)
text(5.55, 4.95, 3.4, 0.25, "Delta Lake  (ACID)", size=8.5, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# ---------- ML SERVING (ONNX) ----------
box(9.8, 1.35, 3.2, 1.12, fill=WHITE, border=GOLD, bw=1.5)
text(10.0, 1.48, 3.0, 0.35, "Service ML  —  Inférence", size=12, bold=True, color=DARK, align=PP_ALIGN.CENTER)
logo(os.path.join(L, "onnx.png"), 10.5, 2.05, 0.3)
text(11.35, 1.85, 1.55, 0.4, "MLflow · DVC", size=9, bold=False, color=GRAY, align=PP_ALIGN.LEFT)

# ---------- POWER BI CONTAINER ----------
box(9.8, 2.75, 3.2, 2.6, fill=WHITE, border=ORANGE, bw=1.75)
logo(os.path.join(L, "powerbi.png"), 10.25, 3.12, 0.42)
text(10.6, 2.92, 2.2, 0.4, "Power BI", size=14, bold=True, color=DARK, align=PP_ALIGN.LEFT)
for i, lbl in enumerate(["Modélisation des données", "Visualisation", "Sécurité (RLS)"]):
    yy = 3.55 + i * 0.56
    box(10.0, yy, 2.8, 0.46, fill=LIGHT, border=LINE)
    text(10.0, yy, 2.8, 0.46, lbl, size=10, bold=True, color=DARK, align=PP_ALIGN.CENTER)

# ---------- POSTGRESQL ----------
box(5.55, 5.75, 2.75, 1.25, fill=WHITE, border=PG, bw=1.75)
logo(os.path.join(L, "postgres.png"), 6.15, 6.38, 0.72)
text(6.65, 5.92, 1.55, 0.95, [
    [("PostgreSQL", True, PG, 12)],
    [("Schéma en étoile", False, DARK, 9)],
    [("(fact + dimensions)", False, GRAY, 7.5)],
], align=PP_ALIGN.LEFT, ls=1.0)

# ---------- ARROWS ----------
arrow(2.85, 3.55, 3.02, 3.55)              # sources -> edge
arrow(4.02, 3.55, 4.25, 3.55)              # edge -> pipeline
arrow(9.4, 1.95, 9.8, 1.92)                       # pipeline -> ONNX
arrow(8.5, 4.7, 8.5, 5.42, head=False)            # gold -> down (segment)
arrow(8.5, 5.42, 6.95, 5.42, head=False)          # elbow segment
arrow(6.95, 5.42, 6.95, 5.75)                     # -> postgres top
text(7.05, 5.45, 1.7, 0.25, "Delta / Parquet", size=8, bold=True, color=GRAY)
arrow(8.3, 6.0, 9.8, 4.85)                        # postgres -> Power BI
arrow(11.4, 2.47, 11.4, 2.75)                     # ONNX -> Power BI

# ---------- footer logos (UM6P right, UMI left of it) ----------
def right_logo(path, right_x, cy, h):
    iw, ih = Image.open(path).size
    w = h * iw / ih
    s.shapes.add_picture(path, Inches(right_x - w), Inches(cy - h / 2), height=Inches(h))
    return w

if not BARE:
    w6 = right_logo(os.path.join(LOGOS, "um6p_logo.png"), 13.0, 7.12, 0.42)
    right_logo(os.path.join(LOGOS, "umi_logo.png"), 13.0 - w6 - 0.25, 7.12, 0.34)
    text(0.3, 7.0, 7.0, 0.3, "Plateforme d'Analyse Énergétique  ·  PFE  ·  UMI | UM6P",
         size=9, color=GRAY, align=PP_ALIGN.LEFT)

OUT = os.path.join(PRES, "Pipeline_Architecture_bare.pptx" if BARE else "Pipeline_Architecture.pptx")
prs.save(OUT)
print("SAVED", OUT)
