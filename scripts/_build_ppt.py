# -*- coding: utf-8 -*-
"""Generate the PFE presentation in the UM6P/CRSA visual style."""
import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LOGOS = os.path.join(ROOT, "assets", "logos")
SHOTS = os.path.join(ROOT, "assets", "screenshots")
FIGS = os.path.join(ROOT, "assets", "figures")
PRES = os.path.join(ROOT, "deliverables", "presentation")

# ---- Palette (UM6P) ----
ORANGE = RGBColor(0xC8, 0x4C, 0x31)
ORANGE_D = RGBColor(0xA8, 0x3C, 0x24)
DARK = RGBColor(0x2D, 0x34, 0x36)
GRAY = RGBColor(0x5A, 0x68, 0x72)
GREEN = RGBColor(0x2E, 0x7D, 0x5A)
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)
LINE = RGBColor(0xE0, 0xE0, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Quattrocento Sans"

UMI = os.path.join(LOGOS, "umi_logo.png")
UM6P = os.path.join(LOGOS, "um6p_logo.png")

NAV = ["1. Introduction", "2. Architecture", "3. Données & Sim.",
       "4. Modèles ML", "5. Analytique", "6. Cloud GCP"]

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = 13.333, 7.5
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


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
        anchor=MSO_ANCHOR.TOP, font=FONT, line_spacing=1.0):
    """runs: str OR list of paragraphs; each paragraph str OR list of (text,bold,color,size)."""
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
        for (text, b, c, sz) in parts:
            r = p.add_run()
            r.text = text
            r.font.name = font
            r.font.size = Pt(sz)
            r.font.bold = b
            r.font.color.rgb = c
    return tb


def logos(s, top=0.32, h_um6p=0.42, h_umi=0.34, on_white=True):
    """Place UMI + UM6P logos at top-right."""
    # UM6P
    iw, ih = Image.open(UM6P).size
    w6 = h_um6p * iw / ih
    l6 = SW - 0.35 - w6
    s.shapes.add_picture(UM6P, Inches(l6), Inches(top), height=Inches(h_um6p))
    # UMI
    iw, ih = Image.open(UMI).size
    wi = h_umi * iw / ih
    li = l6 - 0.22 - wi
    s.shapes.add_picture(UMI, Inches(li), Inches(top + (h_um6p - h_umi) / 2), height=Inches(h_umi))


def navbar(s, active):
    rect(s, 0, 0, SW, 0.4, ORANGE)
    cw = SW / len(NAV)
    for i, name in enumerate(NAV):
        b = (i == active)
        txt(s, i * cw, 0.0, cw, 0.4, name, size=10.5, bold=b, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if b:
            rect(s, i * cw + cw * 0.30, 0.36, cw * 0.40, 0.035, WHITE)


def heading(s, title):
    txt(s, 0.55, 0.62, 9.5, 0.6, title, size=27, bold=True, color=ORANGE)
    rect(s, 0.6, 1.28, 0.7, 0.04, ORANGE)


def footer(s, page):
    txt(s, 0.55, 7.1, 6.0, 0.3, "Plateforme d'Analyse Énergétique  ·  UMI | UM6P",
        size=9.5, color=GRAY)
    if page is not None:
        txt(s, SW - 1.2, 7.1, 0.8, 0.3, str(page), size=9.5, color=GRAY,
            align=PP_ALIGN.RIGHT)


def content(active, title, page):
    s = slide()
    navbar(s, active)
    heading(s, title)
    logos(s, top=0.52)
    footer(s, page)
    return s


def fit_image(s, path, bl, bt, bw, bh):
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Capture : {os.path.basename(path)}]",
            size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    iw, ih = Image.open(path).size
    r = iw / ih
    if bw / bh > r:
        h = bh; w = bh * r
    else:
        w = bw; h = bw / r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def card(s, l, t, w, h, fill=WHITE, border=LINE):
    sp = rect(s, l, t, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_color=border)
    sp.adjustments[0] = 0.04
    return sp


