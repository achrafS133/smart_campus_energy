"""Generate correlation matrix figure for Ch3 §3.3 (gold features, operational window)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[2]
GOLD_PARQUET = (
    ROOT / "apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet"
)
OUT_DIR = ROOT / "latex_report/figures/ch2_ch3"
OUT_FILE = OUT_DIR / "correlation_matrix_gold.png"

# Subset aligned with Um6pFeatures contract (readable labels for report)
FEATURES = [
    ("campus_load_kw", "Charge campus"),
    ("load_lag_1h", "Lag 1 h"),
    ("load_lag_24h", "Lag 24 h"),
    ("load_lag_168h", "Lag 168 h"),
    ("rolling_mean_24h", "Moy. gliss. 24 h"),
    ("temperature_c", "Température"),
    ("relative_humidity_pct", "Humidité"),
    ("temp_x_humidity", "Temp. × humidité"),
    ("HDD", "HDD"),
    ("CDD", "CDD"),
    ("hour_sin", "Heure (sin)"),
    ("hour_cos", "Heure (cos)"),
    ("doy_sin", "Jour année (sin)"),
    ("is_weekend", "Week-end"),
    ("is_break", "Pause"),
]


def main() -> None:
    if not GOLD_PARQUET.exists():
        raise FileNotFoundError(f"Gold parquet not found: {GOLD_PARQUET}")

    df = pd.read_parquet(GOLD_PARQUET)
    cols = [c for c, _ in FEATURES if c in df.columns]
    labels = dict(FEATURES)

    corr = df[cols].corr(numeric_only=True)
    corr.index = [labels.get(c, c) for c in corr.index]
    corr.columns = [labels.get(c, c) for c in corr.columns]

    sns.set_theme(style="white", font_scale=0.95)
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.4,
        cbar_kws={"shrink": 0.75, "label": "Pearson r"},
        annot_kws={"size": 7},
        ax=ax,
    )
    ax.set_title(
        "Matrice de corrélation — features Gold (fenêtre opérationnelle, post-filtre outage)",
        fontsize=12,
        pad=12,
    )
    plt.xticks(rotation=45, ha="right")
    plt.yticks(rotation=0)
    plt.tight_layout()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FILE, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {OUT_FILE} ({len(cols)} features, {len(df):,} rows)")


if __name__ == "__main__":
    main()
