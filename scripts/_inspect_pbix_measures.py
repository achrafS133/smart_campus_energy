#!/usr/bin/env python3
"""Inspect campus_energy_v2.pbix for existing DAX measures (via pbix-mcp)."""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PBIX = REPO / "campus_energy_v2.pbix"

LAYOUT_REQUIRED = {
    "Executive": [
        "WAPE Production",
        "Charge Actuelle kW",
        "Anomalies Count",
        "PSI Max Global",
        "RMSE Production",
        "R2 Production",
    ],
    "MLOps": [
        "Runs MLflow",
        "Meilleur WAPE Entraînement",
        "Meilleur Modèle Nom",
        "Charge Moyenne kW",
    ],
    "Drift": [
        "PSI Max Global",
        "Drift Statut Global",
        "Drift Fenêtre",
        "Features Drift Significant",
    ],
    "IoT": [
        "Anomalies Count",
        "Anomaly Rate Pct",
        "Prédictions Total",
        "Anomaly Checks Total",
        "Latence Anomalie Moy ms",
        "Mean Load Normal",
        "Mean Load Anomaly",
    ],
}


def list_measures_pbix_mcp(pbix_path: Path) -> list[str]:
    from pbix_mcp.formats.model_reader import ModelReader

    reader = ModelReader(str(pbix_path))
    return sorted(m["Name"] for m in reader.dax_measures if m.get("Name"))


def layout_measure_refs(pbix_path: Path) -> list[str]:
    with zipfile.ZipFile(pbix_path, "r") as z:
        layout = json.loads(z.read("Report/Layout"))
    text = json.dumps(layout, ensure_ascii=False)
    refs = set()
    for sel in re.finditer(r'"Property":\s*"([^"]+)"', text):
        prop = sel.group(1)
        if " " in prop or prop.endswith("Production") or prop.endswith("kW"):
            refs.add(prop)
    for m in re.finditer(r"KPIs\.([^\"\\]+)", text):
        refs.add(m.group(1))
    return sorted(refs)


def main() -> int:
    if not PBIX.exists():
        print(f"ERROR: {PBIX} not found", file=sys.stderr)
        return 1

    try:
        measures = list_measures_pbix_mcp(PBIX)
    except ImportError:
        print("Install pbix-mcp: pip install pbix-mcp", file=sys.stderr)
        return 1

    print(f"PBIX: {PBIX.name} ({PBIX.stat().st_size:,} bytes)")
    print(f"Measures in model: {len(measures)}")
    for m in measures:
        print(f"  - {m}")

    all_required = sorted({m for refs in LAYOUT_REQUIRED.values() for m in refs})
    missing = [m for m in all_required if m not in measures]
    print(f"\nLayout-required measures missing: {len(missing)}")
    for m in missing:
        print(f"  !! {m}")

    if not missing:
        print("\nOK — all card measures present for Executive, MLOps, Drift, IoT.")
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
