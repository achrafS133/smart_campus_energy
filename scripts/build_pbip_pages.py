#!/usr/bin/env python3
"""
Add MLOps / Drift / IoT report pages to a pbi-tools PbixProj folder.

Converts visual definitions from build_powerbi_report.py into the folder-based
Report/sections/* layout used by pbi-tools extract/compile.

Usage:
    python scripts/build_pbip_pages.py
    python scripts/build_pbip_pages.py --project powerbi/campus_energy
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT = REPO / "powerbi" / "campus_energy"

# Import page builders from existing script (same visual geometry / queries).
sys.path.insert(0, str(REPO / "scripts"))
from build_powerbi_report import (  # noqa: E402
    build_drift_page,
    build_iot_page,
    build_mlops_page,
)


def _visual_type(config: dict) -> str:
    return config.get("singleVisual", {}).get("visualType", "visual")


def _write_visual(base: Path, tab_order: int, visual: dict) -> None:
    config = json.loads(visual["config"])
    name = config["name"]
    vtype = _visual_type(config)
    folder = base / f"{tab_order:05d}_{vtype} ({name[:5]})"
    folder.mkdir(parents=True, exist_ok=True)

    (folder / "visualContainer.json").write_text(
        json.dumps(
            {
                "height": visual["height"],
                "tabOrder": visual["tabOrder"],
                "width": visual["width"],
                "x": visual["x"],
                "y": visual["y"],
                "z": visual["z"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (folder / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    filters = visual.get("filters", "[]")
    if isinstance(filters, str):
        filters_obj = json.loads(filters)
    else:
        filters_obj = filters
    (folder / "filters.json").write_text(json.dumps(filters_obj, indent=2), encoding="utf-8")

    if "query" in visual:
        query_obj = json.loads(visual["query"]) if isinstance(visual["query"], str) else visual["query"]
        (folder / "query.json").write_text(json.dumps(query_obj, indent=2), encoding="utf-8")
    if "dataTransforms" in visual:
        dt = visual["dataTransforms"]
        dt_obj = json.loads(dt) if isinstance(dt, str) else dt
        (folder / "dataTransforms.json").write_text(json.dumps(dt_obj, indent=2), encoding="utf-8")


def _write_section(sections_dir: Path, ordinal: int, page: dict) -> Path:
    display = page["displayName"]
    folder = sections_dir / f"{ordinal:03d}_{display}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    vc_dir = folder / "visualContainers"
    vc_dir.mkdir()

    (folder / "section.json").write_text(
        json.dumps(
            {
                "displayName": display,
                "displayOption": page.get("displayOption", 1),
                "height": page.get("height", 720),
                "name": page["name"],
                "ordinal": ordinal,
                "width": page.get("width", 1280),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (folder / "config.json").write_text("{}\n", encoding="utf-8")
    (folder / "filters.json").write_text("[]\n", encoding="utf-8")

    for visual in page.get("visualContainers", []):
        _write_visual(vc_dir, visual["tabOrder"], visual)

    return folder


def patch_pbip(project: Path) -> list[str]:
    sections_dir = project / "Report" / "sections"
    if not sections_dir.is_dir():
        raise FileNotFoundError(f"Missing Report/sections in {project}")

    existing = []
    for child in sorted(sections_dir.iterdir()):
        if child.is_dir() and (child / "section.json").exists():
            meta = json.loads((child / "section.json").read_text(encoding="utf-8"))
            existing.append(meta.get("displayName"))

    added: list[str] = []
    ordinal = len(list(sections_dir.iterdir()))
    for builder, name in [
        (build_mlops_page, "MLOps"),
        (build_drift_page, "Drift"),
        (build_iot_page, "IoT"),
    ]:
        if name in existing:
            print(f"  Page '{name}' already exists — skipping")
            continue
        page = builder()
        _write_section(sections_dir, ordinal, page)
        added.append(name)
        print(f"  Added page: {name} ({len(page['visualContainers'])} visuals)")
        ordinal += 1

    return added


def main() -> int:
    parser = argparse.ArgumentParser(description="Add pages to pbi-tools PbixProj report")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    args = parser.parse_args()

    if not args.project.exists():
        print(f"ERROR: project not found: {args.project}", file=sys.stderr)
        return 1

    print(f"Patching PbixProj: {args.project}")
    added = patch_pbip(args.project)
    if added:
        print(f"Done. New pages: {added}")
    else:
        print("No new pages added.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
