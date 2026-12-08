# UM6P digital twin (jumeau numérique)

Not real UM6P meter readings. Campus proxy for PFE demos / dashboards.

| Layer | Source |
|-------|--------|
| Electrical load profiles | ASHRAE Great Energy Predictor III (hourly, meter=0), mapped to campus rooms |
| Calendar | Redated to **2024-01-01 → 2025-12-31** (17 544 hours) |
| Weather | **Open-Meteo** archive, Benguerir (32.22, −7.93) |

## Files

- `um6p_hourly_timeline.csv` — campus / building hourly loads + Benguerir weather
- `weather_benguerir.csv` — Open-Meteo hourly temperature, humidity, wind
- `apps/iot-edge/data/` — same exports (IoT sim root)

## Rebuild

```powershell
cd apps/iot-edge
$env:ASHRAE_LEAK_PATH = "..\..\data\leak.feather"
python scripts/export_um6p_dataset.py --full-calendar-years --timeline-only
```

Requires `data/leak.feather` (ASHRAE leak table). No Open-Meteo API key.

## How to cite (mémoire / soutenance)

> Jumeau numérique UM6P Benguerir : chroniques de charge issues d’ASHRAE GEP III,
> projetées sur 2024–2025, associées à la météo réelle Open-Meteo (Benguerir).
> Pas d’accès aux compteurs campus à la date du dépôt.
