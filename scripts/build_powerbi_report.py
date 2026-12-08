#!/usr/bin/env python3
"""
Build Power BI report pages (MLOps, Drift, IoT) by editing Report/Layout inside a .pbix.

Approach: .pbix is a ZIP archive. We unpack, inject new sections/visuals into the classic
Report/Layout JSON (same format Power BI Desktop uses), and repack.

Usage:
    python scripts/build_powerbi_report.py
    python scripts/build_powerbi_report.py --input campus_energy.pbix.pbix --output campus_energy_v2.pbix

Requires: Python 3.9+ (stdlib only)
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
import zipfile
from copy import deepcopy
from pathlib import Path

from pbix_repack import repack_pbix, validate_pbix_zip

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = REPO_ROOT / "campus_energy.pbix.pbix"
DEFAULT_OUTPUT = REPO_ROOT / "campus_energy_v2.pbix"
LAYOUT_PATH = "Report/Layout"


def _vid() -> str:
    return secrets.token_hex(10)


def _section_id() -> str:
    return secrets.token_hex(11)


def _position(x: float, y: float, z: int, width: float, height: float, tab_order: int) -> dict:
    return {"x": x, "y": y, "z": z, "width": width, "height": height, "tabOrder": tab_order}


def _wrap_config(name: str, pos: dict, single_visual: dict) -> str:
    return json.dumps(
        {
            "name": name,
            "layouts": [{"id": 0, "position": pos}],
            "singleVisual": single_visual,
        },
        separators=(",", ":"),
    )


def _card_query_data(measure: str) -> tuple[str, str]:
    """Return (query, dataTransforms) strings for a KPI card measure."""
    q = {
        "Commands": [
            {
                "SemanticQueryDataShapeCommand": {
                    "Query": {
                        "Version": 2,
                        "From": [{"Name": "k", "Entity": "KPIs", "Type": 0}],
                        "Select": [
                            {
                                "Measure": {
                                    "Expression": {"SourceRef": {"Source": "k"}},
                                    "Property": measure,
                                },
                                "Name": f"KPIs.{measure}",
                                "NativeReferenceName": measure,
                            }
                        ],
                    },
                    "Binding": {"Primary": {"Groupings": [{"Projections": [0]}]}, "Version": 1},
                    "ExecutionMetricsKind": 1,
                }
            }
        ]
    }
    dt = {
        "projectionOrdering": {"Data": [0]},
        "queryMetadata": {
            "Select": [{"Restatement": measure, "Name": f"KPIs.{measure}", "Type": 1}]
        },
        "visualElements": [{"DataRoles": [{"Name": "Data", "Projection": 0, "isActive": False}]}],
        "selects": [
            {
                "displayName": measure,
                "queryName": f"KPIs.{measure}",
                "roles": {"Data": True},
                "type": {"category": None, "underlyingType": 259},
                "expr": {
                    "Measure": {
                        "Expression": {"SourceRef": {"Entity": "KPIs"}},
                        "Property": measure,
                    }
                },
            }
        ],
    }
    return json.dumps(q, separators=(",", ":")), json.dumps(dt, separators=(",", ":"))


def make_textbox(x, y, z, w, h, text: str, tab_order: int, font_size: str = "20pt") -> dict:
    name = _vid()
    pos = _position(x, y, z, w, h, tab_order)
    single = {
        "visualType": "textbox",
        "drillFilterOtherVisuals": True,
        "objects": {
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": text,
                                        "textStyle": {"fontWeight": "bold", "fontSize": font_size},
                                    }
                                ]
                            }
                        ]
                    }
                }
            ]
        },
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": _wrap_config(name, pos, single),
        "filters": "[]",
        "tabOrder": tab_order,
    }


def make_card_measure(x, y, z, w, h, measure: str, tab_order: int) -> dict:
    name = _vid()
    pos = _position(x, y, z, w, h, tab_order)
    single = {
        "visualType": "cardVisual",
        "projections": {"Data": [{"queryRef": f"KPIs.{measure}"}]},
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": "k", "Entity": "KPIs", "Type": 0}],
            "Select": [
                {
                    "Measure": {
                        "Expression": {"SourceRef": {"Source": "k"}},
                        "Property": measure,
                    },
                    "Name": f"KPIs.{measure}",
                    "NativeReferenceName": measure,
                }
            ],
            "OrderBy": [
                {
                    "Direction": 2,
                    "Expression": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Source": "k"}},
                            "Property": measure,
                        }
                    },
                }
            ],
        },
        "drillFilterOtherVisuals": True,
        "hasDefaultSort": True,
    }
    query, data_transforms = _card_query_data(measure)
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": _wrap_config(name, pos, single),
        "filters": "[]",
        "tabOrder": tab_order,
        "query": query,
        "dataTransforms": data_transforms,
    }


def _column_select(alias: str, entity: str, prop: str) -> dict:
    return {
        "Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop},
        "Name": f"{entity}.{prop}",
        "NativeReferenceName": prop,
    }


def make_bar_chart(
    x,
    y,
    z,
    w,
    h,
    entity: str,
    category_col: str,
    value_col: str,
    tab_order: int,
    sort_asc: bool = True,
) -> dict:
    """Horizontal clustered bar: category on Y-axis, value on X-axis."""
    name = _vid()
    alias = "t"
    pos = _position(x, y, z, w, h, tab_order)
    cat_ref = f"{entity}.{category_col}"
    val_ref = f"Sum({entity}.{value_col})"
    single = {
        "visualType": "clusteredBarChart",
        "projections": {
            "Category": [{"queryRef": cat_ref, "active": True}],
            "Y": [{"queryRef": val_ref}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": [
                _column_select(alias, entity, category_col),
                {
                    "Aggregation": {
                        "Expression": {
                            "Column": {
                                "Expression": {"SourceRef": {"Source": alias}},
                                "Property": value_col,
                            }
                        },
                        "Function": 0,
                    },
                    "Name": val_ref,
                    "NativeReferenceName": f"Sum of {value_col}",
                },
            ],
            "OrderBy": [
                {
                    "Direction": 1 if sort_asc else 2,
                    "Expression": {
                        "Aggregation": {
                            "Expression": {
                                "Column": {
                                    "Expression": {"SourceRef": {"Source": alias}},
                                    "Property": value_col,
                                }
                            },
                            "Function": 0,
                        }
                    },
                }
            ],
        },
        "drillFilterOtherVisuals": True,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": _wrap_config(name, pos, single),
        "filters": "[]",
        "tabOrder": tab_order,
    }


def make_table(
    x,
    y,
    z,
    w,
    h,
    entity: str,
    columns: list[str],
    tab_order: int,
) -> dict:
    name = _vid()
    alias = "t"
    pos = _position(x, y, z, w, h, tab_order)
    projections = [{"queryRef": f"{entity}.{col}"} for col in columns]
    selects = [_column_select(alias, entity, col) for col in columns]
    single = {
        "visualType": "tableEx",
        "projections": {"Values": projections},
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": selects,
        },
        "drillFilterOtherVisuals": True,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": _wrap_config(name, pos, single),
        "filters": "[]",
        "tabOrder": tab_order,
    }


def make_scatter(
    x,
    y,
    z,
    w,
    h,
    entity: str,
    x_col: str,
    y_col: str,
    tab_order: int,
) -> dict:
    name = _vid()
    alias = "u"
    pos = _position(x, y, z, w, h, tab_order)
    x_ref = f"{entity}.{x_col}"
    y_ref = f"{entity}.{y_col}"
    single = {
        "visualType": "scatterChart",
        "projections": {
            "X": [{"queryRef": x_ref, "active": True}],
            "Y": [{"queryRef": y_ref}],
            "Details": [{"queryRef": x_ref}],
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": [
                _column_select(alias, entity, x_col),
                _column_select(alias, entity, y_col),
            ],
        },
        "drillFilterOtherVisuals": True,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": _wrap_config(name, pos, single),
        "filters": "[]",
        "tabOrder": tab_order,
    }


def _drift_feature_filter() -> str:
    """Exclude global summary row (blank feature) from drift visuals."""
    return json.dumps(
        [
            {
                "name": "Filter",
                "expression": {
                    "Column": {
                        "Expression": {"SourceRef": {"Entity": "drift_features"}},
                        "Property": "feature",
                    }
                },
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "d", "Entity": "drift_features", "Type": 0}],
                    "Where": [
                        {
                            "Condition": {
                                "Not": {
                                    "Expression": {
                                        "Comparison": {
                                            "ComparisonKind": 0,
                                            "Left": {
                                                "Column": {
                                                    "Expression": {"SourceRef": {"Source": "d"}},
                                                    "Property": "feature",
                                                }
                                            },
                                            "Right": {"Literal": {"Value": "null"}},
                                        }
                                    }
                                }
                            }
                        }
                    ],
                },
                "type": "Advanced",
                "howCreated": 1,
            }
        ],
        separators=(",", ":"),
    )


def _with_filter(visual: dict, filters_json: str) -> dict:
    visual = deepcopy(visual)
    visual["filters"] = filters_json
    return visual


def build_mlops_page() -> dict:
    visuals = [
        make_textbox(11, 0, 0, 1258, 52, "Prévision & MLOps — LightGBM Campus", 0),
        make_bar_chart(
            11, 60, 1000, 620, 300,
            "um6p_model_comparison", "model", "WAPE_%", 1000, sort_asc=True,
        ),
        make_table(
            650, 60, 2000, 619, 300,
            "um6p_model_comparison",
            ["model", "WAPE_%", "RMSE", "MAE", "R2"],
            2000,
        ),
        make_card_measure(11, 380, 3000, 300, 150, "Runs MLflow", 3000),
        make_card_measure(330, 380, 4000, 300, 150, "Meilleur WAPE Entraînement", 4000),
        make_card_measure(650, 380, 5000, 300, 150, "Meilleur Modèle Nom", 5000),
        make_card_measure(970, 380, 6000, 300, 150, "Charge Moyenne kW", 6000),
    ]
    return {
        "id": 1,
        "name": _section_id(),
        "displayName": "MLOps",
        "filters": "[]",
        "ordinal": 1,
        "visualContainers": visuals,
        "config": "{}",
        "displayOption": 1,
        "width": 1280,
        "height": 720,
    }


def build_drift_page() -> dict:
    visuals = [
        make_textbox(11, 0, 0, 1258, 52, "Drift & Qualité — PSI Population Stability Index", 0),
        make_card_measure(11, 60, 1000, 300, 150, "PSI Max Global", 1000),
        make_card_measure(330, 60, 2000, 300, 150, "Drift Statut Global", 2000),
        make_card_measure(650, 60, 3000, 300, 150, "Drift Fenêtre", 3000),
        make_card_measure(970, 60, 4000, 300, 150, "Features Drift Significant", 4000),
        _with_filter(
            make_bar_chart(
                11, 230, 5000, 620, 280,
                "drift_features", "feature", "psi", 5000, sort_asc=False,
            ),
            _drift_feature_filter(),
        ),
        _with_filter(
            make_table(
                650, 230, 6000, 619, 280,
                "drift_features",
                ["feature", "psi", "status", "n_samples"],
                6000,
            ),
            _drift_feature_filter(),
        ),
    ]
    return {
        "id": 2,
        "name": _section_id(),
        "displayName": "Drift",
        "filters": "[]",
        "ordinal": 2,
        "visualContainers": visuals,
        "config": "{}",
        "displayOption": 1,
        "width": 1280,
        "height": 720,
    }


def build_iot_page() -> dict:
    visuals = [
        make_textbox(11, 0, 0, 1258, 52, "Anomalies & IoT — Isolation Forest + Télémétrie", 0),
        make_card_measure(11, 60, 1000, 240, 130, "Anomalies Count", 1000),
        make_card_measure(260, 60, 2000, 240, 130, "Anomaly Rate Pct", 2000),
        make_card_measure(510, 60, 3000, 240, 130, "Prédictions Total", 3000),
        make_card_measure(760, 60, 4000, 240, 130, "Anomaly Checks Total", 4000),
        make_card_measure(1010, 60, 5000, 258, 130, "Latence Anomalie Moy ms", 5000),
        make_scatter(
            11, 210, 6000, 760, 300,
            "um6p_gold_sample", "event_ts", "campus_load_kw", 6000,
        ),
        make_card_measure(790, 210, 7000, 240, 130, "Mean Load Normal", 7000),
        make_card_measure(790, 360, 8000, 240, 130, "Mean Load Anomaly", 8000),
    ]
    return {
        "id": 3,
        "name": _section_id(),
        "displayName": "IoT",
        "filters": "[]",
        "ordinal": 3,
        "visualContainers": visuals,
        "config": "{}",
        "displayOption": 1,
        "width": 1280,
        "height": 720,
    }


def patch_layout(layout: dict) -> dict:
    layout = deepcopy(layout)
    sections = layout.get("sections", [])
    existing_names = {s.get("displayName") for s in sections}

    new_pages = []
    for builder, name in [
        (build_mlops_page, "MLOps"),
        (build_drift_page, "Drift"),
        (build_iot_page, "IoT"),
    ]:
        if name not in existing_names:
            new_pages.append(builder())
        else:
            print(f"  Page '{name}' already exists — skipping")

    if not new_pages:
        print("No new pages to add.")
        return layout

    # Re-assign ordinals
    for i, section in enumerate(sections):
        section["ordinal"] = i

    next_id = max((s.get("id", 0) for s in sections), default=0) + 1
    for page in new_pages:
        page["id"] = next_id
        page["ordinal"] = len(sections)
        sections.append(page)
        next_id += 1
        print(f"  Added page: {page['displayName']} ({len(page['visualContainers'])} visuals)")

    layout["sections"] = sections
    return layout


def write_patched_pbix(source_pbix: Path, output_pbix: Path, new_layout: dict) -> None:
    layout_bytes = json.dumps(new_layout, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    repack_pbix(source_pbix, output_pbix, {"Report/Layout": layout_bytes})


def export_page_spec(output_json: Path) -> None:
    """Fallback spec for manual build in Power BI Desktop."""
    spec = {
        "pages": [
            {
                "name": "MLOps",
                "title": "Prévision & MLOps — LightGBM Campus",
                "visuals": [
                    {"type": "clusteredBarChart", "category": "um6p_model_comparison.model", "value": "um6p_model_comparison.WAPE_%"},
                    {"type": "tableEx", "columns": ["model", "WAPE_%", "RMSE", "MAE", "R2"], "table": "um6p_model_comparison"},
                    {"type": "card", "measures": ["Runs MLflow", "Meilleur WAPE Entraînement", "Meilleur Modèle Nom", "Charge Moyenne kW"]},
                ],
            },
            {
                "name": "Drift",
                "title": "Drift & Qualité — PSI Population Stability Index",
                "visuals": [
                    {"type": "card", "measures": ["PSI Max Global", "Drift Statut Global", "Drift Fenêtre", "Features Drift Significant"]},
                    {"type": "clusteredBarChart", "category": "drift_features.feature", "value": "drift_features.psi", "filter": "feature is not blank"},
                    {"type": "tableEx", "columns": ["feature", "psi", "status", "n_samples"], "table": "drift_features"},
                ],
            },
            {
                "name": "IoT",
                "title": "Anomalies & IoT — Isolation Forest + Télémétrie",
                "visuals": [
                    {"type": "card", "measures": ["Anomalies Count", "Anomaly Rate Pct", "Prédictions Total", "Anomaly Checks Total", "Latence Anomalie Moy ms"]},
                    {"type": "scatterChart", "x": "um6p_gold_sample.event_ts", "y": "um6p_gold_sample.campus_load_kw"},
                    {"type": "card", "measures": ["Mean Load Normal", "Mean Load Anomaly"]},
                ],
            },
        ],
        "reference_kpis": {
            "WAPE Production": "2.07%",
            "Charge Actuelle kW": "211.29",
            "Anomalies Count": "140",
            "RMSE Production": "6.53",
            "PSI Max Global": "6.97",
        },
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Wrote fallback spec: {output_json}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Add MLOps/Drift/IoT pages to campus_energy.pbix")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Source .pbix file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output .pbix file")
    parser.add_argument("--in-place", action="store_true", help="Overwrite input file")
    parser.add_argument("--spec-only", action="store_true", help="Only write JSON spec, don't modify pbix")
    args = parser.parse_args()

    spec_path = REPO_ROOT / "docs" / "powerbi-pages-2-3-4.json"
    export_page_spec(spec_path)

    if args.spec_only:
        return 0

    source = args.input
    if not source.exists():
        print(f"ERROR: Input file not found: {source}", file=sys.stderr)
        return 1

    output = source if args.in_place else args.output

    print(f"Reading: {source}")
    with zipfile.ZipFile(source, "r") as z:
        layout = json.loads(z.read(LAYOUT_PATH))

    print(f"Current pages: {[s.get('displayName') for s in layout.get('sections', [])]}")
    print("Patching layout...")
    new_layout = patch_layout(layout)

    print(f"Writing: {output}")
    write_patched_pbix(source, output, new_layout)

    # Verify
    with zipfile.ZipFile(output, "r") as z:
        verify = json.loads(z.read(LAYOUT_PATH))
    pages = [s.get("displayName") for s in verify.get("sections", [])]
    zip_warnings = validate_pbix_zip(output)
    print(f"Done. Pages in output: {pages}")
    print(f"Output size: {output.stat().st_size:,} bytes")
    if zip_warnings:
        print("WARNING: ZIP structure issues (Power BI Desktop may reject file):")
        for w in zip_warnings:
            print(f"  - {w}")
    else:
        print("ZIP structure OK (Version first, DataModel STORED last)")
    print()
    print("Next step — DAX measures for KPI cards on new pages:")
    print("  python scripts/inject_powerbi_measures.py")
    print("  — or manual paste: scripts/powerbi_add_measures.md + docs/powerbi-kpi-measures.dax")
    return 0


if __name__ == "__main__":
    sys.exit(main())
