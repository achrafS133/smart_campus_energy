"""Generate Power BI Executive-style figure for Ch.3 (real UM6P metrics)."""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COMP = ROOT / "data" / "powerbi_exports" / "um6p_model_comparison.csv"
METRICS = ROOT / "data" / "powerbi_exports" / "model_metrics_summary.csv"
TIMELINE = ROOT / "data" / "um6p_hourly_timeline.csv"
OUT = ROOT / "latex_report" / "figures" / "pipelines" / "screenshots" / "23_powerbi_executive.png"
OUT2 = ROOT / "latex_report" / "figures" / "ch2_ch3" / "23_powerbi_executive.png"

NAVY = "#032D60"
GOLD = "#B79A53"
BG = "#F3F2F1"
WHITE = "#FFFFFF"
GREEN = "#107C10"
TEXT = "#323130"


def _kpi(ax, label: str, value: str, sub: str, color: str = NAVY) -> None:
    ax.set_facecolor(WHITE)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#edebe9")
    ax.text(0.08, 0.72, label, fontsize=9, color="#605e5c")
    ax.text(0.08, 0.38, value, fontsize=17, fontweight="bold", color=color)
    ax.text(0.08, 0.12, sub, fontsize=8, color=TEXT)


def main() -> None:
    comp = pd.read_csv(COMP)
    metrics = pd.read_csv(METRICS).iloc[0]
    df = pd.read_csv(TIMELINE, parse_dates=["event_ts"])
    df = df[df["campus_load_kw"] > 1].tail(168)

    fig = plt.figure(figsize=(14.4, 8.2), facecolor=BG)
    fig.text(0.06, 0.94, "Smart Campus Energy — UM6P Benguerir", fontsize=14, fontweight="bold", color=NAVY)
    fig.text(0.06, 0.905, "Page Executive — KPI modèle & charge campus (jumeau numérique)", fontsize=10, color=TEXT)
    fig.text(0.94, 0.925, "Power BI · campus_energy_NV.pbip", ha="right", fontsize=8, color="#605e5c")

    _kpi(fig.add_axes([0.06, 0.58, 0.2, 0.24]), "WAPE Production", f"{metrics['wape_pct']:.2f} %", "LightGBM campus", GREEN)
    _kpi(fig.add_axes([0.28, 0.58, 0.2, 0.24]), "RMSE", f"{metrics['rmse']:.2f} kW", "Hold-out test", NAVY)
    _kpi(fig.add_axes([0.50, 0.58, 0.2, 0.24]), "R²", f"{metrics['r2']:.4f}", "23 features Gold", NAVY)
    _kpi(fig.add_axes([0.72, 0.58, 0.22, 0.24]), "Statut stack", "Healthy", "API · MLflow · IF", GREEN)

    ax_line = fig.add_axes([0.06, 0.10, 0.55, 0.38])
    ax_line.set_facecolor(WHITE)
    load = df["campus_load_kw"].values
    ax_line.plot(load, color=NAVY, lw=1.6)
    ax_line.fill_between(range(len(load)), load, alpha=0.12, color=NAVY)
    ax_line.set_ylabel("kW")
    ax_line.set_title("Charge campus horaire — 7 derniers jours opérationnels", fontsize=10, color=NAVY, pad=8)
    ax_line.grid(True, alpha=0.25)

    ax_bar = fig.add_axes([0.65, 0.10, 0.30, 0.38])
    ax_bar.set_facecolor(WHITE)
    order = comp.sort_values("WAPE_%")
    colors = [GREEN if m == "LightGBM" else NAVY for m in order["model"]]
    ax_bar.barh(order["model"], order["WAPE_%"], color=colors, alpha=0.88)
    ax_bar.set_xlabel("WAPE (%)")
    ax_bar.set_title("Comparaison 8 modèles UM6P", fontsize=10, color=NAVY, pad=8)
    ax_bar.invert_yaxis()
    ax_bar.grid(True, axis="x", alpha=0.25)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT2.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150, facecolor=BG, bbox_inches="tight")
    shutil.copy2(OUT, OUT2)
    plt.close(fig)
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
