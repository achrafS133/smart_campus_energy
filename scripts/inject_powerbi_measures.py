#!/usr/bin/env python3
"""
Inject missing DAX measures into campus_energy_v2.pbix using pbix-mcp.

Requires: pip install pbix-mcp  (already used by this repo for model inspection)

Usage:
    python scripts/inject_powerbi_measures.py
    python scripts/inject_powerbi_measures.py --dry-run
    python scripts/inject_powerbi_measures.py --output campus_energy_v2.pbix
"""
from __future__ import annotations

import argparse
import datetime
import shutil
import sqlite3
import sys
import uuid
import zipfile
from pathlib import Path

from pbix_repack import repack_pbix, validate_pbix_zip

REPO = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = REPO / "campus_energy_v2.pbix"
TABLE = "KPIs"

# Measures required by Report/Layout cards (plus dependencies).
MEASURES_TO_ADD: list[dict] = [
    {
        "name": "Drift Statut Global",
        "expression": (
            'MAX(FILTER(drift_features, ISBLANK(drift_features[feature]) || drift_features[feature] = ""), '
            "drift_features[overall_status])"
        ),
        "format": "",
    },
    {
        "name": "Drift Fenêtre",
        "expression": (
            "MAX(FILTER(drift_features, NOT ISBLANK(drift_features[window])), drift_features[window])"
        ),
        "format": "0",
    },
    {
        "name": "Features Drift Significant",
        "expression": (
            'COUNTROWS(FILTER(drift_features, NOT ISBLANK(drift_features[feature]) && drift_features[feature] <> "" '
            '&& drift_features[status] = "significant"))'
        ),
        "format": "0",
    },
    {
        "name": "Anomaly Rate",
        "expression": (
            'CALCULATE(MAX(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "anomaly_rate")'
        ),
        "format": "0.0000",
    },
    {
        "name": "Anomaly Rate Pct",
        "expression": "[Anomaly Rate] * 100",
        "format": "0.00\\ %;-0.00\\ %;0.00\\ %",
    },
    {
        "name": "Mean Load Normal",
        "expression": (
            'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
            'mlflow_run_metrics[metric_key] = "mean_load_normal")'
        ),
        "format": "#,0.0",
    },
    {
        "name": "Mean Load Anomaly",
        "expression": (
            'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
            'mlflow_run_metrics[metric_key] = "mean_load_anomaly")'
        ),
        "format": "#,0.0",
    },
    {
        "name": "Runs MLflow",
        "expression": "DISTINCTCOUNT(mlflow_runs[run_id])",
        "format": "0",
    },
    {
        "name": "Meilleur WAPE Entraînement",
        "expression": (
            'CALCULATE(MIN(mlflow_run_metrics[metric_value]), mlflow_run_metrics[metric_key] = "WAPE_pct")'
        ),
        "format": "0.00\\ %;-0.00\\ %;0.00\\ %",
    },
    {
        "name": "Meilleur Modèle WAPE",
        "expression": "CALCULATE(MIN(um6p_model_comparison[WAPE_%]))",
        "format": "0.00\\ %;-0.00\\ %;0.00\\ %",
    },
    {
        "name": "Meilleur Modèle Nom",
        "expression": (
            "CALCULATE(MIN(um6p_model_comparison[model]), um6p_model_comparison[WAPE_%] = [Meilleur Modèle WAPE])"
        ),
        "format": "",
    },
    {
        "name": "Charge Moyenne kW",
        "expression": "AVERAGE(um6p_gold_sample[campus_load_kw])",
        "format": "#,0.0",
    },
    {
        "name": "Prédictions Total",
        "expression": (
            'CALCULATE(MAX(api_prometheus_metrics[value]), '
            'api_prometheus_metrics[metric_name] = "predictions_total")'
        ),
        "format": "0",
    },
    {
        "name": "Anomaly Checks Total",
        "expression": (
            'CALCULATE(MAX(api_prometheus_metrics[value]), '
            'api_prometheus_metrics[metric_name] = "anomaly_checks_total")'
        ),
        "format": "0",
    },
    {
        "name": "Latence Anomalie Moy ms",
        "expression": (
            'VAR _sum = CALCULATE(MAX(api_prometheus_metrics[value]), '
            'api_prometheus_metrics[metric_name] = "anomaly_latency_seconds_sum") '
            'VAR _count = CALCULATE(MAX(api_prometheus_metrics[value]), '
            'api_prometheus_metrics[metric_name] = "anomaly_latency_seconds_count") '
            "RETURN DIVIDE(_sum, _count, 0) * 1000"
        ),
        "format": "#,0.0",
    },
]


def _require_pbix_mcp():
    try:
        from pbix_mcp.builder import infer_measure_data_type, normalize_measure_data_type
        from pbix_mcp.formats.abf_rebuild import rebuild_abf_with_modified_sqlite
        from pbix_mcp.formats.datamodel_roundtrip import compress_datamodel, decompress_datamodel
        from pbix_mcp.formats.model_reader import ModelReader
    except ImportError as exc:
        print("ERROR: pbix-mcp not installed. Run: pip install pbix-mcp", file=sys.stderr)
        raise SystemExit(1) from exc
    return (
        ModelReader,
        infer_measure_data_type,
        normalize_measure_data_type,
        rebuild_abf_with_modified_sqlite,
        compress_datamodel,
        decompress_datamodel,
    )


