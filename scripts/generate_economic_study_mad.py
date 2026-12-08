#!/usr/bin/env python3
"""Generate MAD economic study from UM6P digital twin timeline."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "deliverables" / "reports"
TARIFF_MAD = 1.10  # ONEE BT reference (MAD/kWh) — document in report
SAVINGS_PCT = 8.0  # project optimization target
PROD_F1_MIN = 0.75
STAGING_F1_MIN = 0.35


def load_timeline() -> list[dict[str, str]]:
    for path in (
        ROOT / "data" / "um6p_hourly_timeline.csv",
        ROOT / "apps" / "iot-edge" / "data" / "um6p_hourly_timeline.csv",
    ):
        if path.exists():
            with path.open(encoding="utf-8", errors="replace") as fh:
                return list(csv.DictReader(fh))
    return []


def fval(row: dict[str, str], key: str) -> float:
    try:
        return float(row.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


def load_anomaly_metrics() -> dict:
    path = ROOT / "apps" / "iot-edge" / "metrics" / "anomaly_metrics.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def main() -> int:
    rows = load_timeline()
    if not rows:
        print("ERROR: um6p_hourly_timeline.csv not found")
        return 1

    total_kwh = sum(fval(r, "campus_load_kw") for r in rows)
    hours = len(rows)
    years = hours / (24 * 365) if hours else 1
    annual_kwh = total_kwh / years if years else 0

    last168 = rows[-168:] if len(rows) >= 168 else rows
    kwh_7d = sum(fval(r, "campus_load_kw") for r in last168)
    monthly_kwh = (kwh_7d / 7) * 30

    annual_cost = annual_kwh * TARIFF_MAD
    monthly_cost = monthly_kwh * TARIFF_MAD
    savings_annual_mad = annual_cost * SAVINGS_PCT / 100
    savings_monthly_mad = monthly_cost * SAVINGS_PCT / 100

    anomaly = load_anomaly_metrics()
    f1 = float(anomaly.get("f1_score", 0))

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "campus": "UM6P Benguerir (jumeau numerique, 22 salles)",
        "tariff_mad_per_kwh": TARIFF_MAD,
        "tariff_source": "ONEE BT industriel/tertiaire — valeur de reference documentaire",
        "optimization_savings_pct": SAVINGS_PCT,
        "energy": {
            "timeline_hours": hours,
            "total_kwh": round(total_kwh, 0),
            "annual_kwh_est": round(annual_kwh, 0),
            "monthly_kwh_est": round(monthly_kwh, 0),
        },
        "budget_mad": {
            "annual_cost": round(annual_cost, 0),
            "monthly_cost": round(monthly_cost, 0),
            "daily_cost_7d_avg": round((kwh_7d / 7) * TARIFF_MAD, 2),
        },
        "savings_mad": {
            "annual": round(savings_annual_mad, 0),
            "monthly": round(savings_monthly_mad, 0),
            "scenario": f"Pilotage intelligent + regles Gold ({SAVINGS_PCT} % — objectif projet)",
        },
        "anomaly_gate": {
            "f1_score": round(f1, 4),
            "passes_staging": f1 >= STAGING_F1_MIN,
            "passes_production": f1 >= PROD_F1_MIN,
            "staging_threshold": STAGING_F1_MIN,
            "production_threshold": PROD_F1_MIN,
            "status": "staging ONNX export" if f1 >= STAGING_F1_MIN and f1 < PROD_F1_MIN else (
                "production ready" if f1 >= PROD_F1_MIN else "below staging"
            ),
        },
        "disclaimer": (
            "Estimation basee sur le jumeau ASHRAE + meteo Benguerir. "
            "Non substitut a un audit ONEE / compteurs reels."
        ),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUT_DIR / "economic_study_mad.json"
    md_path = OUT_DIR / "economic_study_mad.md"
    tex_path = OUT_DIR / "economic_study_mad_snippet.tex"

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md = f"""# Etude economique — Campus UM6P Benguerir (MAD)

**Genere :** {payload["generated_at"]}  
**Source :** jumeau numerique (`um6p_hourly_timeline.csv`, {hours:,} h)

> {payload["disclaimer"]}

## Hypotheses

| Parametre | Valeur |
|-----------|--------|
| Tarif reference | {TARIFF_MAD} MAD/kWh |
| Cible optimisation | {SAVINGS_PCT} % (regles Gold / HVAC) |
| Salles modelees | 22 (GU + Science + Engineering) |

## Budget energie estime

| Periode | kWh | Cout (MAD) |
|---------|-----|------------|
| Annuel (extrapole) | {payload["energy"]["annual_kwh_est"]:,.0f} | {payload["budget_mad"]["annual_cost"]:,.0f} |
| Mensuel (moy. 7j) | {payload["energy"]["monthly_kwh_est"]:,.0f} | {payload["budget_mad"]["monthly_cost"]:,.0f} |
| Journalier (moy. 7j) | — | {payload["budget_mad"]["daily_cost_7d_avg"]:,.2f} |

## Economies potentielles (scenario {SAVINGS_PCT} %)

| Periode | Economie (MAD) |
|---------|----------------|
| Mensuelle | {payload["savings_mad"]["monthly"]:,.0f} |
| Annuelle | {payload["savings_mad"]["annual"]:,.0f} |

## Gate detecteur d'anomalies

| Metrique | Valeur | Seuil staging | Seuil production |
|----------|--------|---------------|------------------|
| F1 | {f1:.1%} | {STAGING_F1_MIN:.0%} | {PROD_F1_MIN:.0%} |
| Statut | **{payload["anomaly_gate"]["status"]}** | | |

## Integration memoire

Copier le snippet LaTeX : `deliverables/reports/economic_study_mad_snippet.tex`
"""
    md_path.write_text(md, encoding="utf-8")

    tex = f"""% Snippet — coller dans chapitre Analytics ou Conclusion
\\subsection{{Estimation economique (MAD)}}
\\label{{sec:economic_mad}}

Sur la base du jumeau numerique UM6P ({hours:,}~heures, 22~salles) et d'un tarif
de reference de {TARIFF_MAD:.2f}~MAD/kWh, la consommation annuelle extrapolee
s'eleve a environ {payload["energy"]["annual_kwh_est"]:,.0f}~kWh, soit
{payload["budget_mad"]["annual_cost"]:,.0f}~MAD. Un scenario d'optimisation de
{SAVINGS_PCT}\\,\\% (pilotage HVAC et regles Gold) represente une economie potentielle
de {payload["savings_mad"]["annual"]:,.0f}~MAD/an ({payload["savings_mad"]["monthly"]:,.0f}~MAD/mois).
Ces chiffres restent indicatifs en l'absence de compteurs reels campus.

\\noindent\\textbf{{Detecteur d'anomalies.}}
Le modele Isolation Forest atteint un F1 de {f1:.1%} (staging $\\geq$ {STAGING_F1_MIN:.0%},
production $\\geq$ {PROD_F1_MIN:.0%}) : export ONNX en staging, gate production non atteint.
"""
    tex_path.write_text(tex, encoding="utf-8")

    print(f"Wrote {json_path.relative_to(ROOT)}")
    print(f"Wrote {md_path.relative_to(ROOT)}")
    print(f"Wrote {tex_path.relative_to(ROOT)}")
    print(f"Annual budget: {payload['budget_mad']['annual_cost']:,.0f} MAD")
    print(f"Annual savings ({SAVINGS_PCT}%): {payload['savings_mad']['annual']:,.0f} MAD")
    print(f"Anomaly F1: {f1:.1%} -> {payload['anomaly_gate']['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
