#!/usr/bin/env python3
"""Download hourly Benguerir weather from Open-Meteo (free, no API key).

Example — one demo day:
    python scripts/fetch_benguerir_weather.py --start 2017-03-15 --end 2017-03-15

Example — full ASHRAE overlap window:
    python scripts/fetch_benguerir_weather.py --start 2016-01-01 --end 2018-12-31
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config.campus_um6p import BENGUERIR_LATITUDE, BENGUERIR_LONGITUDE, CAMPUS_NAME

OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"


def fetch(start: str, end: str, lat: float, lon: float) -> dict:
    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "start_date": start,
            "end_date": end,
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "timezone": "UTC",
        }
    )
    url = f"{OPEN_METEO_ARCHIVE}?{params}"
    with urllib.request.urlopen(url, timeout=120) as resp:
        return json.loads(resp.read().decode())


def write_csv(payload: dict, out_path: Path, append: bool = False) -> int:
    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    humidity = hourly.get("relative_humidity_2m", [])
    wind = hourly.get("wind_speed_10m", [])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append and out_path.exists() else "w"
    with out_path.open(mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if mode == "w":
            writer.writerow(["timestamp", "air_temperature", "relative_humidity", "wind_speed"])
        for i, ts in enumerate(times):
            writer.writerow([
                ts if "T" in ts else f"{ts}T00:00:00",
                temps[i] if i < len(temps) else "",
                humidity[i] if i < len(humidity) else "",
                wind[i] if i < len(wind) else "",
            ])
    return len(times)


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Fetch Open-Meteo weather for {CAMPUS_NAME}")
    parser.add_argument("--start", required=True, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="End date YYYY-MM-DD")
    parser.add_argument(
        "--output",
        default=str(ROOT / "data" / "weather_benguerir.csv"),
        help="Output CSV path",
    )
    parser.add_argument("--lat", type=float, default=BENGUERIR_LATITUDE)
    parser.add_argument("--lon", type=float, default=BENGUERIR_LONGITUDE)
    parser.add_argument("--append", action="store_true", help="Append rows to existing CSV")
    args = parser.parse_args()

    print(f"Fetching {CAMPUS_NAME} weather {args.start} to {args.end} ...")
    data = fetch(args.start, args.end, args.lat, args.lon)
    out = Path(args.output)
    n = write_csv(data, out, append=args.append)
    print(f"Wrote {n} hourly rows -> {out}")


if __name__ == "__main__":
    main()
