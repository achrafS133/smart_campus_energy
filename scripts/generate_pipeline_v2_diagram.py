#!/usr/bin/env python3
"""Generate professional global Pipeline V2 diagram (jury-ready)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "figures" / "chart_pipeline_v2.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

ORANGE = "#C84C31"
DARK = "#1B2430"
BLUE = "#1F3A5F"
GREEN = "#2E7D5A"
VIOLET = "#5B4B8A"
TEAL = "#0F6E6E"
GRAY = "#5A6872"
LIGHT = "#F4F6F8"
WHITE = "#FFFFFF"
AMBER = "#8A6D3B"
CLOUD = "#3D5A80"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})


def box(ax, x, y, w, h, title, items, face, edge=DARK, title_color=WHITE):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.07",
            linewidth=1.25,
            edgecolor=edge,
            facecolor=face,
            zorder=2,
        )
    )
    ax.text(
        x + w / 2,
        y + h - 0.26,
        title,
        ha="center",
        va="top",
        fontsize=9.5,
        fontweight="bold",
        color=title_color,
        zorder=3,
    )
    for i, line in enumerate(items):
        ax.text(
            x + 0.12,
            y + h - 0.58 - i * 0.27,
            f"• {line}",
            ha="left",
            va="top",
            fontsize=7.4,
            color=DARK,
            zorder=3,
        )


def arrow(ax, x1, y1, x2, y2, color=GRAY):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>",
            mutation_scale=11,
            linewidth=1.2,
            color=color,
            zorder=1,
        )
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(17, 11))
    ax.set_xlim(0, 17)
    ax.set_ylim(0, 11)
    ax.axis("off")

    ax.text(
        8.5,
        10.55,
        "Smart Campus Energy — Global Pipeline V2",
        ha="center",
        fontsize=16,
        fontweight="bold",
        color=DARK,
    )
    ax.text(
        8.5,
        10.15,
        "PFE UMI / UM6P Benguerir · Jumeau numérique · MLOps · IoT · Graph-RAG · Command Center 3D",
        ha="center",
        fontsize=9.2,
        color=GRAY,
    )

    # Row 1 — Sources + Cloud
    box(
        ax,
        0.3,
        8.55,
        5.2,
        1.3,
        "1 · Data Sources",
        [
            "ASHRAE GEPIII (leak.feather)",
            "Open-Meteo Benguerir",
            "ENTSO-E ES actual load",
            "MQTT twin · 22 rooms UM6P",
        ],
        ORANGE,
    )
    box(
        ax,
        5.8,
        8.55,
        5.5,
        1.3,
        "2 · Ingestion & Feature Store",
        [
            "EMQX :1883 → Kafka topics",
            "Medallion lite → Parquet lake",
            "Feast materialize → Redis",
            "GCS / PubSub (GCP path)",
        ],
        BLUE,
    )
    box(
        ax,
        11.6,
        8.55,
        5.1,
        1.3,
        "3 · Training & Registry",
        [
            "LightGBM campus · WAPE 2,07 %",
            "Isolation Forest anomalies",
            "MLflow :5000 Production",
            "Gates WAPE < 3 % · CI GitLab",
        ],
        TEAL,
    )

    # Row 2
    box(
        ax,
        0.3,
        5.85,
        5.4,
        2.15,
        "4 · Serving & MLOps loop",
        [
            "FastAPI :8000 · Cloud Run EU",
            "/predict · /anomaly · /drift PSI",
            "drift_retrain_loop · audit PDF",
            "Prometheus :9090 · Grafana :3000",
            "Um6pFeatures contract (no mix ASHRAE)",
        ],
        LIGHT,
        edge=BLUE,
    )
    box(
        ax,
        6.0,
        5.85,
        5.4,
        2.15,
        "5 · Edge real-time · HorizonX",
        [
            "edge_gateway_sim MQTT replay",
            "HorizonX dashboard :8888",
            "SSE /events (snapshot + live)",
            "Vite proxy → Command Center",
            "Full Cinema: start_demo -Replay",
        ],
        LIGHT,
        edge=GREEN,
    )
    box(
        ax,
        11.7,
        5.85,
        5.0,
        2.15,
        "6 · PFE Brain · Graph-RAG",
        [
            "LangGraph multi-agent :8091",
            "Hybrid retrieval + FlashRank",
            "Tools: health · retrain",
            "168 chunks · jury Q&A pack",
            "Chat UI + /query/stream",
        ],
        LIGHT,
        edge=VIOLET,
    )

    # Row 3 — UX + Cloud deploy
    box(
        ax,
        0.3,
        3.35,
        8.3,
        1.95,
        "7 · Experience · Command Center Ω",
        [
            "Vite :5173/command-center · React Three Fiber (3D nodes + particles)",
            "Live SSE campus load · health strip · drift PSI · anomaly panel",
            "Swagger local/prod · Grafana panels · Brain chat",
        ],
        "#E9EEF5",
        edge=AMBER,
        title_color=DARK,
    )
    box(
        ax,
        8.9,
        3.35,
        7.8,
        1.95,
        "8 · Cloud & Delivery",
        [
            "GCP europe-west1 · smart-eng-api Cloud Run HTTPS",
            "GitLab CI: validate → test → train → build → deploy",
            "Livrables: mémoire · PPT · audit · DESCRIPTION_PROJET",
        ],
        "#E9EEF5",
        edge=CLOUD,
        title_color=DARK,
    )

    box(
        ax,
        0.3,
        1.2,
        16.4,
        1.65,
        "Demo ports · Full Cinema",
        [
            "API 8000 · HorizonX 8888 · Brain 8091 · Vite 5173 · MLflow 5000 · Grafana 3000 · EMQX 1883 · Kafka 9092",
            "Local: start_demo.ps1 -Replay -LocalApi   ·   Omega grid: run_omega_pipeline.ps1 -EntsoeOnce   ·   Prod: Cloud Run URL in .env.local",
        ],
        WHITE,
        edge=GRAY,
        title_color=DARK,
    )

    # Arrows
    arrow(ax, 5.5, 9.2, 5.8, 9.2, BLUE)
    arrow(ax, 11.3, 9.2, 11.6, 9.2, TEAL)
    arrow(ax, 2.9, 8.55, 2.9, 8.0, BLUE)
    arrow(ax, 8.55, 8.55, 8.7, 8.0, GREEN)
    arrow(ax, 14.15, 8.55, 14.2, 8.0, VIOLET)
    arrow(ax, 3.0, 5.85, 3.5, 5.3, AMBER)
    arrow(ax, 8.7, 5.85, 5.5, 4.5, AMBER)
    arrow(ax, 14.2, 5.85, 12.5, 5.3, AMBER)
    arrow(ax, 8.5, 3.35, 8.5, 2.85, GRAY)
    ax.annotate(
        "",
        xy=(5.7, 6.8),
        xytext=(6.0, 6.8),
        arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1.5),
    )
    ax.text(5.85, 7.05, "SSE", ha="center", fontsize=7, color=ORANGE, fontweight="bold")

    legend = [
        mpatches.Patch(color=ORANGE, label="Sources"),
        mpatches.Patch(color=BLUE, label="Batch / Feast / API"),
        mpatches.Patch(color=GREEN, label="IoT / HorizonX"),
        mpatches.Patch(color=VIOLET, label="Brain RAG"),
        mpatches.Patch(color=CLOUD, label="GCP Cloud Run"),
        mpatches.Patch(color=AMBER, label="Command Center"),
    ]
    ax.legend(handles=legend, loc="lower left", fontsize=8, frameon=True, ncol=3)

    ax.text(
        8.5,
        0.35,
        "V2 = ENTSO-E + Feast + LightGBM prod + FlashRank + Command Center 3D + drift/audit + Full Cinema",
        ha="center",
        fontsize=8,
        color=GRAY,
        style="italic",
    )

    fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    print(f"OK  {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
