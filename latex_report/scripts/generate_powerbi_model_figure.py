"""Schematic Power BI semantic model (Ch.3) — clean layout for LaTeX."""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "latex_report" / "figures" / "pipelines" / "screenshots" / "powerbi_model_relationships.png"
OUT2 = ROOT / "latex_report" / "figures" / "ch2_ch3" / "powerbi_model_relationships.png"

NAVY = "#003366"
LIGHT = "#E8F0F8"
MLFLOW = "#E6F7F8"
MLFLOW_EDGE = "#0096A0"
EDGE = "#605E5C"
WHITE = "#FFFFFF"
INACTIVE = "#A4262C"


def _box(ax, xy, w, h, title, subtitle="", face=LIGHT, edge=NAVY):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.015,rounding_size=0.018",
        linewidth=1.1,
        edgecolor=edge,
        facecolor=face,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=7.2, color=EDGE)


def _arrow(ax, p1, p2, color=NAVY, ls="-", lw=1.0):
    ax.add_patch(
        FancyArrowPatch(
            p1,
            p2,
            arrowstyle="-|>",
            mutation_scale=11,
            linewidth=lw,
            color=color,
            linestyle=ls,
        )
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(13.2, 7.4), facecolor=WHITE)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.03, 0.955, "Modèle sémantique — campus_energy_NV.pbip", fontsize=13, fontweight="bold", color=NAVY)
    ax.text(
        0.03,
        0.915,
        "8 tables CSV + KPIs (21 mesures DAX)  ·  sous-modèle MLflow  ·  tables métier indépendantes",
        fontsize=9,
        color=EDGE,
    )

    bw, bh = 0.24, 0.115

    # MLflow chain (left)
    ml_x = 0.04
    ml_ys = [0.72, 0.52, 0.32]
    ml_labels = [
        ("mlflow_experiments", "2 expériences"),
        ("mlflow_runs", "4 runs"),
        ("mlflow_run_metrics", "21 métriques"),
    ]
    for y, (title, sub) in zip(ml_ys, ml_labels):
        _box(ax, (ml_x, y), bw, bh, title, sub, face=MLFLOW, edge=MLFLOW_EDGE)
    _arrow(ax, (ml_x + bw / 2, ml_ys[0]), (ml_x + bw / 2, ml_ys[0] - 0.04))
    _arrow(ax, (ml_x + bw / 2, ml_ys[1]), (ml_x + bw / 2, ml_ys[1] - 0.04))

    ax.text(ml_x + bw / 2, 0.865, "Chaîne MLflow", ha="center", fontsize=8.5, fontweight="bold", color=MLFLOW_EDGE)

    # Business tables (right grid)
    bx = 0.38
    col_gap = 0.28
    biz = [
        (0.72, "model_metrics_summary", "Production WAPE"),
        (0.72, "um6p_model_comparison", "8 modèles"),
        (0.52, "um6p_gold_sample", "500 lignes Gold"),
        (0.52, "drift_features", "PSI features"),
        (0.32, "api_prometheus_metrics", "19 métriques API"),
        (0.32, "KPIs", "21 mesures DAX"),
    ]
    for i, (y, title, sub) in enumerate(biz):
        x = bx if i % 2 == 0 else bx + col_gap
        _box(ax, (x, y), bw, bh, title, sub)

    ax.text(bx + col_gap / 2 + bw / 2, 0.865, "Tables métier (CSV)", ha="center", fontsize=8.5, fontweight="bold", color=NAVY)

    # Inactive RMSE link — above boxes, no text overlap
    y_link = 0.855
    x1 = bx + bw - 0.01
    x2 = bx + col_gap + 0.01
    _arrow(ax, (x1, y_link), (x2, y_link), color=INACTIVE, ls=(0, (4, 3)), lw=1.2)
    ax.text(
        bx + col_gap / 2 + bw / 2,
        y_link + 0.028,
        "Relation inactive : RMSE (model_metrics_summary → um6p_model_comparison)",
        ha="center",
        va="bottom",
        fontsize=7.5,
        color=INACTIVE,
    )

    # Footer legend
    legend_y = 0.10
    ax.add_patch(Rectangle((0.03, legend_y - 0.035), 0.94, 0.07, facecolor="#F8F9FA", edgecolor="#E1DFDD", linewidth=0.8))
    ax.plot([0.05, 0.09], [legend_y, legend_y], color=INACTIVE, lw=1.4, ls=(0, (4, 3)))
    ax.text(
        0.095,
        legend_y,
        "Relation inactive — évite les chemins ambigus dans Desktop/TMDL",
        va="center",
        fontsize=8,
        color=INACTIVE,
    )
    ax.text(
        0.52,
        legend_y,
        "Refresh : python scripts/export_powerbi_data.py",
        va="center",
        fontsize=8,
        color=EDGE,
        family="monospace",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT2.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=WHITE, bbox_inches="tight", pad_inches=0.08)
    shutil.copy2(OUT, OUT2)
    plt.close(fig)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
