#!/usr/bin/env python3
"""Apply BIG/MEDIUM figure tier policy to presentation build scripts."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ROOT / "deliverables" / "presentation" / "build_presentation_soutenance_final.py",
    ROOT / "deliverables" / "presentation" / "build_presentation_um6p_v2.py",
]

OLD_LAYOUT = '''# Jury-readable image layout presets (13.333" x 7.5" slide)
IMG_FULL = dict(bl=0.35, bt=1.20, bw=12.60, bh=5.90)   # ~89% slide area
IMG_HERO = dict(bl=0.35, bt=1.25, bw=12.60, bh=5.75)   # hero screenshots
IMG_TWO_L = dict(bl=0.35, bt=1.35, bw=6.05, bh=5.35)   # two-up left (~45%)
IMG_TWO_R = dict(bl=6.93, bt=1.35, bw=6.05, bh=5.35)   # two-up right
IMG_CAP_Y = 6.78'''

NEW_LAYOUT = '''# Figure tiers for jury demo (13.333" x 7.5" slide) — SMALL forbidden
# TIER BIG: one figure dominates (notebook EDA, outage, model rank, Eraser, CC, Brain)
IMG_BIG = dict(bl=0.37, bt=1.18, bw=12.55, bh=5.85)       # 12.4–12.6 x 5.65–5.90
# TIER MEDIUM: two-up or figure + text (IF, Cloud Run, Grafana, Power BI pairs)
IMG_MED_L = dict(bl=0.37, bt=1.32, bw=5.95, bh=5.15)      # >= 5.9 x 5.0
IMG_MED_R = dict(bl=7.01, bt=1.32, bw=5.95, bh=5.15)
IMG_CAP_Y = 6.72
MIN_IMG_W = 5.0   # content slides: never below this width
MIN_IMG_H = 4.5   # content slides: never below this height
# Legacy aliases (same tiers)
IMG_FULL = IMG_BIG
IMG_HERO = IMG_BIG
IMG_TWO_L = IMG_MED_L
IMG_TWO_R = IMG_MED_R'''

OLD_FIT_BLOCK = '''def fit_image(s, path, bl, bt, bw, bh, *, cover=False, min_width=None):
    """Place image in box (inches). Default: contain + center. cover=True: fill box (crop)."""
    path = str(path)
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Image : {os.path.basename(path)}]", size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    _track(path)
    iw, ih = Image.open(path).size
    r = iw / ih
    box_r = bw / bh
    if cover:
        if box_r > r:
            w, h = bw, bw / r
        else:
            h, w = bh, bh * r
    else:
        if box_r > r:
            h, w = bh, bh * r
        else:
            w, h = bw, bw / r
    if min_width is not None and w < min_width:
        w = min_width
        h = w / r
        if h > bh:
            h = bh
            w = h * r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def fit_full(s, path):
    fit_image(s, path, **IMG_FULL)


def fit_hero(s, path):
    fit_image(s, path, **IMG_HERO, cover=True)


def fit_two(s, path, side="left"):
    fit_image(s, path, **(IMG_TWO_L if side == "left" else IMG_TWO_R))


def cap_full(s, text):
    caption(s, IMG_FULL["bl"], IMG_CAP_Y, IMG_FULL["bw"], text)


def cap_hero(s, text):
    caption(s, IMG_HERO["bl"], IMG_CAP_Y, IMG_HERO["bw"], text)


def cap_two(s, text, side="left"):
    box = IMG_TWO_L if side == "left" else IMG_TWO_R
    caption(s, box["bl"], IMG_CAP_Y, box["bw"], text)'''

NEW_FIT_BLOCK = '''def _frame_box(s, bl, bt, bw, bh):
    """Subtle legacy-style frame around figure area."""
    card(s, bl, bt, bw, bh, fill=WHITE, border=LINE)


def fit_image(s, path, bl, bt, bw, bh, *, cover=False, min_width=None, min_height=None, framed=False):
    """Place image in box (inches). contain=center (default) or cover=fill+crop."""
    path = str(path)
    if not os.path.isfile(path):
        txt(s, bl, bt + bh / 2 - 0.2, bw, 0.4,
            f"[Image : {os.path.basename(path)}]", size=12, color=GRAY, align=PP_ALIGN.CENTER)
        return
    if framed:
        _frame_box(s, bl, bt, bw, bh)
    _track(path)
    iw, ih = Image.open(path).size
    r = iw / ih
    box_r = bw / bh
    if cover:
        if box_r > r:
            w, h = bw, bw / r
        else:
            h, w = bh, bh * r
    else:
        if box_r > r:
            h, w = bh, bh * r
        else:
            w, h = bw, bw / r
    floor_w = min_width if min_width is not None else MIN_IMG_W
    floor_h = min_height if min_height is not None else MIN_IMG_H
    w = max(w, min(floor_w, bw))
    h = max(h, min(floor_h, bh))
    if w / h > r:
        w = h * r
    else:
        h = w / r
    if w > bw:
        w, h = bw, bw / r
    if h > bh:
        h, w = bh, bh * r
    l = bl + (bw - w) / 2
    t = bt + (bh - h) / 2
    s.shapes.add_picture(path, Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def fit_big(s, path, *, cover=False, framed=True):
    """TIER BIG — hero figure (12.55 x 5.85 in)."""
    fit_image(s, path, **IMG_BIG, cover=cover, min_width=10.0, min_height=5.0, framed=framed)


def fit_medium(s, path, side="left", *, framed=True):
    """TIER MEDIUM — two-up figure (5.95 x 5.15 in each)."""
    box = IMG_MED_L if side == "left" else IMG_MED_R
    fit_image(s, path, **box, min_width=5.5, min_height=4.8, framed=framed)


def cap_big(s, text):
    caption(s, IMG_BIG["bl"], IMG_CAP_Y, IMG_BIG["bw"], text)


def cap_medium(s, text, side="left"):
    box = IMG_MED_L if side == "left" else IMG_MED_R
    caption(s, box["bl"], IMG_CAP_Y, box["bw"], text)


# Backward-compatible aliases
fit_full = lambda s, p: fit_big(s, p, cover=False)
fit_hero = lambda s, p: fit_big(s, p, cover=True)
fit_two = fit_medium
cap_full = cap_big
cap_hero = cap_big
cap_two = cap_medium'''

OLD_CAPTION = '''def caption(s, l, t, w, text):
    txt(s, l, t, w, 0.35, text, size=11, color=GRAY, align=PP_ALIGN.CENTER)'''

NEW_CAPTION = '''def caption(s, l, t, w, text):
    txt(s, l, t, w, 0.38, text, size=12, color=GRAY, align=PP_ALIGN.CENTER)'''

# Explicit tier calls (readability for demo audit)
CALL_REPLACEMENTS = [
    ("fit_two(s, FIGS / \"chart_objectives_kpi.png\", \"left\")\n    cap_two(", "fit_medium(s, FIGS / \"chart_objectives_kpi.png\", \"left\")\n    cap_medium("),
    ("fit_full(s,", "fit_big(s,"),
    ("cap_full(s,", "cap_big(s,"),
    ("fit_hero(s,", "fit_big(s,"),
    ("cap_hero(s,", "cap_big(s,"),
    ("fit_two(s,", "fit_medium(s,"),
    ("cap_two(s,", "cap_medium(s,"),
]

# Screenshots benefit from cover fill
COVER_BIG = [
    "fit_big(s, eraser_pipeline())",
    "fit_big(s, shot_prefer(\"mlflow_ui_v2_2026-08-02.png\", \"mlflow_experiments.png\"))",
    "fit_big(s, shot(\"powerbi_overview.png\"))",
    "fit_big(s, cc)",
    "fit_big(s, shot_prefer(\"brain_chat_v2_2026-08-02.png\", \"chatbot_campus_advisor.png\"))",
]


def patch_file(path: Path) -> None:
    text = path.read_text(encoding="utf-8-sig")
    if OLD_LAYOUT in text:
        text = text.replace(OLD_LAYOUT, NEW_LAYOUT, 1)
    elif "IMG_BIG" in text:
        print(f"  layout already tiered: {path.name}")
    else:
        print(f"  WARN layout block not found in {path.name}")

    if OLD_FIT_BLOCK in text:
        text = text.replace(OLD_FIT_BLOCK, NEW_FIT_BLOCK, 1)
    elif "def fit_big" in text:
        print(f"  fit block already tiered: {path.name}")
    else:
        print(f"  WARN fit block not found in {path.name}")

    text = text.replace(OLD_CAPTION, NEW_CAPTION, 1)

    for old, new in CALL_REPLACEMENTS:
        text = text.replace(old, new)

    for needle in COVER_BIG:
        plain = needle + ")"
        cover = needle + ", cover=True)"
        if plain in text and ", cover=True" not in plain:
            text = text.replace(plain, cover)

    path.write_text(text, encoding="utf-8")
    print(f"Patched {path.name}")


def patch_reveal_css() -> None:
    css_path = ROOT / "deliverables" / "presentation" / "soutenance" / "css" / "theme-campus-omega.css"
    if not css_path.is_file():
        return
    text = css_path.read_text(encoding="utf-8")
    addition = """
/* Demo figure tiers */
.reveal .figure-single img,
.reveal .figure-hero img { max-height: 75vh; min-height: 55vh; width: 100%; object-fit: contain; }
.reveal .figure-grid img,
.reveal .figure-medium img { max-height: 65vh; min-height: 55vh; width: 100%; object-fit: contain; }
"""
    marker = "/* Demo figure tiers */"
    if marker not in text:
        text = text.rstrip() + "\n" + addition
        css_path.write_text(text, encoding="utf-8")
        print("Patched theme-campus-omega.css")


def main() -> None:
    for target in TARGETS:
        if target.is_file():
            patch_file(target)
    patch_reveal_css()


if __name__ == "__main__":
    main()
