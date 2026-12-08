# UM6P Digital Twin — Data Logic

## What this dataset is (and is not)

| | |
|---|---|
| **Is** | Digital twin for UM6P Benguerir — real consumption *patterns*, local weather, campus labels |
| **Is not** | Real UM6P smart-meter exports (no campus meter access) |

---

## Logic flow

```
ASHRAE 2016-2018 (real meter readings, 431 buildings)
        │
        ▼  pick 22 best buildings → 1 per room
        │
        ▼  hourly series, scaled to ~10 kW median per room
        │
        ▼  CYCLE index: step % len(ashrae_hours)  ← patterns repeat across long timeline
        │
        ▼  RELABEL timestamps → 2024-01-01 … 2025-12-31  (display dates)
        │
Open-Meteo Benguerir weather ──► aligned on same hourly timeline (real 2024-2025 weather)
        │
        ▼
UM6P metadata (GU, School of Science, School of Engineering, 22 rooms)
        │
        ▼
JSON readings + CSV hourly timeline
```

---

## Time fields (every reading)

Each row in `um6p_digital_twin.json` → `readings[]`:

| Field | Logic |
|-------|--------|
| `year`, `month`, `day`, `hour` | Parsed from **simulated** campus date (2024–2025) |
| `date` | `YYYY-MM-DD` |
| `event_ts` | ISO UTC, hourly steps |
| `power_kw` | ASHRAE meter=0 for mapped building, scaled to room kW |
| `campus_load_kw` | Sum of 22 rooms at that hour |
| `temperature_c`, `humidity`, `wind` | Open-Meteo Benguerir at `event_ts` |
| `building_id`, `room_id` | UM6P topology (MQTT-stable IDs) |
| `ashrae_building_id` | Source ASHRAE building (traceability) |

---

## Coverage (current export)

| Scope | Start | End | Hours | Readings |
|-------|-------|-----|-------|----------|
| **Full calendar** (`--full-calendar-years`) | 2024-01-01 | 2025-12-31 | 17,544 | 385,968 |
| **Academic year** (`--full-academic-year`) | 2024-09-01 | 2025-08-31 | 8,760 | 192,720 |
| **Demo replay** (MQTT) | 2024-11-15 | +24 h | 24 | 528 |

---

## Files

| File | Content |
|------|---------|
| `data/um6p_digital_twin.json` | Full JSON: metadata, buildings, rooms, all readings |
| `data/um6p_hourly_timeline.csv` | 1 row/hour — **best for Excel** (year, month, day, hour, campus load) |
| `metadata.temporal_coverage` | Summary: years, days, hours per year |

---

## Room → building map

| Building ID | Display name | Rooms |
|-------------|--------------|-------|
| `BLD-MAIN` | GU — Bâtiment Central | R101–R103, R201–R202, R205, … |
| `BLD-SCI` | School of Science | labs |
| `BLD-ENG` | School of Engineering | workshops / labs |

22 rooms total, 4 sensors per room in MQTT replay (`power_kwh`, `temperature_c`, …).

---

## Why power patterns don’t match calendar season literally

ASHRAE data is **2016–2018** (US buildings). We **cycle** those hourly curves onto **2024–2025** labels so:

- Long exports (2 years) stay varied (not flat after 3 ASHRAE years)
- Weather **does** match Benguerir 2024–2025 (real Open-Meteo)
- Soutenance story: *patterns* = ASHRAE, *labels + weather* = UM6P 2024–2025

---

## Re-export

```powershell
cd apps/iot-edge
$env:ASHRAE_LEAK_PATH="C:\Users\MSI\Desktop\PFE_IDEA\data\kaggle_kernel_output\leak.feather"

# Full 2024 + 2025
python scripts/export_um6p_dataset.py --full-calendar-years

# Academic year only
python scripts/export_um6p_dataset.py --full-academic-year
```

---

## Quick checks

```powershell
# First / last hour in CSV
Import-Csv data/um6p_hourly_timeline.csv | Select-Object -First 1
Import-Csv data/um6p_hourly_timeline.csv | Select-Object -Last 1

# Count hours per year
Import-Csv data/um6p_hourly_timeline.csv | Group-Object year | Select-Object Name, Count
```

Expected: **8784** rows for 2024, **8760** for 2025.
