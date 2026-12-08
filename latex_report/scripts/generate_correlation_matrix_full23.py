"""Full 23-feature correlation matrix (Gold, operational window) — jury supplement."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[2]
ML_API = ROOT / "apps" / "ml-api"
sys.path.insert(0, str(ML_API / "pipeline_2_ai" / "features"))

from feature_contract import TARGET, UM6P_FORECAST_FEATURES  # noqa: E402

GOLD_PARQUET = ML_API / "pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet"
OUT_PNG = ROOT / "latex_report/figures/ch2_ch3/correlation_matrix_gold_full23.png"
OUT_CSV = ROOT / "deliverables/presentation/correlation_matrix_full23.csv"
OUT_MD = ROOT / "deliverables/presentation/correlation_vs_charge_full23.md"

# campus_load_kw first, then the 23 forecast features (contract order)
MATRIX_COLUMNS: tuple[str, ...] = (TARGET,) + UM6P_FORECAST_FEATURES

FRENCH_LABELS: dict[str, str] = {
    "campus_load_kw": "Charge campus",
    "hour_sin": "Heure (sin)",
    "hour_cos": "Heure (cos)",
    "dow_sin": "Jour sem. (sin)",
    "dow_cos": "Jour sem. (cos)",
    "month_sin": "Mois (sin)",
    "month_cos": "Mois (cos)",
    "doy_sin": "Jour année (sin)",
    "doy_cos": "Jour année (cos)",
    "is_weekend": "Week-end",
    "is_break": "Pause",
    "load_lag_1h": "Lag 1 h",
    "load_lag_24h": "Lag 24 h",
    "load_lag_168h": "Lag 168 h",
    "rolling_mean_24h": "Moy. gliss. 24 h",
    "rolling_std_24h": "Écart-type 24 h",
    "rolling_mean_168h": "Moy. gliss. 168 h",
    "temperature_c": "Température",
    "relative_humidity_pct": "Humidité",
    "temp_x_hour": "Temp. × heure",
    "HDD": "HDD (chauffage)",
    "CDD": "CDD (clim.)",
    "temp_x_humidity": "Temp. × humidité",
    "wind_speed": "Vitesse vent",
}


def _interpret(feature: str, r: float) -> str:
    """One-line French interpretation of Pearson r with campus_load_kw."""
    label = FRENCH_LABELS.get(feature, feature)
    abs_r = abs(r)
    if feature == TARGET:
        return "Variable cible (autocorrélation = 1)."
    if abs_r >= 0.85:
        strength = "Très forte"
    elif abs_r >= 0.60:
        strength = "Forte"
    elif abs_r >= 0.35:
        strength = "Modérée"
    elif abs_r >= 0.15:
        strength = "Faible"
    else:
        strength = "Négligeable"

    hints: dict[str, str] = {
        "hour_sin": "cycle horaire",
        "hour_cos": "cycle horaire",
        "dow_sin": "cycle hebdomadaire",
        "dow_cos": "cycle hebdomadaire",
        "month_sin": "saisonnalité mensuelle",
        "month_cos": "saisonnalité mensuelle",
        "doy_sin": "saisonnalité annuelle",
        "doy_cos": "saisonnalité annuelle",
        "is_weekend": "activité réduite le week-end",
        "is_break": "vacances / pause académique",
        "load_lag_1h": "inertie immédiate de la charge",
        "load_lag_24h": "profil journalier récurrent",
        "load_lag_168h": "profil hebdomadaire récurrent",
        "rolling_mean_24h": "niveau moyen récent",
        "rolling_std_24h": "variabilité intra-journalière",
        "rolling_mean_168h": "niveau moyen hebdomadaire",
        "temperature_c": "effet météo sur la consommation",
        "relative_humidity_pct": "confort thermique / climatisation",
        "temp_x_hour": "interaction température × moment de la journée",
        "HDD": "besoins de chauffage (froid)",
        "CDD": "besoins de climatisation (chaleur)",
        "temp_x_humidity": "interaction température × humidité",
        "wind_speed": "refroidissement éolien / ventilation",
    }
    hint = hints.get(feature, "relation avec la charge")
    sign = "positive" if r > 0 else "négative" if r < 0 else "nulle"
    if sign == "nulle":
        return f"{strength} corrélation nulle — peu d'effet direct sur la charge."
    return f"{strength} corrélation {sign} — {hint}."


def _write_md(
    *,
    r_with_target: pd.Series,
    missing: list[str],
    n_rows: int,
) -> None:
    lines = [
        "# Corrélation des features avec la charge campus (Gold, 23 features)",
        "",
        f"Source : `{GOLD_PARQUET.relative_to(ROOT)}` · {n_rows:,} lignes · fenêtre opérationnelle post-filtre outage.",
        "",
    ]
    if missing:
        lines.extend(
            [
                "> **Attention** : colonnes absentes du parquet Gold : "
                + ", ".join(f"`{c}`" for c in missing),
                "",
            ]
        )
    else:
        lines.append("Toutes les 23 features du contrat `UM6P_FORECAST_FEATURES` sont présentes.")
        lines.append("")

    lines.extend(
        [
            "| Feature | Label FR | r (Pearson) | Interprétation |",
            "|---------|----------|-------------|----------------|",
        ]
    )
    for feat in UM6P_FORECAST_FEATURES:
        r = r_with_target.get(feat, float("nan"))
        lines.append(
            f"| `{feat}` | {FRENCH_LABELS[feat]} | {r:+.3f} | {_interpret(feat, r)} |"
        )

    lines.extend(
        [
            "",
            "## Top corrélations avec `campus_load_kw`",
            "",
            "### Top 5 positives",
            "",
        ]
    )
    top_pos = r_with_target.dropna().sort_values(ascending=False).head(5)
    for feat, r in top_pos.items():
        lines.append(f"- **{FRENCH_LABELS.get(feat, feat)}** (`{feat}`) : r = {r:+.3f}")

    lines.extend(["", "### Top 5 négatives", ""])
    top_neg = r_with_target.dropna().sort_values(ascending=True).head(5)
    for feat, r in top_neg.items():
        lines.append(f"- **{FRENCH_LABELS.get(feat, feat)}** (`{feat}`) : r = {r:+.3f}")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    if not GOLD_PARQUET.exists():
        raise FileNotFoundError(f"Gold parquet not found: {GOLD_PARQUET}")

    df = pd.read_parquet(GOLD_PARQUET)
    missing = [c for c in MATRIX_COLUMNS if c not in df.columns]
    present = [c for c in MATRIX_COLUMNS if c in df.columns]

    corr = df[present].corr(numeric_only=True)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    corr.to_csv(OUT_CSV, float_format="%.6f")

    r_with_target = corr[TARGET].drop(TARGET)

    _write_md(r_with_target=r_with_target, missing=missing, n_rows=len(df))

    corr_labeled = corr.copy()
    corr_labeled.index = [FRENCH_LABELS.get(c, c) for c in corr_labeled.index]
    corr_labeled.columns = [FRENCH_LABELS.get(c, c) for c in corr_labeled.columns]

    sns.set_theme(style="white", font_scale=0.85)
    fig, ax = plt.subplots(figsize=(16, 14))
    sns.heatmap(
        corr_labeled,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.25,
        cbar_kws={"shrink": 0.6, "label": "Pearson r"},
        annot_kws={"size": 6},
        ax=ax,
    )
    ax.set_title(
        "Matrice de corrélation complète — 23 features Um6pFeatures + charge campus\n"
        "(Gold, fenêtre opérationnelle, post-filtre outage)",
        fontsize=13,
        pad=14,
    )
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print(f"Saved PNG  : {OUT_PNG} ({len(present)}×{len(present)}, {len(df):,} rows)")
    print(f"Saved CSV  : {OUT_CSV}")
    print(f"Saved MD   : {OUT_MD}")
    if missing:
        print(f"Missing cols: {missing}")
    else:
        print("All 23 forecast features present in Gold parquet.")


if __name__ == "__main__":
    main()