def list_existing(pbix_path: Path) -> list[str]:
    ModelReader, *_ = _require_pbix_mcp()
    reader = ModelReader(str(pbix_path))
    return [m["Name"] for m in reader.dax_measures if m.get("Name")]


def _add_measures_modifier(
    conn: sqlite3.Connection,
    table_name: str,
    to_add: list[dict],
    infer_dt,
    normalize_dt,
) -> list[str]:
    added: list[str] = []
    c = conn.cursor()
    c.execute("SELECT ID FROM [Table] WHERE Name = ?", (table_name,))
    row = c.fetchone()
    if not row:
        raise ValueError(f"Table '{table_name}' not found in model")
    table_id = row[0]

    for spec in to_add:
        name = spec["name"]
        c.execute("SELECT ID FROM Measure WHERE Name = ?", (name,))
        if c.fetchone():
            continue

        expression = spec["expression"]
        fmt = spec.get("format") or None
        resolved_dt = normalize_dt("") or infer_dt(expression)

        maxid_row = c.execute("SELECT Value FROM DBPROPERTIES WHERE Name = 'MAXID'").fetchone()
        new_id = int(maxid_row[0]) + 1 if maxid_row else 1

        epoch = datetime.datetime(1601, 1, 1)
        filetime = int((datetime.datetime.utcnow() - epoch).total_seconds() * 10_000_000)
        lineage_tag = str(uuid.uuid4())

        c.execute(
            """INSERT INTO Measure (ID, TableID, Name, Description, DataType,
                Expression, FormatString, IsHidden, State, ModifiedTime,
                StructureModifiedTime, KPIID, IsSimpleMeasure, ErrorMessage,
                DisplayFolder, DetailRowsDefinitionID, DataCategory,
                FormatStringDefinitionID, LineageTag, SourceLineageTag)
            VALUES (?, ?, ?, NULL, ?, ?, ?, 0, 1, ?, ?, 0, 0, NULL,
                NULL, 0, NULL, 0, ?, NULL)""",
            (new_id, table_id, name, resolved_dt, expression, fmt, filetime, filetime, lineage_tag),
        )
        c.execute("UPDATE DBPROPERTIES SET Value = ? WHERE Name = 'MAXID'", (str(new_id),))
        added.append(name)
    conn.commit()
    return added


def inject_measures(pbix_in: Path, pbix_out: Path, dry_run: bool = False) -> tuple[list[str], list[str]]:
    (
        ModelReader,
        infer_dt,
        normalize_dt,
        rebuild_abf_with_modified_sqlite,
        compress_datamodel,
        decompress_datamodel,
    ) = _require_pbix_mcp()

    existing = set(list_existing(pbix_in))
    pending = [m for m in MEASURES_TO_ADD if m["name"] not in existing]
    skipped = [m["name"] for m in MEASURES_TO_ADD if m["name"] in existing]

    print(f"Existing measures ({len(existing)}): {sorted(existing)}")
    print(f"To add ({len(pending)}): {[m['name'] for m in pending]}")
    if skipped:
        print(f"Already present ({len(skipped)}): {skipped}")

    if dry_run or not pending:
        return [m["name"] for m in pending], skipped

    with zipfile.ZipFile(pbix_in, "r") as zin:
        dm_bytes = zin.read("DataModel")
    abf = decompress_datamodel(dm_bytes)

    def modifier(conn: sqlite3.Connection) -> None:
        _add_measures_modifier(conn, TABLE, pending, infer_dt, normalize_dt)

    new_abf = rebuild_abf_with_modified_sqlite(abf, modifier)
    new_dm = compress_datamodel(new_abf)
    repack_pbix(pbix_in, pbix_out, {"DataModel": new_dm})

    zip_warnings = validate_pbix_zip(pbix_out)
    if zip_warnings:
        print("WARNING: ZIP structure issues after inject:")
        for w in zip_warnings:
            print(f"  - {w}")

    verify = set(list_existing(pbix_out))
    added = sorted(set(m["name"] for m in pending) & verify)
    print(f"Injected {len(added)} measures into {pbix_out.name}")
    return added, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description="Inject missing KPI measures into campus_energy_v2.pbix")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=None, help="Default: overwrite input after backup")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"ERROR: {args.input} not found", file=sys.stderr)
        return 1

    output = args.output or args.input
    if not args.dry_run and output == args.input:
        backup = args.input.with_suffix(".pbix.pre-measures-backup")
        shutil.copy2(args.input, backup)
        print(f"Backup: {backup}")

    added, skipped = inject_measures(args.input, output if not args.dry_run else args.input, dry_run=args.dry_run)
    if args.dry_run:
        print("Dry run — no file written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
