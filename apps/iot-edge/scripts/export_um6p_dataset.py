#!/usr/bin/env python3
"""Export UM6P digital-twin dataset as JSON.

Combines:
  - Real ASHRAE hourly electricity (leak.feather, meter=0)
  - UM6P campus topology + building names
  - Benguerir weather (Open-Meteo CSV)

Example:
    python scripts/export_um6p_dataset.py
    python scripts/export_um6p_dataset.py --full-calendar-years
    python scripts/export_um6p_dataset.py --start-date 2024-09-01 --end-date 2025-08-31
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.campus_um6p import (  # noqa: E402
    ACADEMIC_YEAR,
    ACADEMIC_YEAR_END,
    ACADEMIC_YEAR_START,
    ASHRAE_PATTERN_END,
    ASHRAE_PATTERN_START,
    BENGUERIR_LATITUDE,
    BENGUERIR_LONGITUDE,
    BUILDING_METADATA,
    BUILDING_NAMES,
    CALENDAR_YEARS_END,
    CALENDAR_YEARS_START,
    CAMPUS_CITY,
    CAMPUS_COUNTRY,
    CAMPUS_NAME,
    academic_year_hours,
)
from src.ingestion.edge_gateway_sim import AshraeReplaySource, enumerate_rooms  # noqa: E402

ROOM_ZONE = {
    "R101": "lab", "R102": "office", "R103": "corridor",
    "R201": "classroom", "R202": "classroom", "R205": "classroom",
    "R301": "lab", "R302": "lab",
}


def load_benguerir_weather(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ts = row["timestamp"].strip()
            hour_key = ts[:13] if "T" in ts else f"{ts}T00"
            out[hour_key] = {
                "air_temperature_c": float(row["air_temperature"]) if row.get("air_temperature") else None,
                "relative_humidity_pct": float(row["relative_humidity"]) if row.get("relative_humidity") else None,
                "wind_speed_ms": float(row["wind_speed"]) if row.get("wind_speed") else None,
            }
    return out


def weather_at(weather: dict[str, dict], event_ts: str) -> dict:
    return weather.get(event_ts[:13], {})


def build_temporal_summary(readings: list[dict]) -> dict:
    """Aggregate year / month / day / hour coverage for metadata."""
    from collections import defaultdict

    by_year: dict[int, dict] = defaultdict(lambda: {"months": set(), "days": set(), "hours": 0})
    unique_hours: set[tuple] = set()
    for r in readings:
        y, m, d, h = r["year"], r["month"], r["day"], r["hour"]
        by_year[y]["months"].add(m)
        by_year[y]["days"].add(f"{y:04d}-{m:02d}-{d:02d}")
        unique_hours.add((y, m, d, h))

    years_out = {}
    for y in sorted(by_year):
        years_out[str(y)] = {
            "months": sorted(by_year[y]["months"]),
            "month_count": len(by_year[y]["months"]),
            "day_count": len(by_year[y]["days"]),
            "hour_count": sum(1 for uh in unique_hours if uh[0] == y),
        }
    return {
        "years": sorted(by_year.keys()),
        "total_unique_hours": len(unique_hours),
        "total_unique_days": len({(y, m, d) for y, m, d, _ in unique_hours}),
        "by_year": years_out,
    }


def write_hourly_timeline_csv(readings: list[dict], path: Path) -> int:
    """One row per hour — campus + real per-building sums from ASHRAE room power."""
    from datetime import datetime as dt

    buckets: dict[str, dict] = {}
    for r in readings:
        ts = r["event_ts"]
        if ts not in buckets:
            month = int(r["month"])
            day_dt = dt.strptime(r["date"], "%Y-%m-%d")
            buckets[ts] = {
                "year": r["year"],
                "month": r["month"],
                "day": r["day"],
                "hour": r["hour"],
                "date": r["date"],
                "event_ts": ts,
                "day_of_week": day_dt.strftime("%A"),
                "is_weekend": "1" if day_dt.weekday() >= 5 else "0",
                "season": (
                    "winter" if month in (12, 1, 2) else
                    "spring" if month in (3, 4, 5) else
                    "summer" if month in (6, 7, 8) else
                    "autumn"
                ),
                "academic_term": "academic" if month >= 9 or month <= 6 else "break",
                "temperature_c": r.get("temperature_c"),
                "relative_humidity_pct": r.get("relative_humidity_pct"),
                "campus": 0.0,
                "gu": 0.0,
                "sci": 0.0,
                "eng": 0.0,
            }
        power_kw = float(r.get("power_kw") or 0.0)
        bucket = buckets[ts]
        bucket["campus"] += power_kw
        building_id = r.get("building_id", "")
        if building_id == "BLD-MAIN":
            bucket["gu"] += power_kw
        elif building_id == "BLD-SCI":
            bucket["sci"] += power_kw
        elif building_id == "BLD-ENG":
            bucket["eng"] += power_kw

    rows: list[dict] = []
    for ts in sorted(buckets):
        b = buckets[ts]
        rows.append({
            "year": b["year"],
            "month": b["month"],
            "day": b["day"],
            "hour": b["hour"],
            "date": b["date"],
            "event_ts": ts,
            "day_of_week": b["day_of_week"],
            "is_weekend": b["is_weekend"],
            "season": b["season"],
            "academic_term": b["academic_term"],
            "campus_load_kw": round(b["campus"], 2),
            "gu_load_kw": round(b["gu"], 2),
            "science_load_kw": round(b["sci"], 2),
            "engineering_load_kw": round(b["eng"], 2),
            "temperature_c": b.get("temperature_c"),
            "relative_humidity_pct": b.get("relative_humidity_pct"),
        })
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def build_dataset(
    start_date: str,
    end_date: str,
    max_steps: int,
    leak_path: str | None,
    weather_path: Path,
) -> dict:
    rooms = enumerate_rooms()
    source = AshraeReplaySource(
        rooms=rooms,
        max_steps=max_steps,
        start_date=start_date,
        leak_path=leak_path,
        use_real_weather=False,
    )
    weather = load_benguerir_weather(weather_path)

    buildings = []
    for bid, meta in BUILDING_METADATA.items():
        buildings.append({
            "building_id": bid,
            "building_name": meta["building_name"],
            "surface_area_m2": meta["surface_area_m2"],
            "orientation": meta["orientation"],
            "hvac_model": meta["hvac_model"],
            "year_built": meta["year_built"],
        })

    room_records = []
    for building, floor, room in rooms:
        ashrae_id = source.building_for_room.get((building, floor, room))
        room_records.append({
            "room_full_id": f"{building}/{room}",
            "room_id": room,
            "building_id": building,
            "building_name": BUILDING_NAMES.get(building, building),
            "floor_id": floor,
            "zone_type": ROOM_ZONE.get(room, "room"),
            "ashrae_building_id": ashrae_id,
        })

    weather_hourly = []
    readings = []
    for step in range(max_steps):
        ts = source.timestamp_at(step)
        event_ts = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        w = weather_at(weather, event_ts)
        if w:
            weather_hourly.append({"event_ts": event_ts, **w})

        campus_load = 0.0
        hour_rows = []
        for r_idx, (building, floor, room) in enumerate(rooms):
            power_kw = round(float(source.power_at(r_idx, step)), 4)
            temp = source.temperature_at(r_idx, step)
            campus_load += power_kw
            hour_rows.append({
                "event_ts": event_ts,
                "year": ts.year,
                "month": ts.month,
                "day": ts.day,
                "hour": ts.hour,
                "date": ts.strftime("%Y-%m-%d"),
                "building_id": building,
                "building_name": BUILDING_NAMES.get(building, building),
                "floor_id": floor,
                "room_id": room,
                "room_full_id": f"{building}/{room}",
                "power_kw": power_kw,
                "temperature_c": round(float(temp), 2) if temp is not None else w.get("air_temperature_c"),
                "relative_humidity_pct": w.get("relative_humidity_pct"),
                "wind_speed_ms": w.get("wind_speed_ms"),
                "ashrae_building_id": source.building_for_room.get((building, floor, room)),
                "occupancy_estimate": max(0, min(60, int(power_kw * 2))) if power_kw == power_kw else 0,
            })
        for row in hour_rows:
            row["campus_load_kw"] = round(campus_load, 2)
            readings.append(row)

    temporal = build_temporal_summary(readings)

    return {
        "dataset": "um6p_digital_twin",
        "version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metadata": {
            "campus": CAMPUS_NAME,
            "city": CAMPUS_CITY,
            "country": CAMPUS_COUNTRY,
            "coordinates": {"latitude": BENGUERIR_LATITUDE, "longitude": BENGUERIR_LONGITUDE},
            "description": (
                "Digital twin dataset for UM6P Benguerir smart campus. "
                "Electricity readings are real ASHRAE GEPIII meter data (meter=0) "
                "mapped 1:1 to campus rooms. Weather from Open-Meteo Benguerir."
            ),
            "power_data_source": "ASHRAE Great Energy Predictor III (leak.feather)",
            "weather_data_source": "Open-Meteo Historical API (Benguerir)",
            "academic_year": ACADEMIC_YEAR,
            "start_date": start_date,
            "end_date": end_date,
            "ashrae_pattern_start": ASHRAE_PATTERN_START,
            "ashrae_pattern_end": ASHRAE_PATTERN_END,
            "frequency": "hourly",
            "steps": max_steps,
            "days": max_steps // 24,
            "room_count": len(rooms),
            "reading_count": len(readings),
            "temporal_coverage": temporal,
            "leak_path": str(source.leak_path),
            "weather_path": str(weather_path) if weather_path.exists() else None,
        },
        "buildings": buildings,
        "rooms": room_records,
        "weather_hourly": weather_hourly,
        "readings": readings,
    }


def fetch_weather_range(start: str, end: str, output: Path) -> None:
    """Fetch Benguerir weather in ~90-day chunks (Open-Meteo archive limits)."""
    import subprocess
    from datetime import datetime as dt, timedelta

    start_dt = dt.strptime(start, "%Y-%m-%d")
    end_dt = dt.strptime(end, "%Y-%m-%d")
    chunk_days = 90
    cursor = start_dt
    first = True
    while cursor <= end_dt:
        chunk_end = min(cursor + timedelta(days=chunk_days - 1), end_dt)
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "fetch_benguerir_weather.py"),
            "--start", cursor.strftime("%Y-%m-%d"),
            "--end", chunk_end.strftime("%Y-%m-%d"),
            "--output", str(output),
        ]
        if not first:
            cmd.append("--append")
        subprocess.run(cmd, check=True)
        first = False
        cursor = chunk_end + timedelta(days=1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export UM6P digital twin JSON dataset")
    parser.add_argument("--start-date", default=os.getenv("SIM_START_DATE", ACADEMIC_YEAR_START))
    parser.add_argument("--end-date", default=os.getenv("SIM_END_DATE", ACADEMIC_YEAR_END))
    parser.add_argument(
        "--full-calendar-years",
        action="store_true",
        help=f"Export all of 2024+2025: {CALENDAR_YEARS_START} -> {CALENDAR_YEARS_END}",
    )
    parser.add_argument(
        "--full-academic-year",
        action="store_true",
        help=f"Export {ACADEMIC_YEAR_START} -> {ACADEMIC_YEAR_END} ({academic_year_hours()} hours)",
    )
    parser.add_argument("--compact-json", action="store_true", help="No indent (smaller file for large exports)")
    parser.add_argument(
        "--skip-weather-fetch",
        action="store_true",
        help="Use existing weather CSV only (no Open-Meteo download)",
    )
    parser.add_argument(
        "--timeline-only",
        action="store_true",
        help="Write um6p_hourly_timeline.csv only (skip large JSON export)",
    )
    parser.add_argument("--days", type=int, default=None, help="Optional: limit to N days from start-date")
    parser.add_argument("--hours", type=int, default=None, help="Override total hourly steps")
    parser.add_argument("--leak-path", default=os.getenv("ASHRAE_LEAK_PATH"))
    parser.add_argument(
        "--weather-path",
        default=str(ROOT / "data" / "weather_benguerir.csv"),
    )
    parser.add_argument(
        "--output",
        default=str(ROOT / "data" / "um6p_digital_twin.json"),
    )
    args = parser.parse_args()

    if args.full_calendar_years:
        args.start_date = CALENDAR_YEARS_START
        args.end_date = CALENDAR_YEARS_END
        args.compact_json = True
    elif args.full_academic_year:
        args.start_date = ACADEMIC_YEAR_START
        args.end_date = ACADEMIC_YEAR_END

    if args.hours:
        max_steps = args.hours
    elif args.days:
        max_steps = args.days * 24
    else:
        from datetime import datetime as dt

        start_dt = dt.strptime(args.start_date, "%Y-%m-%d")
        end_dt = dt.strptime(args.end_date, "%Y-%m-%d")
        max_steps = (end_dt - start_dt).days * 24 + 24

    weather_path = Path(args.weather_path)

    if args.skip_weather_fetch:
        print(f"Using existing weather file: {weather_path} (skip fetch)")
    else:
        print(f"Fetching Benguerir weather {args.start_date} to {args.end_date}...")
        fetch_weather_range(args.start_date, args.end_date, weather_path)

    print(
        f"Building dataset: {max_steps} hours ({max_steps // 24} days) "
        f"from {args.start_date} to {args.end_date} (academic year {ACADEMIC_YEAR})..."
    )
    payload = build_dataset(args.start_date, args.end_date, max_steps, args.leak_path, weather_path)

    out = Path(args.output)
    timeline_csv = out.with_name("um6p_hourly_timeline.csv")
    n_hours = write_hourly_timeline_csv(payload["readings"], timeline_csv)

    if not args.timeline_only:
        out.parent.mkdir(parents=True, exist_ok=True)
        indent = None if args.compact_json else 2
        with out.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=indent)
        size_mb = out.stat().st_size / (1024 * 1024)
        print(f"Wrote {out} ({size_mb:.2f} MB, {payload['metadata']['reading_count']} readings)")

    repo_root = ROOT.parent.parent
    repo_csv = repo_root / "data" / "um6p_hourly_timeline.csv"
    repo_csv.parent.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copy2(timeline_csv, repo_csv)

    tc = payload["metadata"]["temporal_coverage"]
    print(f"Wrote {timeline_csv} ({n_hours} hourly rows — ASHRAE building aggregates)")
    print(f"Synced {repo_csv}")
    print(f"Years: {tc['years']} | days: {tc['total_unique_days']} | hours: {tc['total_unique_hours']}")
    for y, info in tc["by_year"].items():
        print(f"  {y}: {info['month_count']} months, {info['day_count']} days, {info['hour_count']} hours")


if __name__ == "__main__":
    main()
