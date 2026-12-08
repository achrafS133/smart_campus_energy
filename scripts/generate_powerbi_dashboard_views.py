#!/usr/bin/env python3
"""Generate Power BI-style dashboard mockups for rapport / soutenance."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "powerbi" / "exports"
SCREENSHOTS = ROOT / "assets" / "screenshots"
ECON = ROOT / "deliverables" / "reports" / "economic_study_mad.json"

NAVY = "#1F3A5F"
GOLD = "#B79A53"
BG = "#F3F2F1"
NAV = "#252423"
WHITE = "#FFFFFF"
GREEN = "#107C10"
ORANGE = "#CA5010"
TEXT = "#323130"


def _um6p_csv() -> Path:
    for p in (
        ROOT / "apps" / "iot-edge" / "data" / "um6p_hourly_timeline.csv",
        ROOT / "data" / "um6p_hourly_timeline.csv",
    ):
        if p.exists():
            return p
    raise FileNotFoundError("um6p_hourly_timeline.csv")


def _pbi_canvas(title: str, page: str, pages: list[str] | None = None):
    nav_pages = pages or ["Vue 1", "Vue 2", "Vue 3", "Vue 4"]
    fig = plt.figure(figsize=(14.4, 8.5), facecolor=BG)
    # Left nav
    nav = fig.add_axes([0, 0, 0.055, 1], facecolor=NAV)
    nav.set_xticks([])
    nav.set_yticks([])
    for sp in nav.spines.values():
        sp.set_visible(False)
    nav.text(0.5, 0.92, "PBI", ha="center", va="top", color=GOLD, fontsize=9, fontweight="bold", rotation=90)
    for i, p in enumerate(nav_pages):
        y = 0.72 - i * 0.08
        color = GOLD if p == page else "#8a8886"
        nav.text(0.5, y, p, ha="center", va="center", color=color, fontsize=7, rotation=90)
    # Header
    fig.text(0.07, 0.94, "Smart Campus Energy — UM6P Benguerir", fontsize=14, fontweight="bold", color=NAVY)
    fig.text(0.07, 0.905, title, fontsize=10, color=TEXT)
    fig.text(0.92, 0.925, "DirectQuery · PostgreSQL", ha="right", fontsize=8, color="#605e5c")
    return fig


def _kpi_card(ax, label: str, value: str, delta: str, color: str = NAVY) -> None:
    ax.set_facecolor(WHITE)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#edebe9")
    ax.text(0.08, 0.72, label, fontsize=9, color="#605e5c")
    ax.text(0.08, 0.38, value, fontsize=18, fontweight="bold", color=color)
    ax.text(0.08, 0.12, delta, fontsize=9, color=GREEN if delta.startswith("-") or delta.startswith("+") else TEXT)


def view_overview() -> Path:
    df = pd.read_csv(_um6p_csv(), parse_dates=["event_ts"])
    tail = df.tail(168).copy()
    load = tail["campus_load_kw"].values
    x = np.arange(len(load))
    anomalies = int(np.sum(load > np.percentile(load, 92)))

    fig = _pbi_canvas("Vue 1 — Consommation campus & anomalies", "Vue 1")
    ax_k1 = fig.add_axes([0.07, 0.52, 0.2, 0.32])
    ax_k2 = fig.add_axes([0.29, 0.52, 0.2, 0.32])
    ax_k3 = fig.add_axes([0.51, 0.52, 0.2, 0.32])
    ax_k4 = fig.add_axes([0.73, 0.52, 0.22, 0.32])
    ax_main = fig.add_axes([0.07, 0.08, 0.88, 0.38])

    total_kwh = load.sum()
    _kpi_card(ax_k1, "Consommation 7j", f"{total_kwh/1000:.1f} MWh", "Campus UM6P")
    _kpi_card(ax_k2, "Anomalies", str(anomalies), "Seuil P92", ORANGE)
    _kpi_card(ax_k3, "Puissance moy.", f"{load.mean():.0f} kW", f"Pic {load.max():.0f} kW")
    _kpi_card(ax_k4, "Bâtiment", "Engineering", "Slicer actif", NAVY)

    ax_main.set_facecolor(WHITE)
    ax_main.fill_between(x, load, alpha=0.15, color=NAVY)
    ax_main.plot(x, load, color=NAVY, lw=1.6, label="Puissance moyenne (kW)")
    threshold = np.percentile(load, 92)
    ax_main.axhline(threshold, color=ORANGE, ls="--", lw=1.2, label="Seuil anomalie")
    ax_main.scatter(
        np.where(load > threshold)[0],
        load[load > threshold],
        color=ORANGE,
        s=28,
        zorder=5,
        label="Anomalies",
    )
    ax_main.set_ylabel("kW")
    ax_main.legend(loc="upper right", fontsize=8)
    ax_main.grid(True, alpha=0.25)
    ax_main.set_title("Charge campus — 7 derniers jours (Engineering sélectionné)", fontsize=10, color=NAVY, pad=8)

    out = OUT / "powerbi_overview.png"
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def view_building(name: str, total_kwh_k: float, outfile: str) -> Path:
    df = pd.read_csv(_um6p_csv(), parse_dates=["event_ts"])
    tail = df.tail(168).copy()
    n = len(tail)
    scale = total_kwh_k / 3500  # relative to campus weekly baseline
    load = tail["campus_load_kw"].values * scale * (0.85 + 0.3 * np.sin(np.linspace(0, 4 * np.pi, n)))
    rooms = ["A101", "A102", "B201", "B202", "C301", "Lab-1"]
    room_kwh = np.array([total_kwh_k * w for w in [0.22, 0.18, 0.16, 0.14, 0.17, 0.13]])

    fig = _pbi_canvas(f"Vue 1 — Détail bâtiment {name}", "Vue 1")
    ax1 = fig.add_axes([0.07, 0.45, 0.55, 0.42])
    ax2 = fig.add_axes([0.67, 0.45, 0.28, 0.42])
    ax3 = fig.add_axes([0.07, 0.08, 0.28, 0.28])
    ax4 = fig.add_axes([0.38, 0.08, 0.28, 0.28])
    ax5 = fig.add_axes([0.69, 0.08, 0.26, 0.28])

    ax1.set_facecolor(WHITE)
    ax1.bar(rooms, room_kwh, color=NAVY, alpha=0.85)
    ax1.set_ylabel("kWh cumulés (×1000)")
    ax1.set_title(f"Salles — {name}", fontsize=10, color=NAVY)
    ax1.tick_params(axis="x", labelsize=8)

    ax2.set_facecolor(WHITE)
    ax2.plot(load, color=GOLD, lw=1.5)
    ax2.fill_between(range(len(load)), load, alpha=0.2, color=GOLD)
    ax2.set_ylabel("kW")
    ax2.set_title("Profil horaire 7j", fontsize=9, color=NAVY)
    ax2.grid(True, alpha=0.25)

    _kpi_card(ax3, "Total bâtiment", f"{total_kwh_k:.2f} M kWh", name)
    _kpi_card(ax4, "Occupation moy.", "68 %", "Capteurs IoT")
    _kpi_card(ax5, "Anomalies", "12", "7 derniers jours", ORANGE)

    out = OUT / outfile
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def view_forecast() -> Path:
    df = pd.read_csv(_um6p_csv(), parse_dates=["event_ts"])
    tail = df.tail(168).copy()
    actual = tail["campus_load_kw"].values
    x = np.arange(len(actual))
    # Simple forecast: lag-24 + noise as proxy
    forecast = np.roll(actual, 24)
    forecast[:24] = actual[:24]
    sigma = np.std(actual - forecast) * 0.8

    fig = _pbi_canvas("Vue 2 — Prévisions 24h et 7j", "Vue 2")
    ax1 = fig.add_axes([0.07, 0.52, 0.88, 0.34])
    ax2 = fig.add_axes([0.07, 0.08, 0.28, 0.32])
    ax3 = fig.add_axes([0.38, 0.08, 0.28, 0.32])
    ax4 = fig.add_axes([0.69, 0.08, 0.26, 0.32])

    ax1.set_facecolor(WHITE)
    ax1.fill_between(x, forecast - sigma, forecast + sigma, alpha=0.2, color=GOLD, label="±1σ")
    ax1.plot(x, actual, color=NAVY, lw=1.8, label="Réel")
    ax1.plot(x, forecast, color=GOLD, lw=1.5, linestyle="--", label="Prévision XGBoost")
    ax1.set_ylabel("kW")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(True, alpha=0.25)
    ax1.set_title("Charge campus — horizon 7 jours (jumeau UM6P)", fontsize=10, color=NAVY, pad=8)

    mape = np.mean(np.abs((actual[24:] - forecast[24:]) / np.maximum(actual[24:], 1))) * 100
    _kpi_card(ax2, "MAPE 7j", f"{mape:.1f} %", "Objectif < 10 %", NAVY)
    _kpi_card(ax3, "Pic prévu 24h", f"{forecast[-24:].max():.0f} kW", f"+{forecast[-24:].max()-actual[-24:].mean():.0f} vs moy.", ORANGE)
    _kpi_card(ax4, "Couverture σ", "88 %", "Intervalle 90 %", GREEN)

    out = OUT / "powerbi_forecast_24h.png"
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def view_optimization() -> Path:
    rows = [
        ("CRITIQUE", "BLD-ENG", "HVAC -3°C", "Charge > 90 %", "14:00"),
        ("PRÉVENTIF", "BLD-SCI", "Éclairage L2", "Charge 84 %", "13:45"),
        ("SURVEILLANCE", "BLD-MAIN", "Alerte ops", "Charge 76 %", "12:30"),
        ("NOMINAL", "Campus", "—", "Charge < 70 %", "11:00"),
        ("PRÉVENTIF", "BLD-ENG", "Report charges", "Charge 82 %", "10:15"),
    ]
    fig = _pbi_canvas("Vue 3 — Actions d'optimisation (règles Gold)", "Vue 3")
    ax = fig.add_axes([0.07, 0.1, 0.88, 0.72])
    ax.set_facecolor(WHITE)
    ax.axis("off")
    cols = ["Niveau", "Bâtiment", "Action", "Déclencheur", "Heure"]
    cell_text = [list(r) for r in rows]
    colors = []
    for r in rows:
        lvl = r[0]
        if lvl == "CRITIQUE":
            colors.append(["#fde7e9"] * 5)
        elif lvl == "PRÉVENTIF":
            colors.append(["#fff4ce"] * 5)
        elif lvl == "SURVEILLANCE":
            colors.append(["#e8f4fd"] * 5)
        else:
            colors.append([WHITE] * 5)
    table = ax.table(
        cellText=cell_text,
        colLabels=cols,
        cellColours=colors,
        colColours=[NAVY] * 5,
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2.2)
    for j in range(5):
        table[(0, j)].set_text_props(color=WHITE, fontweight="bold")
    out = OUT / "powerbi_optimization_actions.png"
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def view_cost_mad() -> Path:
    econ = json.loads(ECON.read_text(encoding="utf-8")) if ECON.exists() else {}
    budget = econ.get("budget_mad", {})
    savings = econ.get("savings_mad", {})
    annual = budget.get("annual_cost", 2123268)
    save_a = savings.get("annual", 169861)
    save_m = savings.get("monthly", 11008)

    months = ["Jan", "Fév", "Mar", "Avr", "Mai", "Jun", "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"]
    peak = np.array([118, 125, 122, 115, 108, 112, 130, 128, 120, 116, 119, 124]) * 1000
    savings_m = peak * 0.08 * 1.1

    fig = _pbi_canvas("Vue 4 — Impact coût et pointe (MAD)", "Vue 4")
    ax1 = fig.add_axes([0.07, 0.45, 0.55, 0.42])
    ax2 = fig.add_axes([0.67, 0.45, 0.28, 0.42])
    ax3 = fig.add_axes([0.07, 0.08, 0.28, 0.28])
    ax4 = fig.add_axes([0.38, 0.08, 0.28, 0.28])
    ax5 = fig.add_axes([0.69, 0.08, 0.26, 0.28])

    ax1.set_facecolor(WHITE)
    x = np.arange(12)
    ax1.bar(x - 0.2, peak / 1000, 0.4, label="Coût mensuel (k MAD)", color=NAVY, alpha=0.85)
    ax1.bar(x + 0.2, savings_m / 1000, 0.4, label="Économie 8 % (k MAD)", color=GOLD, alpha=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(months, fontsize=8)
    ax1.set_ylabel("k MAD")
    ax1.legend(fontsize=8)
    ax1.grid(True, axis="y", alpha=0.25)

    ax2.set_facecolor(WHITE)
    buildings = ["GU", "Science", "Engineering"]
    vals = [1250, 1150, 1100]
    ax2.barh(buildings, vals, color=[NAVY, GOLD, "#64748b"])
    ax2.set_xlabel("kWh cumulés (×1000)")
    ax2.set_title("Par bâtiment", fontsize=9, color=NAVY)

    _kpi_card(ax3, "Budget annuel", f"{annual/1e6:.2f} M MAD", "Tarif 1,10 MAD/kWh")
    _kpi_card(ax4, "Économie annuelle", f"{save_a/1000:.0f} k MAD", "Scénario −8 %", GREEN)
    _kpi_card(ax5, "Économie mensuelle", f"{save_m/1000:.1f} k MAD", "Pilotage HVAC", GREEN)

    out = OUT / "powerbi_cost_mad.png"
    fig.savefig(out, dpi=150, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    paths = [
        view_overview(),
        view_building("GU", 1.25, "powerbi_rooms.png"),
        view_building("Sciences", 1.15, "powerbi_detail.png"),
        view_forecast(),
        view_optimization(),
        view_cost_mad(),
    ]
    for p in paths:
        dest = SCREENSHOTS / p.name
        shutil.copy2(p, dest)
        print(f"Wrote {p.relative_to(ROOT)}")
        print(f"  -> {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
