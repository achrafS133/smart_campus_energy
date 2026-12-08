#!/usr/bin/env python3
"""
build_mlops_page.py — Generate the CAMPUS Omega "MLOps" report page programmatically.

SAFETY CONTRACT
---------------
This script NEVER reads, writes, opens or repacks a .pbix file.

It only writes plain-text files inside the native PBIP project:
    powerbi/campus_energy/campus_energy.Report/definition/...   (PBIR JSON)
    powerbi/campus_energy/campus_energy.SemanticModel/definition/...  (TMDL)

Power BI Desktop compiles that folder itself. The .pbix deliverable is produced
by Desktop via File -> Save As. That is what makes this approach safe, unlike
build_powerbi_report.py / inject_powerbi_measures.py / pbix_repack.py, which
rewrite the signed DataModel binary and corrupt the file.

See: docs/powerbi-pbip-programmatic.md

Usage
-----
    python scripts/build_mlops_page.py            # apply
    python scripts/build_mlops_page.py --check    # report state, write nothing
    python scripts/build_mlops_page.py --no-background   # skip canvas image
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO / "powerbi" / "campus_energy"
REPORT = PROJECT / "campus_energy.Report"
MODEL = PROJECT / "campus_energy.SemanticModel"
DEFN = REPORT / "definition"
PAGES = DEFN / "pages"
RESOURCES = REPORT / "StaticResources" / "RegisteredResources"
TABLES = MODEL / "definition" / "tables"

MLOPS_PAGE_ID = "1a2b3c4d5e6f708192a3"
PAGE_DIR = PAGES / MLOPS_PAGE_ID

LIGHT_THEME_SRC = REPO / "docs" / "powerbi-theme-campus-omega.json"
LIGHT_THEME_NAME = "CampusOmegaLight-a1c93f.json"
BG_SRC = REPO / "docs" / "powerbi-assets" / "bg-mlops.png"
BG_NAME = "bg-mlops.png"

VC_SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/"
    "definition/visualContainer/2.9.0/schema.json"
)
PAGE_SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/"
    "definition/page/1.0.0/schema.json"
)

NAVY = "#003366"
TEAL = "#0096A0"
CYAN = "#40B4C8"
BORDER = "#D6DEE8"
TEXT = "#1A1A1A"
MUTED = "#5A6A7A"

CANVAS_TRANSPARENCY = 88

changes: list[str] = []
KEEP_ZONE = False  # set by --keep-zone


def log(msg: str) -> None:
    changes.append(msg)
    print(f"  {msg}")


# --------------------------------------------------------------------------
# PBIR expression helpers
# --------------------------------------------------------------------------


def lit(value) -> dict:
    """PBIR literal. Strings are single-quoted, floats get the D suffix."""
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, (int, float)):
        v = f"{value}D"
    else:
        v = f"'{value}'"
    return {"expr": {"Literal": {"Value": v}}}


def color(hex_value: str) -> dict:
    return {"solid": {"color": lit(hex_value)}}


def measure_field(name: str, entity: str = "KPIs") -> dict:
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": name,
            }
        },
        "queryRef": f"{entity}.{name}",
        "nativeQueryRef": name,
    }


def column_field(entity: str, prop: str, active: bool = False) -> dict:
    out = {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if active:
        out["active"] = True
    return out


def container(title: str) -> dict:
    """Standard white card chrome + navy title, matching the light theme."""
    return {
        "title": [
            {
                "properties": {
                    "show": lit(True),
                    "text": lit(title),
                    "fontColor": color(NAVY),
                    "fontSize": lit(13),
                    "bold": lit(True),
                }
            }
        ],
        "background": [
            {"properties": {"show": lit(True), "color": color("#FFFFFF"), "transparency": lit(0)}}
        ],
        "border": [
            {"properties": {"show": lit(True), "color": color(BORDER), "radius": lit(6)}}
        ],
    }


def axis(label_color: str = MUTED) -> list:
    return [{"properties": {"show": lit(True), "labelColor": color(label_color)}}]


def visual(name, vtype, x, y, w, h, z, query=None, objects=None, title=""):
    node = {
        "$schema": VC_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {"visualType": vtype},
    }
    if query is not None:
        node["visual"]["query"] = {"queryState": query}
    if objects:
        node["visual"]["objects"] = objects
    if title:
        node["visual"]["visualContainerObjects"] = container(title)
    return node


# --------------------------------------------------------------------------
# 1. Visual definitions — 1280 x 720 canvas
# --------------------------------------------------------------------------

V_TITLE = "0006a1b2c3d4e5f6a7b8"
V_CARDS = "0007a1b2c3d4e5f6a7b8"
V_BARS = "0008a1b2c3d4e5f6a7b8"
V_TABLE = "0009a1b2c3d4e5f6a7b8"
V_LINE = "0012a1b2c3d4e5f6a7b8"  # new
V_RUNS = "0013a1b2c3d4e5f6a7b8"  # new


def build_visuals() -> list[dict]:
    out = []

    # --- Title textbox -----------------------------------------------------
    out.append(
        {
            "$schema": VC_SCHEMA,
            "name": V_TITLE,
            "position": {"x": 24, "y": 16, "z": 0, "height": 56, "width": 1000, "tabOrder": 0},
            "visual": {
                "visualType": "textbox",
                "objects": {
                    "general": [
                        {
                            "properties": {
                                "paragraphs": [
                                    {
                                        "textRuns": [
                                            {
                                                "value": "Prévision & MLOps — LightGBM Campus",
                                                "textStyle": {
                                                    "fontSize": "24pt",
                                                    "fontWeight": "bold",
                                                    "color": NAVY,
                                                    "fontFamily": "Segoe UI",
                                                },
                                            }
                                        ]
                                    },
                                    {
                                        "textRuns": [
                                            {
                                                "value": (
                                                    "8 modèles comparés · champion LightGBM · "
                                                    "WAPE 2,07 % · 23 features · MLflow Production"
                                                ),
                                                "textStyle": {
                                                    "fontSize": "11pt",
                                                    "color": MUTED,
                                                    "fontFamily": "Segoe UI",
                                                },
                                            }
                                        ]
                                    },
                                ]
                            }
                        }
                    ]
                },
            },
        }
    )

    # --- KPI row -----------------------------------------------------------
    out.append(
        visual(
            V_CARDS,
            "cardVisual",
            24,
            88,
            1232,
            108,
            1000,
            query={
                "Data": {
                    "projections": [
                        measure_field("Runs MLflow"),
                        measure_field("Meilleur WAPE Entraînement"),
                        measure_field("Meilleur Modèle Nom"),
                        measure_field("Charge Moyenne kW"),
                    ]
                }
            },
            title="Indicateurs MLOps — expérience UM6P-Campus-Energy",
        )
    )

    # --- Model comparison bars --------------------------------------------
    out.append(
        visual(
            V_BARS,
            "clusteredBarChart",
            24,
            208,
            610,
            240,
            2000,
            query={
                "Category": {
                    "projections": [column_field("um6p_model_comparison", "model", active=True)]
                },
                "Y": {"projections": [column_field("um6p_model_comparison", "WAPE_%")]},
            },
            objects={
                "categoryAxis": axis(),
                "valueAxis": axis(),
                "dataPoint": [
                    {
                        "properties": {
                            "fill": {
                                "solid": {
                                    "color": {
                                        "expr": {
                                            "Measure": {
                                                "Expression": {"SourceRef": {"Entity": "KPIs"}},
                                                "Property": "Couleur Barre Modèle",
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                ],
                "labels": [{"properties": {"show": lit(True), "color": color(TEXT)}}],
            },
            title="WAPE % par modèle — 8 candidats",
        )
    )

    # --- Model comparison table -------------------------------------------
    out.append(
        visual(
            V_TABLE,
            "tableEx",
            650,
            208,
            606,
            240,
            3000,
            query={
                "Values": {
                    "projections": [
                        column_field("um6p_model_comparison", "model"),
                        column_field("um6p_model_comparison", "WAPE_%"),
                        column_field("um6p_model_comparison", "RMSE"),
                        column_field("um6p_model_comparison", "MAE"),
                        column_field("um6p_model_comparison", "R2"),
                    ]
                }
            },
            title="Comparatif modèles — jeu de test",
        )
    )

    # --- Campus load line chart -------------------------------------------
    out.append(
        visual(
            V_LINE,
            "lineChart",
            24,
            464,
            610,
            232,
            4000,
            query={
                "Category": {
                    "projections": [column_field("um6p_gold_sample", "event_ts", active=True)]
                },
                "Y": {
                    "projections": [
                        column_field("um6p_gold_sample", "campus_load_kw"),
                        column_field("um6p_gold_sample", "rolling_mean_24h"),
                    ]
                },
            },
            objects={
                "categoryAxis": axis() + [],
                "valueAxis": axis(),
                "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}],
                "dataPoint": [
                    {
                        "properties": {"fill": color(NAVY)},
                        "selector": {
                            "metadata": "um6p_gold_sample.campus_load_kw",
                        },
                    },
                    {
                        "properties": {"fill": color(TEAL)},
                        "selector": {
                            "metadata": "um6p_gold_sample.rolling_mean_24h",
                        },
                    },
                ],
            },
            title="Charge campus — 500 h (Gold, post 2024-05-15)",
        )
    )

    # --- MLflow runs table -------------------------------------------------
    # Measure columns instead of a matrix + filterConfig: same result, far less
    # schema surface, and the anomaly run simply shows blanks.
    out.append(
        visual(
            V_RUNS,
            "tableEx",
            650,
            464,
            606,
            232,
            5000,
            query={
                "Values": {
                    "projections": [
                        column_field("mlflow_runs", "run_name"),
                        measure_field("WAPE Run"),
                        measure_field("RMSE Run"),
                        measure_field("MAE Run"),
                        measure_field("R2 Run"),
                    ]
                }
            },
            title="Runs MLflow — métriques par entraînement",
        )
    )

    return out


# --------------------------------------------------------------------------
# 2. TMDL measures
# --------------------------------------------------------------------------

# name -> (expression, formatString or None)
MEASURES = {
    # MAX() cannot take Boolean columns:
    #   "Calculation error in measure 'KPIs'[Stack OK]: The function MAX cannot
    #    work with values of type Boolean."
    # model_metrics_summary is a single-row snapshot, so SELECTEDVALUE is both
    # correct and type-safe here.
    "Stack OK": (
        "IF("
        "SELECTEDVALUE(model_metrics_summary[model_loaded]) "
        "&& SELECTEDVALUE(model_metrics_summary[anomaly_loaded]) "
        "&& SELECTEDVALUE(model_metrics_summary[telemetry_loop]) "
        '&& SELECTEDVALUE(model_metrics_summary[api_status]) = "healthy", '
        '"Stack UP", "Stack DOWN")',
        None,
    ),
    "Meilleur Modèle WAPE": ("MIN(um6p_model_comparison[WAPE_%])", '0.000'),
    "Meilleur Modèle Nom": (
        "CALCULATE(MIN(um6p_model_comparison[model]), "
        "um6p_model_comparison[WAPE_%] = [Meilleur Modèle WAPE])",
        None,
    ),
    "Couleur Barre Modèle": (
        'IF(SELECTEDVALUE(um6p_model_comparison[model]) = "LightGBM", "#0096A0", "#003366")',
        None,
    ),
    "WAPE Run": (
        'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
        'mlflow_run_metrics[metric_key] = "WAPE_pct")',
        '0.000',
    ),
    "RMSE Run": (
        'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
        'mlflow_run_metrics[metric_key] = "RMSE")',
        '0.000',
    ),
    "MAE Run": (
        'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
        'mlflow_run_metrics[metric_key] = "MAE")',
        '0.000',
    ),
    "R2 Run": (
        'CALCULATE(MAX(mlflow_run_metrics[metric_value]), '
        'mlflow_run_metrics[metric_key] = "R2")',
        '0.0000',
    ),
}

# Existing measures whose formatString is wrong or missing.
# wape_pct is ALREADY in percent units -> a real "%" format would show 206,60 %.
FORMAT_FIXES = {
    "WAPE Production": '0.00 "%"',
    "Meilleur WAPE Entraînement": '0.00 "%"',
    "RMSE Production": '0.000 " kW"',
    "MAE Production": '0.000 " kW"',
    "R2 Production": "0.0000",
    "Charge Moyenne kW": '0.0 " kW"',
    "Charge Actuelle kW": '0.0 " kW"',
    "PSI Max Global": "0.00",
    "Anomaly Rate": "0.00%",
}

BLOCK_END = r"(?=\n\t(?:measure|column|partition|hierarchy)\b|\Z)"


def measure_block(name: str, expr: str, fmt: str | None) -> str:
    block = f"\n\tmeasure '{name}' = {expr}"
    if fmt:
        block += f"\n\t\tformatString: {fmt}"
    return block + "\n"


def patch_kpis(check: bool) -> None:
    path = TABLES / "KPIs.tmdl"
    text = original = path.read_text(encoding="utf-8")

    for name, (expr, fmt) in MEASURES.items():
        pattern = re.compile(
            r"\n\tmeasure '" + re.escape(name) + r"' =.*?" + BLOCK_END, re.S
        )
        block = measure_block(name, expr, fmt)
        existing = pattern.search(text)
        if existing:
            if existing.group(0).rstrip("\n") != block.rstrip("\n"):
                log(f"KPIs.tmdl: ~ measure '{name}' (redefined)")
            text = pattern.sub(block.rstrip("\n"), text)
        else:
            anchor = re.search(r"\n\tcolumn ", text)
            idx = anchor.start() if anchor else len(text)
            text = text[:idx] + block + text[idx:]
            log(f"KPIs.tmdl: + measure '{name}'")

    for name, fmt in FORMAT_FIXES.items():
        pattern = re.compile(
            r"(\n\tmeasure '" + re.escape(name) + r"' = [^\n]*\n)((?:\t\t[^\n]*\n)*)"
        )
        m = pattern.search(text)
        if not m:
            continue
        if f"formatString: {fmt}" in m.group(2):
            continue
        # drop the useless isGeneralNumber hint and any stale formatString
        body = [
            ln
            for ln in m.group(2).splitlines()
            if "PBI_FormatHint" not in ln and not ln.strip().startswith("formatString:")
        ]
        body.insert(0, f"\t\tformatString: {fmt}")
        text = text[: m.start()] + m.group(1) + "\n".join(body) + "\n" + text[m.end() :]
        log(f"KPIs.tmdl: formatString '{name}' -> {fmt}")

    if text != original and not check:
        path.write_text(text, encoding="utf-8")


def fix_timezone_parsing(check: bool) -> None:
    """Parse ISO timestamps that carry a UTC offset.

    The CSVs write '2025-12-11 04:00:00+00:00' / '2026-08-04T17:25:05.6+00:00',
    but every M query types those columns as `type datetime`, which cannot hold
    an offset. Power Query raises per-cell errors and, because model.tmdl sets
    `returnErrorValuesAsNull`, they become NULL silently:

      - cards over plain columns still look fine
      - any visual with event_ts on an axis renders EMPTY
      - visuals showing exported_at fail with
        "Failed to move the data reader to the next row"

    Fix: read as `datetimezone`, then drop the zone back to `datetime` so the
    TMDL column type (dataType: dateTime) still matches.
    """
    step = '#"Removed time zone"'
    for path in sorted(TABLES.glob("*.tmdl")):
        text = original = path.read_text(encoding="utf-8")

        if KEEP_ZONE:
            # Simpler variant: type as datetimezone and let Power BI store it.
            # Drops the extra Table.TransformColumns step entirely.
            if step not in text:
                cols = re.findall(r'\{"(\w+)", type datetime\}', text)
                for col in cols:
                    text = text.replace(
                        f'{{"{col}", type datetime}}', f'{{"{col}", type datetimezone}}'
                    )
                if cols:
                    log(f"{path.name}: datetimezone (no extra step) for {', '.join(cols)}")
            else:
                pattern = re.compile(
                    r',\n[ \t]+' + re.escape(step) + r' = [^\n]*'
                    r'(\n[ \t]+in\n[ \t]+)' + re.escape(step)
                )
                new, n = pattern.subn(r'\1#"Changed column type"', text)
                if n:
                    text = new
                    log(f"{path.name}: removed RemoveZone step (keep-zone mode)")
            if text != original and not check:
                path.write_text(text, encoding="utf-8")
            continue

        if step in text:
            continue
        cols = re.findall(r'\{"(\w+)", type datetime\}', text)
        if not cols:
            continue
        for col in cols:
            text = text.replace(
                f'{{"{col}", type datetime}}', f'{{"{col}", type datetimezone}}'
            )
        transforms = ", ".join(
            f'{{"{c}", DateTimeZone.RemoveZone, type datetime}}' for c in cols
        )
        pattern = re.compile(
            r'(\n([ \t]+)#"Changed column type" = [^\n]*?)\n([ \t]+)in\n[ \t]+#"Changed column type"'
        )
        match = pattern.search(text)
        if not match:
            log(f"WARNING {path.name}: timestamp cols {cols} but M shape unrecognised")
            continue
        indent, in_indent = match.group(2), match.group(3)
        text = pattern.sub(
            f"{match.group(1)},\n{indent}{step} = "
            f'Table.TransformColumns(#"Changed column type", {{{transforms}}})'
            f"\n{in_indent}in\n{indent}{step}",
            text,
            count=1,
        )
        log(f"{path.name}: timezone-aware parsing for {', '.join(cols)}")
        if text != original and not check:
            path.write_text(text, encoding="utf-8")


def patch_summarize_by(check: bool) -> None:
    """Numeric columns shown as-is must not aggregate ('Sum of WAPE_%')."""
    targets = {
        "um6p_model_comparison.tmdl": ["WAPE_%", "RMSE", "MAE", "R2"],
        "um6p_gold_sample.tmdl": ["campus_load_kw", "rolling_mean_24h"],
    }
    for filename, columns in targets.items():
        path = TABLES / filename
        text = original = path.read_text(encoding="utf-8")
        for col in columns:
            pattern = re.compile(
                r"(\tcolumn " + re.escape(col) + r"\n(?:\t\t[^\n]*\n)*?\t\tsummarizeBy: )sum"
            )
            if pattern.search(text):
                text = pattern.sub(r"\1none", text)
                log(f"{filename}: {col} summarizeBy sum -> none")
        if text != original and not check:
            path.write_text(text, encoding="utf-8")


def drop_relationships(text: str, pattern: re.Pattern) -> tuple[str, int]:
    """Delete matching relationship blocks.

    Patterns anchor on a leading newline, but the first block sits at byte 0
    once the BOM is stripped. Prefix a newline so every block is reachable,
    then normalise the blank lines the deletions leave behind.
    """
    out, count = pattern.subn("\n", "\n" + text)
    out = re.sub(r"\n{3,}", "\n\n", out).strip("\n")
    return (out + "\n") if out else "", count


def disable_auto_date_tables(check: bool) -> None:
    """Remove auto date/time (LocalDateTable_* + DateTableTemplate_*).

    Power BI generates one hidden calculated table per datetime column. On a
    TMDL project these are a common source of:
        "A cyclic reference was encountered during evaluation."
    because each LocalDateTable is a calculated table over a column of a table
    that in turn carries a `variation` pointing back at that same date table.

    Here they are pure bloat: every date column is an `exported_at` snapshot
    stamp, and no visual in the report uses a date hierarchy (verified by
    grepping the report definition for Variation/DateHierarchy).
    """
    model_file = MODEL / "definition" / "model.tmdl"
    text = original = model_file.read_text(encoding="utf-8")

    text = text.replace(
        "annotation __PBI_TimeIntelligenceEnabled = 1",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
    )
    text = re.sub(r"ref table (?:LocalDateTable|DateTableTemplate)_[^\n]*\n", "", text)
    if text != original:
        log("model.tmdl: disabled auto date/time + dropped date-table refs")
        if not check:
            model_file.write_text(text, encoding="utf-8")

    # relationships pointing at the generated date tables
    rel_file = MODEL / "definition" / "relationships.tmdl"
    text = original = rel_file.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\nrelationship [^\n]*\n(?:\t[^\n]*\n)*?"
        r"\t(?:from|to)Column: LocalDateTable_[^\n]*\n(?:\t[^\n]*\n)*"
    )
    text, removed = drop_relationships(text, pattern)
    if removed:
        log(f"relationships.tmdl: removed {removed} auto date-table relationship(s)")
    elif text != original:
        log("relationships.tmdl: normalised blank lines")
    if text != original and not check:
        rel_file.write_text(text, encoding="utf-8")

    # `variation` blocks on the source columns reference the deleted tables
    var_pattern = re.compile(r"\n\n\t\tvariation Variation\n(?:\t\t\t[^\n]*\n)*")
    for path in sorted(TABLES.glob("*.tmdl")):
        if path.name.startswith(("LocalDateTable_", "DateTableTemplate_")):
            continue
        text = original = path.read_text(encoding="utf-8")
        if not var_pattern.search(text):
            continue
        text = var_pattern.sub("\n", text)
        log(f"{path.name}: removed variation -> date hierarchy")
        if not check:
            path.write_text(text, encoding="utf-8")

    # finally the generated table files themselves
    for path in sorted(TABLES.glob("*.tmdl")):
        if path.name.startswith(("LocalDateTable_", "DateTableTemplate_")):
            log(f"deleted {path.name}")
            if not check:
                path.unlink()


def patch_relationships(check: bool) -> None:
    path = MODEL / "definition" / "relationships.tmdl"
    text = original = path.read_text(encoding="utf-8")

    # (a) activate mlflow_run_metrics.run_id -> mlflow_runs.run_id
    pattern = re.compile(
        r"(relationship [^\n]*\n)(\tisActive: false\n)"
        r"(\tfromColumn: mlflow_run_metrics\.run_id\n\ttoColumn: mlflow_runs\.run_id)"
    )
    if pattern.search(text):
        text = pattern.sub(r"\1\3", text)
        log("relationships.tmdl: activated mlflow_run_metrics.run_id -> mlflow_runs.run_id")

    # (b) delete the bogus float join model_metrics_summary.rmse <-> comparison.RMSE
    bogus = re.compile(
        r"\nrelationship [^\n]*\n(?:\t[^\n]*\n)*?"
        r"\tfromColumn: model_metrics_summary\.rmse\n"
        r"\ttoColumn: um6p_model_comparison\.RMSE\n"
    )
    text, n = drop_relationships(text, bogus)
    if n:
        log("relationships.tmdl: removed bogus bidirectional join on RMSE float values")

    # (c) drop the redundant shortcut run_metrics -> experiments.
    # Once (a) is active there are two paths to mlflow_experiments:
    #   run_metrics -> experiments          (this one)
    #   run_metrics -> runs -> experiments  (the correct star)
    # Desktop rejects the model: "There are ambiguous paths between
    # 'mlflow_run_metrics' and 'mlflow_experiments'".
    ambiguous = re.compile(
        r"\nrelationship [^\n]*\n(?:\t[^\n]*\n)*?"
        r"\tfromColumn: mlflow_run_metrics\.experiment_id\n"
        r"\ttoColumn: mlflow_experiments\.experiment_id\n"
    )
    text, n = drop_relationships(text, ambiguous)
    if n:
        log(
            "relationships.tmdl: removed ambiguous shortcut "
            "mlflow_run_metrics.experiment_id -> mlflow_experiments"
        )

    if text != original and not check:
        path.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------
# 3. Theme + canvas background (registered resources)
# --------------------------------------------------------------------------


def pbip_path() -> Path:
    """The .pbip may be renamed by the user; the folders keep their names."""
    found = sorted(PROJECT.glob("*.pbip"))
    return found[0] if found else PROJECT / "campus_energy.pbip"


def strip_boms(check: bool) -> None:
    """TMDL/JSON must be UTF-8 *without* BOM or Desktop refuses the project.

        Cannot read '...\\definition\\model.tmdl'. Only text with UTF8 encoding
        without BOM (byte order marks) is supported. Detected BOM: 'UTF-8'

    pbi-tools extracts TMDL with a BOM and build_native_pbip.js copies it
    verbatim, so every file in the semantic model carries one.
    """
    text_suffixes = {".tmdl", ".json", ".pbir", ".pbism", ".pbip", ".platform"}
    roots = [MODEL, REPORT, pbip_path()]
    seen: set[Path] = set()
    for root in roots:
        paths = [root] if root.is_file() else sorted(root.rglob("*"))
        for path in paths:
            if path in seen or not path.is_file():
                continue
            if "_pbixproj_backup" in path.parts:
                continue
            if path.suffix.lower() not in text_suffixes and path.name != ".platform":
                continue
            seen.add(path)
            raw = path.read_bytes()
            if not raw.startswith(b"\xef\xbb\xbf"):
                continue
            log(f"BOM stripped: {path.relative_to(PROJECT)}")
            if not check:
                path.write_bytes(raw[3:])


def patch_project_metadata(check: bool) -> None:
    """Fix the $schema URLs emitted by build_native_pbip.js.

    Desktop validates these strictly and refuses the whole project otherwise:
        Expected '$schema' property in '...campus_energy.pbip' to follow patterns
        ^https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.[0-9]+.[0-9]+/schema.json$
    """
    base = "https://developer.microsoft.com/json-schemas/fabric"
    expected = {
        pbip_path(): f"{base}/pbip/pbipProperties/1.0.0/schema.json",
        REPORT / "definition.pbir": f"{base}/item/report/definitionProperties/1.0.0/schema.json",
        MODEL
        / "definition.pbism": f"{base}/item/semanticModel/definitionProperties/1.0.0/schema.json",
    }
    for path, schema in expected.items():
        if not path.exists():
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("$schema") == schema:
            continue
        log(f"{path.name}: $schema -> {schema.rsplit('/fabric/', 1)[1]}")
        doc["$schema"] = schema
        if not check:
            path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")


def patch_report_json(with_background: bool, check: bool) -> None:
    path = DEFN / "report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(report, sort_keys=True)

    # reportVersionAtImport is REQUIRED by Desktop:
    #   "Required property 'reportVersionAtImport' was not included in the
    #    /themeCollection/customTheme property of report.json"
    # Preserve whatever the project already declared rather than inventing one.
    previous = report.get("themeCollection", {}).get("customTheme", {})
    report["themeCollection"] = {
        "customTheme": {
            "name": LIGHT_THEME_NAME,
            "reportVersionAtImport": previous.get("reportVersionAtImport", "5.55"),
            "type": "RegisteredResources",
        }
    }

    items = [{"name": LIGHT_THEME_NAME, "path": LIGHT_THEME_NAME, "type": "CustomTheme"}]
    if with_background:
        items.append({"name": BG_NAME, "path": BG_NAME, "type": "Image"})

    report["resourcePackages"] = [
        {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}
    ]

    if json.dumps(report, sort_keys=True) != before:
        log(f"report.json: theme -> {LIGHT_THEME_NAME}" + (" + bg image" if with_background else ""))
        if not check:
            path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if check:
        return
    RESOURCES.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LIGHT_THEME_SRC, RESOURCES / LIGHT_THEME_NAME)
    if with_background:
        shutil.copyfile(BG_SRC, RESOURCES / BG_NAME)


def write_page(with_background: bool, check: bool) -> None:
    path = PAGE_DIR / "page.json"
    page = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(page, sort_keys=True)
    page["$schema"] = PAGE_SCHEMA
    page["displayName"] = "MLOps"
    page["displayOption"] = "FitToPage"
    page["width"] = 1280
    page["height"] = 720

    if with_background:
        page["objects"] = {
            "background": [
                {
                    "properties": {
                        "image": {
                            "image": {
                                "name": lit(BG_NAME),
                                "url": {
                                    "expr": {
                                        "ResourcePackageItem": {
                                            "PackageName": "RegisteredResources",
                                            "PackageType": 1,
                                            "ItemName": BG_NAME,
                                        }
                                    }
                                },
                                "scaling": lit("Fit"),
                            }
                        },
                        "transparency": lit(CANVAS_TRANSPARENCY),
                    }
                }
            ]
        }
    else:
        page.pop("objects", None)

    if json.dumps(page, sort_keys=True) == before:
        return
    if with_background:
        log(f"page.json: canvas background {BG_NAME} @ {CANVAS_TRANSPARENCY}%")
    else:
        log("page.json: updated")
    if not check:
        path.write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8")


def non_summarizable() -> set[tuple[str, str]]:
    out = set()
    for path in TABLES.glob("*.tmdl"):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^table (.+)$", text, re.M)
        if not m:
            continue
        table = m.group(1).strip().strip("'")
        for block in re.split(r"^\tcolumn ", text, flags=re.M)[1:]:
            col = block.splitlines()[0].strip().strip("'")
            if re.search(r"^\t\tsummarizeBy: none", block, re.M):
                out.add((table, col))
    return out


def fix_aggregation_conflicts(check: bool) -> None:
    """Rewrite Sum(col) projections into plain column refs where the column is
    summarizeBy: none.

    Setting summarizeBy: none (so axes read 'campus_load_kw' rather than
    'Sum of campus_load_kw') breaks any visual still asking for an aggregate of
    that column -- Desktop shows a field error on the visual. The Executive and
    IoT line charts predate this script and still request Sum(...).

    Values are unchanged: event_ts is unique per row, so Sum over one row is
    the row value.
    """
    blocked = non_summarizable()

    def rewrite(node) -> int:
        hits = 0
        if isinstance(node, list):
            for item in node:
                hits += rewrite(item)
        elif isinstance(node, dict):
            field = node.get("field")
            if isinstance(field, dict) and "Aggregation" in field:
                inner = field["Aggregation"].get("Expression", {}).get("Column", {})
                entity = (inner.get("Expression", {}).get("SourceRef", {}) or {}).get("Entity")
                prop = inner.get("Property")
                if (entity, prop) in blocked:
                    node["field"] = {"Column": inner}
                    node["queryRef"] = f"{entity}.{prop}"
                    node["nativeQueryRef"] = prop
                    hits += 1
            for value in node.values():
                hits += rewrite(value)
        return hits

    for page_dir in sorted(PAGES.glob("*/")):
        display = "?"
        page_file = page_dir / "page.json"
        if page_file.exists():
            display = json.loads(page_file.read_text(encoding="utf-8")).get("displayName", "?")
        for target in sorted(page_dir.glob("visuals/*/visual.json")):
            doc = json.loads(target.read_text(encoding="utf-8"))
            if not rewrite(doc):
                continue
            vtype = doc.get("visual", {}).get("visualType", "?")
            log(f"{display}: {vtype} -> de-aggregated non-summarizable column(s)")
            if not check:
                target.write_text(
                    json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8"
                )


def write_visuals(check: bool) -> None:
    vis = build_visuals()
    keep = {v["name"] for v in vis}

    for v in vis:
        folder = PAGE_DIR / "visuals" / v["name"]
        target = folder / "visual.json"
        payload = json.dumps(v, indent=2, ensure_ascii=False)
        existing = target.read_text(encoding="utf-8") if target.exists() else None
        if existing == payload:
            continue
        verb = "~" if existing else "+"
        log(f"visual {verb} {v['name']} ({v['visual']['visualType']})")
        if not check:
            folder.mkdir(parents=True, exist_ok=True)
            target.write_text(payload, encoding="utf-8")

    # drop visuals no longer part of the page definition
    vis_root = PAGE_DIR / "visuals"
    if vis_root.exists():
        for folder in sorted(vis_root.iterdir()):
            if folder.is_dir() and folder.name not in keep:
                log(f"visual - {folder.name} (removed)")
                if not check:
                    shutil.rmtree(folder)


# --------------------------------------------------------------------------
# Guards
# --------------------------------------------------------------------------


def preflight() -> None:
    missing = [
        p
        for p in (PROJECT, DEFN, PAGE_DIR, TABLES, LIGHT_THEME_SRC, BG_SRC)
        if not p.exists()
    ]
    if missing:
        for p in missing:
            print(f"ERROR missing: {p}", file=sys.stderr)
        sys.exit(1)

    stray = list(PROJECT.rglob("*.pbix"))
    if stray:
        print(f"ERROR: .pbix inside the PBIP project: {stray}", file=sys.stderr)
        sys.exit(1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report changes, write nothing")
    ap.add_argument(
        "--no-background", action="store_true", help="skip the canvas background image"
    )
    ap.add_argument(
        "--keep-zone",
        action="store_true",
        help="type timestamps as datetimezone without the extra RemoveZone step",
    )
    args = ap.parse_args()
    with_bg = not args.no_background
    global KEEP_ZONE
    KEEP_ZONE = args.keep_zone

    preflight()
    mode = "CHECK (no writes)" if args.check else "APPLY"
    print(f"\nCAMPUS Omega — MLOps page generator [{mode}]")
    print(f"Project: {PROJECT.relative_to(REPO)}\n")

    strip_boms(args.check)
    patch_project_metadata(args.check)
    disable_auto_date_tables(args.check)
    patch_relationships(args.check)
    patch_kpis(args.check)
    fix_timezone_parsing(args.check)
    patch_summarize_by(args.check)
    patch_report_json(with_bg, args.check)
    write_page(with_bg, args.check)
    write_visuals(args.check)
    fix_aggregation_conflicts(args.check)

    if not changes:
        print("  nothing to do — already up to date")
    print(f"\n{len(changes)} change(s). No .pbix was read or written.")
    if not args.check:
        print(
            "\nNext: open powerbi/campus_energy/campus_energy.pbip in Power BI Desktop,\n"
            "      verify the MLOps page, then File -> Save As -> campus_energy_JURY_MANUAL.pbix"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