def metric_rows(s, x, y, w, rows, row_h=0.52):
    """Draw a simple metrics table. rows: (model, metric, value, threshold, status, status_color)."""
    cols = [3.0, 2.2, 1.55, 1.55, 2.0]
    headers = ["Modèle", "Métrique", "Valeur", "Seuil", "Statut"]
    hx = x
    for i, (hdr, cw) in enumerate(zip(headers, cols)):
        rect(s, hx, y, cw, 0.42, ORANGE, shape=MSO_SHAPE.RECTANGLE)
        txt(s, hx, y, cw, 0.42, hdr, size=11, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        hx += cw + 0.04
    for ri, (model, metric, value, threshold, status, sc) in enumerate(rows):
        ry = y + 0.46 + ri * (row_h + 0.04)
        fill = LIGHT if ri % 2 == 0 else WHITE
        vals = [model, metric, value, threshold]
        hx = x
        for i, (val, cw) in enumerate(zip(vals, cols[:-1])):
            card(s, hx, ry, cw, row_h, fill=fill, border=fill)
            txt(s, hx + 0.08, ry + 0.04, cw - 0.12, row_h - 0.08, val,
                size=10.5, color=DARK, anchor=MSO_ANCHOR.MIDDLE)
            hx += cw + 0.04
        card(s, hx, ry, cols[-1], row_h, fill=fill, border=fill)
        txt(s, hx, ry, cols[-1], row_h, status, size=10.5, bold=True, color=sc,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def section_divider(num, title, subtitle):
    s = slide()
    rect(s, 0, 0, 5.4, SH, ORANGE)
    txt(s, 0.6, 1.9, 4.2, 1.6, num, size=92, bold=True, color=WHITE)
    txt(s, 0.6, 3.7, 4.4, 0.7, title, size=27, bold=True, color=WHITE)
    rect(s, 0.62, 4.45, 0.9, 0.05, WHITE)
    txt(s, 0.6, 4.65, 4.3, 1.0, subtitle, size=14, color=WHITE, line_spacing=1.1)
    logos(s)
    return s


# ============================================================
# SLIDE 0 — TITLE
# ============================================================
s = slide()
rect(s, 0, 0, SW, SH, ORANGE)
# white top band with logos
rect(s, 0, 0, SW, 1.15, WHITE)
ih_um6p = 0.7
iw, ih = Image.open(UM6P).size
s.shapes.add_picture(UM6P, Inches(SW - 0.6 - ih_um6p * iw / ih), Inches(0.24), height=Inches(ih_um6p))
ih_umi = 0.62
iw, ih = Image.open(UMI).size
s.shapes.add_picture(UMI, Inches(0.6), Inches(0.30), height=Inches(ih_umi))

rect(s, 1.0, 2.55, 1.7, 0.06, WHITE)
txt(s, 1.0, 1.7, 11.3, 0.5, "RAPPORT D'AVANCEMENT  ·  PROJET DE FIN D'ÉTUDES",
    size=15, bold=True, color=WHITE)
txt(s, 1.0, 2.75, 11.3, 1.7,
    "Plateforme d'Analyse Énergétique Dynamique\net d'Automatisation Intelligente",
    size=38, bold=True, color=WHITE, line_spacing=1.0)
txt(s, 1.0, 4.75, 11.3, 0.9,
    "Traitement en temps réel de la télémétrie IoT d'un campus intelligent — "
    "Architecture Medallion, jumeau numérique MQTT & PySpark Structured Streaming",
    size=16, color=WHITE, line_spacing=1.1)
rect(s, 1.0, 5.75, 2.8, 0.012, WHITE)
txt(s, 1.0, 5.95, 11.0, 0.45, "Achraf ER-RAHOUTI", size=19, bold=True, color=WHITE)
txt(s, 1.0, 6.45, 11.0, 0.5,
    "Encadré par : Pr. Ali Oubelkacem (UMI)  ·  Pr. Khalid Baba (UM6P)",
    size=14, color=WHITE)
txt(s, 1.0, 6.95, 11.0, 0.4, "UM6P  |  UMI  —  Année universitaire 2025–2026",
    size=14, bold=True, color=WHITE)

# ============================================================
# SLIDE 1 — AGENDA
# ============================================================
s = slide()
txt(s, 0.6, 0.55, 6.0, 0.7, "SOMMAIRE", size=34, bold=True, color=ORANGE)
rect(s, 0.62, 1.32, 1.1, 0.05, ORANGE)
logos(s)
agenda = [
    ("01", "Introduction & Contexte", "Problématique, objectifs, données ASHRAE"),
    ("02", "Architecture & Pipeline", "Medallion, MQTT, Kafka, PySpark, Delta Lake"),
    ("03", "Données réelles & Simulateur", "Jumeau numérique, flux temps réel"),
    ("04", "Modèles ML & MLOps", "Deux pipelines · ONNX (IoT) & XGBoost (cloud)"),
    ("05", "Analytique", "Power BI, Grafana, Prometheus"),
    ("06", "Cloud GCP & Production", "GCS, Pub/Sub, Cloud Run, démo live"),
]
y = 2.05
for i, (n, t, d) in enumerate(agenda):
    yy = y + i * 0.95
    txt(s, 0.8, yy - 0.05, 1.1, 0.8, n, size=44, bold=True, color=ORANGE)
    txt(s, 2.1, yy, 9.5, 0.45, t, size=21, bold=True, color=DARK)
    txt(s, 2.1, yy + 0.45, 9.5, 0.35, d, size=14, color=GRAY)
footer(s, 2)

# ============================================================
# SECTION 01
# ============================================================
section_divider("01", "Introduction & Contexte",
                "Problématique, objectifs et jeu de données")

# Contexte & Objectifs
s = content(0, "Contexte & Objectifs", 4)
card(s, 0.6, 1.55, 5.9, 3.0)
txt(s, 0.85, 1.7, 5.4, 0.4, "Contexte", size=18, bold=True, color=ORANGE)
txt(s, 0.85, 2.2, 5.45, 2.3, [
    [("Gestion énergétique du campus : ", True, DARK, 14), ("besoin de supervision en temps réel et d'optimisation.", False, DARK, 14)],
    [("Accès direct aux compteurs UM6P ", True, DARK, 14), ("non encore disponible.", False, DARK, 14)],
    [("Substitut haute-fidélité : ", True, DARK, 14), ("jeu de données ASHRAE GEPIII (relevés horaires réels).", False, DARK, 14)],
], size=14, line_spacing=1.15)
card(s, 6.8, 1.55, 5.95, 3.0)
txt(s, 7.05, 1.7, 5.4, 0.4, "Objectifs", size=18, bold=True, color=ORANGE)
txt(s, 7.05, 2.2, 5.5, 2.3, [
    "• Chaîne de streaming temps réel (MQTT → Kafka → Spark).",
    "• Architecture Medallion (Bronze / Silver / Gold).",
    "• Modèles prédictifs : anomalies, charge, occupation.",
    "• Automatisation + tableaux de bord décisionnels.",
], size=14, line_spacing=1.25)
# KPI strip
kpis = [("3", "bâtiments"), ("22", "salles"), ("~440", "msg / s"), ("3", "modèles ONNX")]
cwk = 2.95
for i, (v, lbl) in enumerate(kpis):
    x = 0.6 + i * (cwk + 0.13)
    card(s, x, 4.8, cwk, 1.6, fill=LIGHT, border=LIGHT)
    txt(s, x, 5.0, cwk, 0.8, v, size=34, bold=True, color=ORANGE, align=PP_ALIGN.CENTER)
    txt(s, x, 5.85, cwk, 0.4, lbl, size=14, color=GRAY, align=PP_ALIGN.CENTER)

# ============================================================
# SECTION 02
# ============================================================
section_divider("02", "Architecture & Pipeline",
                "Une chaîne de données distribuée de bout en bout")

# Architecture diagram (embedded professional diagram)
s = content(1, "Architecture de bout en bout", 6)
fit_image(s, os.path.join(PRES, "Pipeline_Architecture_bare.png"), 0.5, 1.55, 12.33, 4.5)
txt(s, 0.6, 6.2, 12.1, 0.6, [
    [("Propriétés clés : ", True, ORANGE, 13),
     ("acheminement rapide via MQTT, résilience (Kafka + Delta Lake ACID), "
      "traçabilité par signature HMAC, et extensibilité vers les canaux réels de l'UM6P.",
      False, DARK, 13)],
], size=13, align=PP_ALIGN.CENTER, line_spacing=1.1)

# Bronze / Silver / Gold
s = content(1, "Couches Medallion : Bronze · Silver · Gold", 7)
cols = [
    ("Bronze", "Ingestion & tampon", [
        "Zone d'atterrissage, données brutes.",
        "EMQX → topics Kafka.",
        "Signature HMAC-SHA256 vérifiée (100 %).",
    ], ORANGE),
    ("Silver", "Nettoyage & transformation", [
        "PySpark Structured Streaming.",
        "Schéma strict, filtrage du bruit.",
        "Conversion UTC → local, watermarking.",
    ], DARK),
    ("Gold", "Agrégation & automatisation", [
        "Statistiques glissantes (μ, σ).",
        "Enveloppe dynamique μ ± 2σ.",
        "Actionneur automatisé POWER_DOWN.",
    ], GREEN),
]
cw3 = 4.0
for i, (t, sub, items, c) in enumerate(cols):
    x = 0.6 + i * (cw3 + 0.18)
    card(s, x, 1.7, cw3, 4.6)
    rect(s, x, 1.7, cw3, 0.62, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    txt(s, x, 1.78, cw3, 0.5, t, size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, x + 0.25, 2.5, cw3 - 0.5, 0.5, sub, size=13, bold=True, color=c)
    txt(s, x + 0.25, 3.05, cw3 - 0.5, 3.0,
        ["• " + it for it in items], size=13.5, color=DARK, line_spacing=1.3)

# ============================================================
# SECTION 03
# ============================================================
section_divider("03", "Données réelles & Simulateur",
                "Jumeau numérique et flux temps réel")

s = content(2, "Données ASHRAE & flux temps réel", 9)
txt(s, 0.6, 1.6, 4.7, 3.4, [
    [("Intégration ASHRAE", True, ORANGE, 17)],
    [("• ", False, DARK, 14), ("Relevés horaires + métadonnées + météo.", False, DARK, 14)],
    [("• ", False, DARK, 14), ("Projection sur 3 bâtiments / 22 salles.", False, DARK, 14)],
    [("• ", False, DARK, 14), ("Mise à l'échelle salle + canaux dérivés.", False, DARK, 14)],
    [("", False, DARK, 6)],
    [("Simulateur jumeau numérique", True, ORANGE, 17)],
    [("• ", False, DARK, 14), ("Moteur de relecture (edge_gateway_sim).", False, DARK, 14)],
    [("• ", False, DARK, 14), ("Flux ordonné chronologiquement via MQTT.", False, DARK, 14)],
    [("• ", False, DARK, 14), ("Validé à ~440 msg/s sur 22 salles.", False, DARK, 14)],
], size=14, line_spacing=1.2)
fit_image(s, os.path.join(SHOTS, "live_mqtt_dashboard.png"), 5.5, 1.65, 7.3, 4.2)
txt(s, 5.5, 5.9, 7.3, 0.4,
    "Fig. 1 : Tableau de bord en direct (MQTT/WebSocket) — flux ASHRAE réel, 22 salles, 338,9 kW.",
    size=12, color=GRAY, align=PP_ALIGN.CENTER)

# ============================================================
# SECTION 04
# ============================================================
section_divider("04", "Modèles ML & MLOps",
                "Deux pipelines complémentaires · ONNX & XGBoost")

# Dual pipeline
s = content(3, "Deux pipelines ML complémentaires", 11)
cols = [
    ("Pipeline IoT", "Temps réel · couche Gold", [
        "LSTM prévision + occupation",
        "Isolation Forest (anomalies)",
        "Export ONNX → onnxruntime",
        "22 salles · automatisation campus",
    ], ORANGE),
    ("Pipeline Smart-Eng", "Cloud GCP · Cloud Run", [
        "XGBoost (ashrae-xgboost-elec)",
        "model.pkl embarqué Docker",
        "432 406 features · 50 bâtiments",
        "API HTTPS publique /predict",
    ], GREEN),
]
cw2 = 5.95
for i, (t, sub, items, c) in enumerate(cols):
    x = 0.6 + i * (cw2 + 0.28)
    card(s, x, 1.7, cw2, 4.55)
    rect(s, x, 1.7, cw2, 0.58, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    txt(s, x, 1.78, cw2, 0.45, t, size=19, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txt(s, x + 0.25, 2.45, cw2 - 0.5, 0.4, sub, size=13, bold=True, color=c)
    txt(s, x + 0.25, 2.95, cw2 - 0.5, 2.9,
        ["• " + it for it in items], size=13.5, color=DARK, line_spacing=1.3)
txt(s, 0.6, 6.35, 12.1, 0.45, [
    [("Même source ASHRAE, objectifs différents : ", True, ORANGE, 12),
     ("inférence edge légère (IoT) vs benchmark MLOps cloud (Smart-Eng).", False, DARK, 12)],
], size=12, align=PP_ALIGN.CENTER)

# ONNX models suite
s = content(3, "Suite de modèles IoT (ONNX)", 12)
models = [
    ("Détecteur d'anomalies", "Isolation Forest (+ STL/IQR)", "Consommation anormale / salle"),
    ("Prévision de charge", "LSTM (lookback 168 h)", "Puissance à court terme"),
    ("Prédiction d'occupation", "LSTM (horizon 15 min)", "Occupation des salles"),
]
yy = 1.7
for i, (m, a, r) in enumerate(models):
    y = yy + i * 0.95
    card(s, 0.6, y, 7.4, 0.82, fill=LIGHT, border=LINE)
    txt(s, 0.85, y + 0.08, 7.0, 0.4, m, size=15, bold=True, color=DARK)
    txt(s, 0.85, y + 0.45, 7.0, 0.3, a + "  —  " + r, size=12, color=GRAY)
card(s, 8.3, 1.7, 4.45, 4.55)
txt(s, 8.55, 1.85, 4.0, 0.4, "MLOps", size=17, bold=True, color=ORANGE)
txt(s, 8.55, 2.4, 4.0, 3.7, [
    [("Export : ", True, DARK, 13.5), ("skl2onnx + torch.onnx → onnxruntime.", False, DARK, 13.5)],
    [("Suivi : ", True, DARK, 13.5), ("MLflow + versioning DVC.", False, DARK, 13.5)],
    [("Config : ", True, DARK, 13.5), ("un fichier YAML pilote tout le pipeline.", False, DARK, 13.5)],
    [("Gate staging : ", True, DARK, 13.5), ("seuils WAPE / MAE / F1 avant export.", False, DARK, 13.5)],
], size=13.5, line_spacing=1.3)

# Metrics table
s = content(3, "Évaluation des modèles (jeu de test ASHRAE)", 13)
metric_rows(s, 0.75, 1.75, 11.85, [
    ("Prévision charge", "WAPE", "4,47 %", "< 8 %", "Validé", GREEN),
    ("Prédiction occupation", "MAE", "1,19 pers.", "< 3 pers.", "Validé", GREEN),
    ("XGBoost cloud", "WAPE (CV)", "6,59 %", "< 8 %", "Validé", GREEN),
    ("Détecteur anomalies", "F1", "4,0 %", "> 75 %", "Réglage", ORANGE),
], row_h=0.58)
card(s, 0.75, 4.55, 11.85, 1.55, fill=LIGHT, border=LINE)
txt(s, 1.0, 4.7, 11.35, 1.25, [
    [("Anomalies : ", True, ORANGE, 13),
     ("F1 bas car ", False, DARK, 13),
     ("< 2 % de labels positifs", True, DARK, 13),
     (" (déséquilibre). Rappel 13,5 % — recalibrage contamination + labels Gold prévu.", False, DARK, 13)],
    [("XGBoost : ", True, ORANGE, 13),
     ("moyenne folds 2–3 (fold 1 = cold start). Fold 3 : WAPE 5,16 %.", False, DARK, 13)],
], size=13, line_spacing=1.25)

# LSTM validation chart
s = content(3, "Validation LSTM — prévision de charge", 14)
fit_image(s, os.path.join(FIGS, "ml_lstm_predictions_vs_actual.png"), 0.55, 1.6, 8.0, 4.45)
txt(s, 0.55, 6.1, 8.0, 0.35,
    "Fig. 2 : Prévision LSTM vs consommation réelle (7 jours, bâtiment test). WAPE = 4,47 %.",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)
card(s, 8.75, 1.7, 3.95, 4.55)
txt(s, 9.0, 1.85, 3.55, 0.4, "Lecture", size=17, bold=True, color=ORANGE)
txt(s, 9.0, 2.35, 3.55, 3.7, [
    "• Courbe bleue : charge réelle.",
    "• Courbe verte : prédiction LSTM.",
    "• Erreur faible sur les pics diurnes.",
    "• Objectif WAPE < 8 % atteint.",
    "• Prochaine étape : Temporal Fusion Transformer.",
], size=13.5, color=DARK, line_spacing=1.35)

s = content(3, "Registre de modèles MLflow", 15)
fit_image(s, os.path.join(SHOTS, "mlflow_models_registry.png"), 0.55, 1.55, 12.2, 4.85)
txt(s, 0.55, 6.45, 12.2, 0.35,
    "Fig. 3 : Registre MLflow — ashrae-xgboost-elec v1 (stage Production).",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)
card(s, 0.55, 6.85, 12.2, 0.55, fill=LIGHT, border=LINE)
txt(s, 0.75, 6.92, 11.8, 0.4, [
    [("Suivi : ", True, ORANGE, 12),
     ("métriques WAPE/RMSE/MAE, hyperparamètres, artefacts  ·  ", False, DARK, 12),
     ("Production : ", True, ORANGE, 12),
     ("export serving/model/ → déploiement Cloud Run", False, DARK, 12)],
], size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ============================================================
# SECTION 05
# ============================================================
section_divider("05", "Analytique",
                "Power BI, Grafana et Prometheus")

s = content(4, "Couche analytique — Power BI", 16)
fit_image(s, os.path.join(SHOTS, "powerbi_overview.png"), 0.6, 1.65, 8.0, 4.5)
txt(s, 0.6, 6.15, 8.0, 0.4,
    "Fig. 4 : Tableau de bord Power BI (DirectQuery) sur schéma en étoile PostgreSQL.",
    size=12, color=GRAY, align=PP_ALIGN.CENTER)
card(s, 8.85, 1.7, 3.9, 4.55)
txt(s, 9.1, 1.85, 3.45, 0.4, "Apports", size=17, bold=True, color=ORANGE)
txt(s, 9.1, 2.4, 3.45, 3.7, [
    "• Schéma en étoile, granularité horaire.",
    "• Navigation campus → bâtiment → salle.",
    "• DirectQuery : données actualisées en continu.",
    "• Détection d'un défaut de qualité réel (zéros initiaux ASHRAE).",
], size=13.5, color=DARK, line_spacing=1.35)

s = content(4, "Supervision Grafana + Prometheus", 17)
fit_image(s, os.path.join(SHOTS, "grafana_smart_eng_api.png"), 0.55, 1.55, 6.1, 4.85)
txt(s, 0.6, 6.45, 6.2, 0.35,
    "Fig. 5 : Grafana Smart-Eng API (predictions_total, latence P50/P95).",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)
fit_image(s, os.path.join(SHOTS, "prometheus_predictions_total.png"), 6.85, 1.55, 6.0, 4.85)
txt(s, 6.85, 6.45, 6.0, 0.35,
    "Fig. 6 : Prometheus — métrique predictions_total (job smart-eng-api).",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)

# ============================================================
# SECTION 06 — CLOUD GCP
# ============================================================
section_divider("06", "Cloud GCP & Production",
                "GCS · Pub/Sub · MLflow · Cloud Run · Grafana")

s = content(5, "Extension cloud GCP (Smart-Eng)", 18)
fit_image(s, os.path.join(SHOTS, "gcp_verify_terminal.png"), 0.55, 1.55, 5.8, 2.35)
fit_image(s, os.path.join(SHOTS, "medallion_gcs_terminal.png"), 0.55, 4.05, 5.8, 2.35)
card(s, 6.55, 1.55, 6.3, 4.85)
txt(s, 6.8, 1.7, 5.8, 0.4, "Chaîne déployée", size=17, bold=True, color=ORANGE)
steps = [
    "1. Chargement des données brutes (upload_to_gcs.py)",
    "2. Medallion batch sur GCS (batch_medallion_gcs.py)",
    "3. Démonstration Pub/Sub (pubsub_consumption_producer.py)",
    "4. Préparation des features ML (prepare_ml_data.py)",
    "5. Entraînement XGBoost + suivi MLflow (train_xgboost.py)",
    "6. Déploiement API Cloud Run (deploy_api.ps1)",
]
txt(s, 6.8, 2.2, 5.8, 3.8, ["• " + st for st in steps], size=13.5, color=DARK, line_spacing=1.35)
fit_image(s, os.path.join(SHOTS, "pubsub_demo_terminal.png"), 6.55, 4.05, 6.3, 2.35)

s = content(5, "Validation XGBoost — fold 3", 19)
fit_image(s, os.path.join(FIGS, "xgboost_predictions_vs_actual.png"), 0.55, 1.6, 8.0, 4.45)
txt(s, 0.55, 6.1, 8.0, 0.35,
    "Fig. 7 : XGBoost vs consommation réelle (validation temporelle, 7 jours). WAPE fold 3 = 5,16 %.",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)
card(s, 8.75, 1.7, 3.95, 4.55)
txt(s, 9.0, 1.85, 3.55, 0.4, "CV temporelle", size=17, bold=True, color=ORANGE)
txt(s, 9.0, 2.35, 3.55, 3.7, [
    [("Fold 2 : ", True, DARK, 13), ("WAPE 8,02 %", False, DARK, 13)],
    [("Fold 3 : ", True, DARK, 13), ("WAPE 5,16 %", False, DARK, 13)],
    [("Moy. 2–3 : ", True, GREEN, 13), ("WAPE 6,59 %", False, DARK, 13)],
    [("", False, DARK, 8)],
    [("Fold 1 exclu : ", True, ORANGE, 12), ("cold start (retards 168 h).", False, DARK, 12)],
    [("Modèle servi : ", True, DARK, 12), ("432 406 features, 50 bâtiments.", False, DARK, 12)],
], size=13, line_spacing=1.3)

s = content(5, "Cloud Run — API en production", 20)
fit_image(s, os.path.join(SHOTS, "cloud_run_swagger_api.png"), 0.55, 1.55, 6.2, 4.9)
fit_image(s, os.path.join(SHOTS, "cloud_run_predict_response.png"), 6.95, 1.55, 5.9, 4.9)
txt(s, 0.55, 6.5, 12.3, 0.35,
    "Fig. 8 : Swagger Cloud Run + test POST /predict (112,09 kWh).",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)

s = content(5, "Architecture globale du pipeline", 21)
fit_image(s, os.path.join(FIGS, "pipeline_total_architecture.png"), 0.55, 1.55, 12.2, 4.9)
txt(s, 0.55, 6.45, 12.2, 0.35,
    "Fig. 9 : Vue d'ensemble — IoT (MQTT/Kafka/Spark) + Cloud GCP + observabilité.",
    size=11, color=GRAY, align=PP_ALIGN.CENTER)

# ============================================================
# CONCLUSIONS (updated)
# ============================================================
s = content(5, "Conclusions & Perspectives", 22)
findings = [
    "Pipeline IoT validé : 3 modèles ONNX (WAPE 4,47 %, MAE occ. 1,19 pers.).",
    "Pipeline cloud GCP : XGBoost en production (WAPE CV 6,59 %, API HTTPS).",
    "Medallion bout en bout : local (Spark) + cloud (GCS, 12 M lignes Gold).",
    "Observabilité duale : Power BI (métier) + Grafana/Prometheus (technique).",
    "Anomalies : calibration en cours (déséquilibre de classes documenté).",
]
yy = 1.55
for i, f in enumerate(findings):
    y = yy + i * 0.72
    rect(s, 0.6, y, 0.5, 0.5, ORANGE, shape=MSO_SHAPE.OVAL)
    txt(s, 0.6, y, 0.5, 0.5, str(i + 1), size=15, bold=True, color=WHITE,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    txt(s, 1.3, y + 0.02, 7.0, 0.65, f, size=13, bold=True, color=DARK,
        anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.05)
card(s, 8.55, 1.55, 4.2, 3.8)
txt(s, 8.8, 1.7, 3.75, 0.4, "Perspectives", size=17, bold=True, color=ORANGE)
txt(s, 8.8, 2.25, 3.75, 3.0, [
    "• TFT + optimisation hyperparamètres.",
    "• Calibration détecteur d'anomalies.",
    "• Connexion ONNX → boucle Gold.",
    "• Déploiement campus UM6P réel.",
    "• Étude économies d'énergie (MAD).",
], size=13, color=DARK, line_spacing=1.3)
rect(s, 0.6, 5.55, 12.15, 1.0, GREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
txt(s, 0.9, 5.68, 11.6, 0.75, [
    [("Démo live : ", True, WHITE, 15),
     ("POST /predict Cloud Run  ·  Grafana  ·  MLflow  ·  ~92 % avancement global", False, WHITE, 15)],
], size=15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.1)

# ============================================================
# THANK YOU
# ============================================================
s = slide()
rect(s, 0, 0, SW, SH, ORANGE)
rect(s, 0, 0, SW, 1.15, WHITE)
iw, ih = Image.open(UM6P).size
s.shapes.add_picture(UM6P, Inches(SW - 0.6 - 0.7 * iw / ih), Inches(0.24), height=Inches(0.7))
iw, ih = Image.open(UMI).size
s.shapes.add_picture(UMI, Inches(0.6), Inches(0.30), height=Inches(0.62))
rect(s, SW / 2 - 1.4, 2.85, 2.8, 0.04, WHITE)
txt(s, 0.6, 3.15, 12.1, 1.1, "MERCI", size=54, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 0.6, 4.5, 12.1, 0.5, "Questions et discussion", size=22, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 0.6, 5.5, 12.1, 0.45, "Achraf ER-RAHOUTI", size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 0.6, 6.0, 12.1, 0.4,
    "Encadré par : Pr. Ali Oubelkacem (UMI)  ·  Pr. Khalid Baba (UM6P)",
    size=14, color=WHITE, align=PP_ALIGN.CENTER)
txt(s, 0.6, 6.5, 12.1, 0.4, "UM6P  |  UMI", size=17, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

OUT = os.path.join(PRES, "Presentation_PFE_Energie.pptx")
prs.save(OUT)
print("SAVED:", OUT, "slides:", len(prs.slides._sldIdLst))
