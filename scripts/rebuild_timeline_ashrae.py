#!/usr/bin/env python3
"""Rebuild um6p_hourly_timeline.csv from leak.feather with real per-building ASHRAE loads."""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
IOT = REPO / "apps" / "iot-edge"
sys.path.insert(0, str(IOT))

from src.config.campus_um6p import CALENDAR_YEARS_END, CALENDAR_YEARS_START  # noqa: E402
from scripts.export_um6p_dataset import build_dataset, write_hourly_timeline_csv  # noqa: E402

OUTPUTS = [
    REPO / "data" / "um6p_hourly_timeline.csv",
    IOT / "data" / "um6p_hourly_timeline.csv",
]


def _load_weather_lookup(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    if not path.exists():
        return {}
    lookup: dict[tuple[str, str], dict[str, str]] = {}
    with path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            key = (row.get("date", ""), str(row.get("hour", "")))
            lookup[key] = row
    return lookup


def _merge_weather(rows: list[dict], lookup: dict[tuple[str, str], dict[str, str]]) -> None:
    for row in rows:
        old = lookup.get((row["date"], str(row["hour"])))
        if not old:
            continue
        if old.get("temperature_c") not in (None, ""):
            row["temperature_c"] = old["temperature_c"]
        if old.get("relative_humidity_pct") not in (None, ""):
            row["relative_humidity_pct"] = old["relative_humidity_pct"]


def _write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    leak = os.getenv(
        "ASHRAE_LEAK_PATH",
        str(REPO / "data" / "kaggle_kernel_output" / "leak.feather"),
    )
    if not Path(leak).exists():
        leak = str(REPO / "data" / "leak.feather")
    if not Path(leak).exists():
        print("leak.feather not found", file=sys.stderr)
        return 1

    prior = _load_weather_lookup(OUTPUTS[0])
    weather_path = IOT / "data" / "weather_benguerir.csv"

    print(f"ASHRAE leak: {leak}")
    print(f"Timeline: {CALENDAR_YEARS_START} -> {CALENDAR_YEARS_END}")
    payload = build_dataset(
        CALENDAR_YEARS_START,
        CALENDAR_YEARS_END,
        max_steps=17544,
        leak_path=leak,
        weather_path=weather_path,
    )

    tmp = IOT / "data" / "_um6p_hourly_timeline_build.csv"
    n_hours = write_hourly_timeline_csv(payload["readings"], tmp)

    rows = list(csv.DictReader(tmp.open(encoding="utf-8")))
    _merge_weather(rows, prior)

    for out in OUTPUTS:
        _write_rows(out, rows)
        print(f"Wrote {out} ({n_hours} rows, ASHRAE per-building loads)")

    sample = next(r for r in rows if r["date"] == "2025-02-15" and r["hour"] == "12")
    campus = float(sample["campus_load_kw"])
    gu = float(sample["gu_load_kw"])
    ratio = gu / campus if campus else 0
    prop = 8 / 22
    print(f"Sample 2025-02-15 12h: campus={campus} GU={gu} ratio={ratio:.3f} (proportional would be {prop:.3f})")
    tmp.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
