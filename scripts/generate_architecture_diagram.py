#!/usr/bin/env python3
"""Generate layered architecture diagram for PFE Smart Campus Energy."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "figures" / "chart_architecture_layers.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

# Palette UM6P
ORANGE = "#C84C31"
DARK = "#2D3436"
BLUE = "#1F3A5F"
GREEN = "#2E7D5A"
GRAY = "#5A6872"
LIGHT = "#F2F4F7"
WHITE = "#FFFFFF"

plt.rcParams.update({"font.family": "sans-serif", "font.size": 9})


def box(ax, x, y, w, h, title, items, face, edge=DARK, title_color=WHITE):
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.2, edgecolor=edge, facecolor=face, zorder=2,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - 0.35, title, ha="center", va="top",
            fontsize=10, fontweight="bold", color=title_color, zorder=3)
    for i, line in enumerate(items):
        ax.text(x + 0.15, y + h - 0.75 - i * 0.32, f"• {line}",
                ha="left", va="top", fontsize=8, color=DARK, zorder=3)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12,
        linewidth=1.2, color=GRAY, zorder=1,
    ))


def main() -> None:
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9)
    ax.axis("off")

    ax.text(7, 8.55, "Smart Campus Energy — Architecture globale (UMI / UM6P)",
            ha="center", fontsize=15, fontweight="bold", color=DARK)
    ax.text(7, 8.15, "Monorepo : Smart-Eng (Cloud/Batch)  +  vibe_agent (IoT/Temps réel)",
            ha="center", fontsize=10, color=GRAY)

    # Shared sources
    box(ax, 4.5, 7.0, 5, 0.85, "Sources de données",
        ["ASHRAE GEPIII (leak.feather)", "Open-Meteo Benguerir", "MQTT simulateur campus"],
        ORANGE, title_color=WHITE)

    # Two stacks
    ax.text(3.5, 6.55, "Pipeline Cloud — Smart-Eng", ha="center", fontsize=11,
            fontweight="bold", color=BLUE)
    ax.text(10.5, 6.55, "Pipeline IoT — smart-campus-iot", ha="center", fontsize=11,
            fontweight="bold", color=GREEN)

    # Cloud stack (left)
    box(ax, 0.4, 4.85, 6.2, 1.35, "Ingestion & Medallion",
        ["CSV / GCS / Pub-Sub", "Bronze → Silver → Gold (Spark/Delta)", "Feature engineering (24 vars)"],
        LIGHT, edge=BLUE)
    box(ax, 0.4, 3.25, 6.2, 1.35, "ML & MLOps",
        ["10 modèles · CV temporelle", "XGBoost Production · MLflow", "FastAPI / Cloud Run"],
        LIGHT, edge=BLUE)
    box(ax, 0.4, 1.65, 6.2, 1.35, "Analytics Cloud",
        ["Grafana · Prometheus", "Power BI (PostgreSQL)", "API HTTPS /predict"],
        LIGHT, edge=BLUE)

    # IoT stack (right)
    box(ax, 7.4, 4.85, 6.2, 1.35, "Edge & Streaming",
        ["EMQX MQTT · edge_gateway_sim", "Kafka · PySpark Structured Streaming", "Delta Lake (MinIO/S3)"],
        LIGHT, edge=GREEN)
    box(ax, 7.4, 3.25, 6.2, 1.35, "ML Edge (ONNX)",
        ["LSTM charge · occupation", "Isolation Forest anomalies", "onnxruntime · règles Gold"],
        LIGHT, edge=GREEN)
    box(ax, 7.4, 1.65, 6.2, 1.35, "Démo & BI campus",
        ["HorizonX dashboard", "MQTT live · WebSocket", "Jumeau numérique UM6P JSON/CSV"],
        LIGHT, edge=GREEN)

    # Shared deliverables bar
    box(ax, 2.0, 0.25, 10, 1.05, "Livrables monorepo (deliverables/)",
        ["Presentation_PFE_Energie.pptx · rapport_avancement.pdf · DESCRIPTION_PROJET.md · 17 graphiques ML"],
        "#E8EDF2", edge=GRAY, title_color=DARK)

    # Arrows cloud
    arrow(ax, 7, 7.0, 3.5, 6.2)
    arrow(ax, 3.5, 4.85, 3.5, 4.6)
    arrow(ax, 3.5, 3.25, 3.5, 3.0)
    arrow(ax, 3.5, 1.65, 3.5, 1.3)

    # Arrows IoT
    arrow(ax, 7, 7.0, 10.5, 6.2)
    arrow(ax, 10.5, 4.85, 10.5, 4.6)
    arrow(ax, 10.5, 3.25, 10.5, 3.0)
    arrow(ax, 10.5, 1.65, 10.5, 1.3)

    # Cross link
    ax.annotate("", xy=(6.6, 3.9), xytext=(7.4, 3.9),
                arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1.5))
    ax.text(7, 4.05, "ASHRAE\npartagé", ha="center", fontsize=7.5, color=ORANGE)

    legend = [
        mpatches.Patch(color=BLUE, label="Smart-Eng — batch / cloud / MLOps"),
        mpatches.Patch(color=GREEN, label="IoT — streaming / edge / démo campus"),
        mpatches.Patch(color=ORANGE, label="Données communes"),
    ]
    ax.legend(handles=legend, loc="lower left", fontsize=8, frameon=True)

    fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    print(f"OK  {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
