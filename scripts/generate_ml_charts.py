#!/usr/bin/env python3
"""Generate ML & campus charts for rapport, presentation and deliverables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "assets" / "figures"
EDA = ROOT / "platform" / "eda"
ARTIFACTS = ROOT / "apps" / "ml-api" / "pipeline_2_ai" / "artifacts"
DATA = ROOT / "apps" / "ml-api" / "data"
FIG.mkdir(parents=True, exist_ok=True)

PALETTE = ["#94a3b8", "#64748b", "#f59e0b", "#10b981", "#06b6d4", "#7c3aed", "#8b5cf6", "#ec4899", "#ef4444", "#334155"]

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
})


def load_metrics() -> pd.DataFrame:
    csv_path = EDA / "model_comparison_metrics.csv"
    if not csv_path.exists():
        csv_path = ROOT / "deliverables" / "reports" / "model_comparison_metrics.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path).sort_values("MAPE")
    raise FileNotFoundError("Run scripts/train_and_compare_models.py first")


def load_um6p_metrics() -> pd.DataFrame:
    """Canonical 8-model campus comparison (train_um6p_forecast hold-out test)."""
    for csv_path in (
        ARTIFACTS / "um6p" / "um6p_model_comparison.csv",
        ROOT / "data" / "powerbi_exports" / "um6p_model_comparison.csv",
    ):
        if csv_path.exists():
            df = pd.read_csv(csv_path).rename(columns={"WAPE_%": "WAPE"})
            return df.sort_values("WAPE")
    raise FileNotFoundError("Run make train-um6p first (um6p_model_comparison.csv missing)")


def save(fig: plt.Figure, name: str) -> Path:
    out = FIG / name
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def chart_model_comparison_mape(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5))
    names = df["model"].tolist()
    mapes = df["MAPE"].tolist()
    colors = PALETTE[: len(names)]
    bars = ax.barh(names, mapes, color=colors, edgecolor="white")
    ax.axvline(10, color="#ef4444", linestyle="--", linewidth=1.2, label="Objectif 10 %")
    ax.set_xlabel("MAPE (%)")
    ax.set_title("Comparaison des modèles — MAPE (CV temporelle, 3 folds)")
    for b, v in zip(bars, mapes):
        ax.text(v + 0.2, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=8)
    ax.legend(loc="lower right")
    fig.tight_layout()
    return save(fig, "chart_model_comparison.png")


def chart_metrics_heatmap(df: pd.DataFrame) -> Path:
    cols = ["MAPE", "WAPE", "RMSE", "MAE", "sMAPE", "R2"]
    mat = df.set_index("model")[cols].copy()
    # Normaliser 0-1 pour heatmap (R2 inversé pour cohérence « meilleur = plus vert »)
    norm = mat.copy()
    for c in cols:
        if c == "R2":
            norm[c] = 1 - (mat[c] - mat[c].min()) / (mat[c].max() - mat[c].min() + 1e-9)
        else:
            norm[c] = (mat[c] - mat[c].min()) / (mat[c].max() - mat[c].min() + 1e-9)
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(norm.values, aspect="auto", cmap="RdYlGn_r")
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols)
    ax.set_yticks(range(len(mat)))
    ax.set_yticklabels(mat.index.tolist(), fontsize=8)
    for i in range(len(mat)):
        for j, c in enumerate(cols):
            val = mat.iloc[i, j]
            txt = f"{val:.1f}" if c != "R2" else f"{val:.3f}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=7, color="black")
    ax.set_title("Heatmap multi-métriques (valeurs brutes affichées)")
    fig.colorbar(im, ax=ax, label="Écart normalisé (vert = meilleur)")
    fig.tight_layout()
    return save(fig, "chart_metrics_heatmap.png")


def chart_rmse_mae(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(df))
    w = 0.35
    ax.bar(x - w / 2, df["RMSE"], w, label="RMSE (kWh)", color="#7c3aed")
    ax.bar(x + w / 2, df["MAE"], w, label="MAE (kWh)", color="#06b6d4")
    ax.set_xticks(x)
    ax.set_xticklabels(df["model"], rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("kWh")
    ax.set_title("RMSE et MAE par modèle")
    ax.legend()
    fig.tight_layout()
    return save(fig, "chart_rmse_mae_comparison.png")


def chart_r2_models(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.barh(df["model"], df["R2"], color="#10b981", edgecolor="white")
    ax.set_xlim(0.98, 1.001)
    ax.set_xlabel("R²")
    ax.set_title("Coefficient de détermination R²")
    fig.tight_layout()
    return save(fig, "chart_r2_comparison.png")


def chart_wape_smape(df: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(df))
    ax.bar(x - 0.2, df["WAPE"], 0.4, label="WAPE (%)", color="#f59e0b")
    ax.bar(x + 0.2, df["sMAPE"], 0.4, label="sMAPE (%)", color="#8b5cf6")
    ax.set_xticks(x)
    ax.set_xticklabels(df["model"], rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("%")
    ax.set_title("WAPE et sMAPE — erreurs pondérées")
    ax.legend()
    fig.tight_layout()
    return save(fig, "chart_wape_smape_comparison.png")


def chart_train_infer(df: pd.DataFrame) -> Path:
    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    x = np.arange(len(df))
    ax1.bar(x, df["train_time_s"], color="#64748b", label="Train (s)")
    ax1.set_ylabel("Temps entraînement (s)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["model"], rotation=35, ha="right", fontsize=8)
    ax2 = ax1.twinx()
    ax2.plot(x, df["infer_latency_ms"], "o-", color="#ef4444", label="Inférence (ms)")
    ax2.set_ylabel("Latence inférence (ms)")
    ax1.set_title("Coût computationnel — entraînement vs inférence")
    fig.tight_layout()
    return save(fig, "chart_train_time_latency.png")


def chart_um6p_wape_comparison(df: pd.DataFrame) -> Path:
    order = df.sort_values("WAPE")["model"].tolist()
    d = df.set_index("model").loc[order]
    colors = ["#10b981" if m == "LightGBM" else "#64748b" for m in order]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(order, d["WAPE"], color=colors, edgecolor="white")
    ax.axvline(3.0, color="#ef4444", linestyle="--", linewidth=1.2, label="Gate CI < 3 %")
    ax.set_xlabel("WAPE (%) — hold-out test")
    ax.set_title("Comparaison 8 modèles UM6P — champion LightGBM (2,066 %)")
    for b, v in zip(bars, d["WAPE"]):
        ax.text(v + 0.03, b.get_y() + b.get_height() / 2, f"{v:.3f}%", va="center", fontsize=8)
    ax.legend(loc="lower right")
    fig.tight_layout()
    return save(fig, "chart_um6p_model_comparison.png")


def chart_um6p_model_comparison_extended(df: pd.DataFrame) -> Path:
    order = df.sort_values("WAPE")["model"].tolist()
    d = df.set_index("model").loc[order]
    colors = ["#10b981" if m == "LightGBM" else "#64748b" for m in order]

    fig, axes = plt.subplots(2, 2, figsize=(12, 9))

    ax = axes[0, 0]
    ax.barh(order, d["WAPE"], color=colors)
    ax.axvline(3.0, color="#ef4444", linestyle="--")
    ax.set_xlabel("WAPE (%)")
    ax.set_title("WAPE (gate CI < 3 %)")

    ax = axes[0, 1]
    x = np.arange(len(order))
    ax.bar(x - 0.2, d["RMSE"], 0.4, label="RMSE (kW)", color="#7c3aed")
    ax.bar(x + 0.2, d["MAE"], 0.4, label="MAE (kW)", color="#06b6d4")
    ax.set_xticks(x)
    ax.set_xticklabels(order, rotation=35, ha="right", fontsize=7)
    ax.set_title("RMSE / MAE")
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    ax.bar(range(len(order)), d["R2"], color="#10b981")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=35, ha="right", fontsize=7)
    ax.set_title("R²")
    ax.set_ylim(0.85, 1.0)

    ax = axes[1, 1]
    ax.axis("off")
    rows = [[m, f"{d.loc[m, 'WAPE']:.3f}", f"{d.loc[m, 'RMSE']:.2f}", f"{d.loc[m, 'R2']:.4f}"] for m in order]
    table = ax.table(
        cellText=rows,
        colLabels=["Modèle", "WAPE %", "RMSE", "R²"],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1.1, 1.4)
    ax.set_title("Tableau récapitulatif (test hold-out)")

    fig.suptitle(
        "Comparaison étendue — 8 modèles UM6P (post-outage, operational_start 2024-05-15)",
        fontsize=13,
        y=1.01,
    )
    fig.tight_layout()
    return save(fig, "chart_um6p_model_comparison_extended.png")


def chart_model_comparison_extended(df: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    order = df.sort_values("MAPE")["model"].tolist()
    d = df.set_index("model").loc[order]
    colors = PALETTE[: len(order)]

    ax = axes[0, 0]
    ax.barh(order, d["MAPE"], color=colors)
    ax.axvline(10, color="#ef4444", linestyle="--")
    ax.set_xlabel("MAPE (%)")
    ax.set_title("MAPE")

    ax = axes[0, 1]
    ax.bar(range(len(order)), d["RMSE"], color="#7c3aed", label="RMSE")
    ax.bar(range(len(order)), d["MAE"], color="#06b6d4", alpha=0.6, label="MAE")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=35, ha="right", fontsize=7)
    ax.set_title("RMSE / MAE (kWh)")
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    ax.bar(range(len(order)), d["R2"], color="#10b981")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=35, ha="right", fontsize=7)
    ax.set_title("R²")
    ax.set_ylim(0.98, 1.005)

    ax = axes[1, 1]
    d[["WAPE", "sMAPE"]].plot(kind="bar", ax=ax, color=["#f59e0b", "#8b5cf6"])
    ax.set_xticklabels(order, rotation=35, ha="right", fontsize=7)
    ax.set_title("WAPE / sMAPE (%)")
    ax.legend(fontsize=8)

    fig.suptitle("Comparaison étendue — 10 modèles (CV temporelle)", fontsize=13, y=1.01)
    fig.tight_layout()
    return save(fig, "chart_model_comparison_extended.png")


def chart_feature_importance() -> Path:
    fi_path = EDA / "feature_importance.csv"
    if not fi_path.exists():
        fi_path = ARTIFACTS / "feature_importance.csv"
    df = pd.read_csv(fi_path).head(12).sort_values("importance")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(df["feature"], df["importance"], color="#7c3aed")
    ax.set_xlabel("Importance (gain XGBoost)")
    ax.set_title("Top 12 features — consommation horaire")
    fig.tight_layout()
    return save(fig, "chart_feature_importance.png")


def chart_actual_vs_predicted() -> Path | None:
    model_path = ARTIFACTS / "xgboost_model.pkl"
    feat_path = DATA / "features_train.parquet"
    if not model_path.exists() or not feat_path.exists():
        return None
    import joblib
    model = joblib.load(model_path)
    df = pd.read_parquet(feat_path).sort_values("hour_ts").tail(500)
    y = df[TARGET := "reading_kwh"].values
    pred = np.maximum(model.predict(df[FEATURES := [
        "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
        "is_weekend", "is_holiday", "lag_1h", "lag_24h", "lag_168h",
        "rolling_mean_24h", "rolling_std_24h", "rolling_mean_168h", "rolling_std_168h",
        "air_temperature", "dew_temperature", "wind_speed", "cloud_coverage",
        "sea_level_pressure", "HDD", "CDD", "temp_x_hour", "square_feet",
    ]].values), 0)
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), gridspec_kw={"height_ratios": [2, 1]})
    axes[0].plot(y, label="Réel", color="#334155", lw=1.2)
    axes[0].plot(pred, label="Prédit XGBoost", color="#7c3aed", lw=1.2)
    mape = np.mean(np.abs((y - pred) / np.maximum(y, 1))) * 100
    axes[0].set_title(f"Réel vs Prédit — MAPE échantillon ≈ {mape:.1f} %")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    resid = pred - y
    axes[1].hist(resid, bins=40, color="#06b6d4", edgecolor="white", alpha=0.85)
    axes[1].axvline(0, color="#ef4444", linestyle="--")
    axes[1].set_xlabel("Résidu (kWh)")
    axes[1].set_title("Distribution des résidus")
    fig.tight_layout()
    return save(fig, "chart_actual_vs_predicted.png")


def chart_residuals_scatter() -> Path | None:
    model_path = ARTIFACTS / "xgboost_model.pkl"
    feat_path = DATA / "features_train.parquet"
    if not model_path.exists():
        return None
    import joblib
    model = joblib.load(model_path)
    df = pd.read_parquet(feat_path).sort_values("hour_ts").tail(2000)
    feats = [
        "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
        "is_weekend", "is_holiday", "lag_1h", "lag_24h", "lag_168h",
        "rolling_mean_24h", "rolling_std_24h", "rolling_mean_168h", "rolling_std_168h",
        "air_temperature", "dew_temperature", "wind_speed", "cloud_coverage",
        "sea_level_pressure", "HDD", "CDD", "temp_x_hour", "square_feet",
    ]
    y = df["reading_kwh"].values
    pred = np.maximum(model.predict(df[feats].values), 0)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.scatter(y, pred, alpha=0.25, s=8, color="#7c3aed")
    lim = max(y.max(), pred.max()) * 1.05
    ax.plot([0, lim], [0, lim], "r--", lw=1)
    ax.set_xlabel("Réel (kWh)")
    ax.set_ylabel("Prédit (kWh)")
    ax.set_title("Scatter Réel vs Prédit — XGBoost")
    fig.tight_layout()
    return save(fig, "chart_scatter_actual_predicted.png")


def _um6p_csv() -> Path:
    for p in (
        ROOT / "apps" / "iot-edge" / "data" / "um6p_hourly_timeline.csv",
        ROOT / "data" / "um6p_hourly_timeline.csv",
    ):
        if p.exists():
            return p
    raise FileNotFoundError("um6p_hourly_timeline.csv not found")


def chart_campus_load_week() -> Path:
    df = pd.read_csv(_um6p_csv(), parse_dates=["event_ts"])
    week = df[(df["event_ts"] >= "2024-11-11") & (df["event_ts"] < "2024-11-18")]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(week["event_ts"], week["campus_load_kw"], color="#7c3aed", lw=1.5)
    ax.fill_between(week["event_ts"], week["campus_load_kw"], alpha=0.12, color="#7c3aed")
    ax.set_ylabel("Charge campus (kW)")
    ax.set_title("UM6P Digital Twin — semaine 11–17 nov. 2024")
    ax.grid(True, alpha=0.3)
    fig.autofmt_xdate()
    fig.tight_layout()
    return save(fig, "chart_campus_load_week.png")


def chart_campus_load_monthly() -> Path:
    df = pd.read_csv(_um6p_csv())
    df["ym"] = df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2)
    monthly = df.groupby("ym")["campus_load_kw"].mean()
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(range(len(monthly)), monthly.values, color="#06b6d4", edgecolor="white")
    ax.set_xticks(range(len(monthly)))
    ax.set_xticklabels(monthly.index, rotation=45, ha="right")
    ax.set_ylabel("Charge moyenne (kW)")
    ax.set_title("Consommation campus moyenne par mois (2024–2025)")
    fig.tight_layout()
    return save(fig, "chart_campus_load_monthly.png")


def chart_hourly_profile() -> Path:
    df = pd.read_csv(_um6p_csv())
    hourly = df.groupby("hour")["campus_load_kw"].mean()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(hourly.index, hourly.values, "o-", color="#7c3aed", lw=2, markersize=5)
    ax.fill_between(hourly.index, hourly.values, alpha=0.15, color="#7c3aed")
    ax.set_xlabel("Heure de la journée")
    ax.set_ylabel("Charge moyenne (kW)")
    ax.set_title("Profil horaire moyen — campus UM6P")
    ax.set_xticks(range(0, 24, 2))
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return save(fig, "chart_hourly_profile_um6p.png")


def chart_weekday_weekend() -> Path:
    df = pd.read_csv(_um6p_csv())
    df["type_jour"] = np.where(df["hour"].between(8, 18), "Jour ouvré (8h–18h)", "Nuit / week-end")
    # use is_weekend if available
    if "day" in df.columns:
        dt = pd.to_datetime(df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2) + "-" + df["day"].astype(str).str.zfill(2))
        df["weekend"] = np.where(dt.dt.dayofweek >= 5, "Week-end", "Semaine")
        grp = df.groupby("weekend")["campus_load_kw"].mean()
    else:
        grp = df.groupby("type_jour")["campus_load_kw"].mean()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(grp.index.astype(str), grp.values, color=["#7c3aed", "#06b6d4"][: len(grp)])
    ax.set_ylabel("Charge moyenne (kW)")
    ax.set_title("Charge campus — semaine vs week-end")
    fig.tight_layout()
    return save(fig, "chart_weekday_weekend_um6p.png")


def chart_data_volumetry() -> Path:
    fig, ax = plt.subplots(figsize=(8, 4))
    labels = ["Heures", "Relevés (×1000)", "Salles", "Bâtiments"]
    values = [17.544, 385.968, 22, 3]
    colors = ["#7c3aed", "#06b6d4", "#10b981", "#f59e0b"]
    bars = ax.bar(labels, [17.544, 385.968 / 1000, 22, 3], color=colors)
    ax.set_title("Dataset UM6P — volumétrie clé (2024–2025)")
    ax.set_ylabel("Valeur (relevés en milliers)")
    for b, v, lbl in zip(bars, values, labels):
        txt = f"{v:,.0f}" if lbl != "Relevés (×1000)" else "386k"
        if lbl == "Heures":
            txt = "17 544"
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, txt, ha="center", fontsize=9)
    fig.tight_layout()
    return save(fig, "chart_data_volumetry.png")


def chart_objectives_kpi() -> Path:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.axis("off")
    kpis = [
        ("MAPE < 10 %", "Atteint\n(7,5–8 %)", "#10b981"),
        ("Latence ingestion", "< 5 min\n(Kafka/MQTT)", "#06b6d4"),
        ("Dataset UM6P", "385 968 relevés\n17 544 h", "#7c3aed"),
        ("Modèles évalués", "10 algorithmes\nCV temporelle", "#f59e0b"),
        ("Stack Docker", "7 services\nopérationnels", "#64748b"),
    ]
    for i, (title, val, color) in enumerate(kpis):
        x = 0.02 + i * 0.19
        rect = plt.Rectangle((x, 0.2), 0.17, 0.65, facecolor=color, alpha=0.15, edgecolor=color, lw=2)
        ax.add_patch(rect)
        ax.text(x + 0.085, 0.72, title, ha="center", va="center", fontsize=10, fontweight="bold")
        ax.text(x + 0.085, 0.45, val, ha="center", va="center", fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title("Objectifs du projet — état d'avancement", fontsize=13, pad=20)
    fig.tight_layout()
    return save(fig, "chart_objectives_kpi.png")


def chart_pipeline_detailed() -> Path:
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 2.5)
    ax.axis("off")
    stages = [
        (0.1, "Sources\nASHRAE · MQTT\nOpen-Meteo", "#dbeafe"),
        (2.0, "Ingestion\nEMQX · Kafka\nSpark", "#e0e7ff"),
        (4.0, "Medallion\nBronze\nSilver · Gold", "#ede9fe"),
        (6.2, "Features\n24 vars\nlags · météo", "#fae8ff"),
        (8.2, "ML\n10 modèles\nMLflow · API", "#fce7f3"),
        (10.2, "Serving\nGrafana\nHorizonX", "#cffafe"),
    ]
    for x, label, color in stages:
        rect = plt.Rectangle((x, 0.6), 1.6, 1.3, facecolor=color, edgecolor="#475569", lw=1.2)
        ax.add_patch(rect)
        ax.text(x + 0.8, 1.25, label, ha="center", va="center", fontsize=8, fontweight="bold")
    for i in range(len(stages) - 1):
        ax.annotate("", xy=(stages[i + 1][0], 1.25), xytext=(stages[i][0] + 1.6, 1.25),
                    arrowprops=dict(arrowstyle="->", color="#64748b", lw=1.5))
    ax.set_title("Pipeline Smart Campus — de la source au dashboard décisionnel", fontsize=12, pad=12)
    fig.tight_layout()
    return save(fig, "chart_pipeline_detailed.png")


def chart_architecture_pipeline() -> Path:
    return chart_pipeline_detailed()


def copy_outputs(paths: list[Path]) -> None:
    for dest_dir in (
        ROOT / "deliverables" / "presentation",
        ROOT / "platform" / "presentation" / "figures",
    ):
        dest_dir.mkdir(parents=True, exist_ok=True)
        for p in paths:
            (dest_dir / p.name).write_bytes(p.read_bytes())


def main_um6p() -> int:
    df = load_um6p_metrics()
    paths = [
        chart_um6p_wape_comparison(df),
        chart_um6p_model_comparison_extended(df),
    ]
    copy_outputs(paths)
    for p in paths:
        print(f"OK  {p.name}")
    print(f"[done] {len(paths)} UM6P charts (canonical train_um6p_forecast metrics)")
    return 0


def main() -> int:
    df = load_metrics()
    paths = [
        chart_model_comparison_mape(df),
        chart_model_comparison_extended(df),
        chart_metrics_heatmap(df),
        chart_rmse_mae(df),
        chart_r2_models(df),
        chart_wape_smape(df),
        chart_train_infer(df),
        chart_feature_importance(),
        chart_campus_load_week(),
        chart_campus_load_monthly(),
        chart_hourly_profile(),
        chart_weekday_weekend(),
        chart_data_volumetry(),
        chart_objectives_kpi(),
        chart_pipeline_detailed(),
    ]
    for fn in (chart_actual_vs_predicted, chart_residuals_scatter):
        p = fn()
        if p:
            paths.append(p)

    copy_outputs(paths)
    manifest = FIG / "charts_manifest.json"
    manifest.write_text(json.dumps([p.name for p in paths], indent=2), encoding="utf-8")
    for p in paths:
        print(f"OK  {p.name}")
    print(f"[done] {len(paths)} charts")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate ML charts for CAMPUS Ω deliverables")
    parser.add_argument(
        "--um6p",
        action="store_true",
        help="Generate canonical 8-model UM6P charts from um6p_model_comparison.csv",
    )
    args = parser.parse_args()
    raise SystemExit(main_um6p() if args.um6p else main())
