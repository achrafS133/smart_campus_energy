# Corrélation des features avec la charge campus (Gold, 23 features)

Source : `apps\ml-api\pipeline_2_ai\artifacts\um6p\gold\um6p_gold_features.parquet` · 13,993 lignes · fenêtre opérationnelle post-filtre outage.

Toutes les 23 features du contrat `UM6P_FORECAST_FEATURES` sont présentes.

| Feature | Label FR | r (Pearson) | Interprétation |
|---------|----------|-------------|----------------|
| `hour_sin` | Heure (sin) | -0.315 | Faible corrélation négative — cycle horaire. |
| `hour_cos` | Heure (cos) | +0.458 | Modérée corrélation positive — cycle horaire. |
| `dow_sin` | Jour sem. (sin) | -0.145 | Négligeable corrélation négative — cycle hebdomadaire. |
| `dow_cos` | Jour sem. (cos) | +0.119 | Négligeable corrélation positive — cycle hebdomadaire. |
| `month_sin` | Mois (sin) | -0.357 | Modérée corrélation négative — saisonnalité mensuelle. |
| `month_cos` | Mois (cos) | +0.067 | Négligeable corrélation positive — saisonnalité mensuelle. |
| `doy_sin` | Jour année (sin) | -0.388 | Modérée corrélation négative — saisonnalité annuelle. |
| `doy_cos` | Jour année (cos) | -0.021 | Négligeable corrélation négative — saisonnalité annuelle. |
| `is_weekend` | Week-end | +0.112 | Négligeable corrélation positive — activité réduite le week-end. |
| `is_break` | Pause | +0.200 | Faible corrélation positive — vacances / pause académique. |
| `load_lag_1h` | Lag 1 h | +0.934 | Très forte corrélation positive — inertie immédiate de la charge. |
| `load_lag_24h` | Lag 24 h | +0.897 | Très forte corrélation positive — profil journalier récurrent. |
| `load_lag_168h` | Lag 168 h | +0.765 | Forte corrélation positive — profil hebdomadaire récurrent. |
| `rolling_mean_24h` | Moy. gliss. 24 h | +0.689 | Forte corrélation positive — niveau moyen récent. |
| `rolling_std_24h` | Écart-type 24 h | +0.100 | Négligeable corrélation positive — variabilité intra-journalière. |
| `rolling_mean_168h` | Moy. gliss. 168 h | +0.589 | Modérée corrélation positive — niveau moyen hebdomadaire. |
| `temperature_c` | Température | +0.082 | Négligeable corrélation positive — effet météo sur la consommation. |
| `relative_humidity_pct` | Humidité | +0.066 | Négligeable corrélation positive — confort thermique / climatisation. |
| `temp_x_hour` | Temp. × heure | +0.216 | Faible corrélation positive — interaction température × moment de la journée. |
| `HDD` | HDD (chauffage) | -0.146 | Négligeable corrélation négative — besoins de chauffage (froid). |
| `CDD` | CDD (clim.) | +0.034 | Négligeable corrélation positive — besoins de climatisation (chaleur). |
| `temp_x_humidity` | Temp. × humidité | +0.255 | Faible corrélation positive — interaction température × humidité. |
| `wind_speed` | Vitesse vent | +0.157 | Faible corrélation positive — refroidissement éolien / ventilation. |

## Top corrélations avec `campus_load_kw`

### Top 5 positives

- **Lag 1 h** (`load_lag_1h`) : r = +0.934
- **Lag 24 h** (`load_lag_24h`) : r = +0.897
- **Lag 168 h** (`load_lag_168h`) : r = +0.765
- **Moy. gliss. 24 h** (`rolling_mean_24h`) : r = +0.689
- **Moy. gliss. 168 h** (`rolling_mean_168h`) : r = +0.589

### Top 5 négatives

- **Jour année (sin)** (`doy_sin`) : r = -0.388
- **Mois (sin)** (`month_sin`) : r = -0.357
- **Heure (sin)** (`hour_sin`) : r = -0.315
- **HDD (chauffage)** (`HDD`) : r = -0.146
- **Jour sem. (sin)** (`dow_sin`) : r = -0.145
