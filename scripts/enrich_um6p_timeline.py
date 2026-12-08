#!/usr/bin/env python3
"""Enrich um6p_hourly_timeline.csv with department loads and temporal metadata.

Splits campus_load_kw using the 22-room digital-twin topology (8 GU / 8 Science / 6 Engineering).
Syncs the enriched file to data/ and apps/iot-edge/data/.
"""

from __future__ import annotations

import csv
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Room counts from edge_gateway_sim.enumerate_rooms()
ROOMS_GU = 8
ROOMS_SCIENCE = 8
ROOMS_ENGINEERING = 6
ROOMS_TOTAL = ROOMS_GU + ROOMS_SCIENCE + ROOMS_ENGINEERING

SHARE_GU = ROOMS_GU / ROOMS_TOTAL
SHARE_SCIENCE = ROOMS_SCIENCE / ROOMS_TOTAL
SHARE_ENGINEERING = ROOMS_ENGINEERING / ROOMS_TOTAL

OUTPUT_PATHS = [
    REPO / "data" / "um6p_hourly_timeline.csv",
    REPO / "apps" / "iot-edge" / "data" / "um6p_hourly_timeline.csv",
]

FIELDNAMES = [
    "year",
    "month",
    "day",
    "hour",
    "date",
    "event_ts",
    "day_of_week",
    "is_weekend",
    "season",
    "academic_term",
    "campus_load_kw",
    "gu_load_kw",
    "science_load_kw",
    "engineering_load_kw",
    "temperature_c",
    "relative_humidity_pct",
]


def _season(month: int) -> str:
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    return "autumn"


def _academic_term(month: int) -> str:
    # UM6P academic year roughly Sep–Aug
    return "academic" if month >= 9 or month <= 6 else "break"


def enrich_row(row: dict[str, str]) -> dict[str, str]:
    dt = datetime.strptime(row["date"], "%Y-%m-%d")
    load = float(row["campus_load_kw"])
    month = int(row["month"])
    return {
        "year": row["year"],
        "month": row["month"],
        "day": row["day"],
        "hour": row["hour"],
        "date": row["date"],
        "event_ts": row["event_ts"],
        "day_of_week": dt.strftime("%A"),
        "is_weekend": "1" if dt.weekday() >= 5 else "0",
        "season": _season(month),
        "academic_term": _academic_term(month),
        "campus_load_kw": f"{load:.2f}",
        "gu_load_kw": f"{load * SHARE_GU:.2f}",
        "science_load_kw": f"{load * SHARE_SCIENCE:.2f}",
        "engineering_load_kw": f"{load * SHARE_ENGINEERING:.2f}",
        "temperature_c": row.get("temperature_c", ""),
        "relative_humidity_pct": row.get("relative_humidity_pct", ""),
    }


def find_source() -> Path:
    for p in OUTPUT_PATHS:
        if p.exists():
            return p
    raise FileNotFoundError("um6p_hourly_timeline.csv not found under data/")


def main() -> int:
    source = find_source()
    rows = list(csv.DictReader(source.open(encoding="utf-8")))
    enriched = [enrich_row(r) for r in rows]

    primary = REPO / "data" / "um6p_hourly_timeline.csv"
    primary.parent.mkdir(parents=True, exist_ok=True)
    with primary.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(enriched)

    for dest in OUTPUT_PATHS:
        if dest.resolve() == primary.resolve():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(primary, dest)

    print(f"Enriched {len(enriched)} rows -> {primary}")
    print(f"  GU share {SHARE_GU:.4f} | Science {SHARE_SCIENCE:.4f} | Engineering {SHARE_ENGINEERING:.4f}")
    print(f"  Columns: {', '.join(FIELDNAMES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
