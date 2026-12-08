"""UM6P Benguerir campus profile for the digital twin.

Internal building IDs (BLD-*) stay stable for MQTT/Kafka topics; display names
map to publicly recognizable UM6P zones for demos and BI layers.
"""

from __future__ import annotations

CAMPUS_NAME = "UM6P Benguerir"
CAMPUS_CITY = "Benguerir"
CAMPUS_COUNTRY = "Morocco"

# Approximate coordinates — UM6P Benguerir campus
BENGUERIR_LATITUDE = 32.22
BENGUERIR_LONGITUDE = -7.93

BUILDING_NAMES: dict[str, str] = {
    "BLD-MAIN": "GU — Bâtiment Central (Administration & Cours)",
    "BLD-SCI": "School of Science — Laboratoires",
    "BLD-ENG": "School of Engineering — Ateliers & Labs",
}

BUILDING_METADATA: dict[str, dict[str, str | float | int]] = {
    "BLD-MAIN": {
        "building_name": BUILDING_NAMES["BLD-MAIN"],
        "surface_area_m2": 5200.0,
        "orientation": "South",
        "hvac_model": "Carrier-30XA",
        "year_built": 2020,
    },
    "BLD-SCI": {
        "building_name": BUILDING_NAMES["BLD-SCI"],
        "surface_area_m2": 3800.0,
        "orientation": "North",
        "hvac_model": "Daikin-VRV",
        "year_built": 2018,
    },
    "BLD-ENG": {
        "building_name": BUILDING_NAMES["BLD-ENG"],
        "surface_area_m2": 4100.0,
        "orientation": "East",
        "hvac_model": "Trane-CVHE",
        "year_built": 2019,
    },
}

# Academic year 2024-2025 — full hourly digital twin window.
ACADEMIC_YEAR = "2024-2025"
ACADEMIC_YEAR_START = "2024-09-01"
ACADEMIC_YEAR_END = "2025-08-31"

# Full calendar years 2024 + 2025 (every day, every hour).
CALENDAR_YEARS_START = "2024-01-01"
CALENDAR_YEARS_END = "2025-12-31"

# Short demo slice (MQTT replay); full export uses ACADEMIC_YEAR_* above.
DEMO_START_DATE = "2024-11-15"
DEMO_MAX_STEPS = 24
DEMO_INTERVAL_SECONDS = 2.0

# ASHRAE meter history (2016-2018) — consumption patterns cycle across the twin timeline.
ASHRAE_PATTERN_START = "2016-01-01"
ASHRAE_PATTERN_END = "2018-12-31"


def academic_year_hours(start: str = ACADEMIC_YEAR_START, end: str = ACADEMIC_YEAR_END) -> int:
    """Inclusive hourly step count between two YYYY-MM-DD dates."""
    from datetime import datetime, timedelta

    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    days = (e - s).days + 1
    return days * 24

from src.config.repo_paths import benguerir_weather_path as _benguerir_weather_path


def benguerir_weather_candidates() -> list[str]:
    """Legacy list for callers that iterate string paths."""
    p = _benguerir_weather_path()
    if p:
        return [str(p)]
    return [
        "data/weather_benguerir.csv",
        "apps/iot-edge/data/weather_benguerir.csv",
    ]


BENGUERIR_WEATHER_CANDIDATES = benguerir_weather_candidates()
