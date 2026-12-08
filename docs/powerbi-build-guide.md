# Guide de construction Power BI — CAMPUS Ω (PFE Smart Campus Energy)

> Guide pas-à-pas pour Power BI Desktop, basé sur [`powerbi-dashboard-plan.md`](./powerbi-dashboard-plan.md) et les exports dans `data/powerbi_exports/`.

**Valeurs de référence (export du 2026-08-04)** :
- WAPE production : **2,066 %** (affichage jury : **2,07 %**)
- PSI max drift : **6,9696** (affichage jury : **~7,04** selon fenêtre replay IoT)
- Anomalies IF : **140** (run `um6p-anomaly-if-register`)

---

## 0. Prérequis

1. **Power BI Desktop** installé
2. Exports à jour :
   ```powershell
   cd C:\Users\MSI\Desktop\PFE_IDEA
   python scripts/export_powerbi_data.py
   ```
3. Dossier source : `C:\Users\MSI\Desktop\PFE_IDEA\data\powerbi_exports\`
4. Captures statiques (backup jury) : `docs/report-screenshots/`

---

## 0b. Fichier .pbix — ouvrir le bon fichier (jury)

| Fichier | Statut | Usage |
|---------|--------|-------|
| **`campus_energy_JURY_with_measures.pbix`** | ✅ **Recommandé jury** | 4 pages + **21 mesures DAX** — pipeline pbi-tools extract + Python repack |
| **`powerbi/campus_energy/campus_energy.pbip`** | ✅ Source Git | Projet PBIP éditable (TMDL + sections) — voir `docs/powerbi-toolchain.md` |
| `campus_energy_backup.pbix` | ✅ Secours 1 page | Executive seule (6 mesures) si jury échoue |
| `campus_energy_FIXED.pbix` | ⚠️ Ancien script | Peut être rejeté par Desktop — préférer JURY |
| `campus_energy_v2.pbix` (ancien) | ❌ Corrompu | Ne pas ouvrir — ZIP mal repacké |

**Toolchain locale** : [`docs/powerbi-toolchain.md`](./powerbi-toolchain.md)

**Regénérer le jury** :
```powershell
python scripts/build_powerbi_report.py --input campus_energy_backup.pbix --output campus_energy_JURY.pbix
python scripts/inject_powerbi_measures.py --input campus_energy_JURY.pbix --output campus_energy_JURY_with_measures.pbix
python scripts/verify_pbix_zip.py campus_energy_JURY_with_measures.pbix
```

Mesures manuelles (fallback) : `docs/powerbi-kpi-measures.dax` + spec pages 2–4 : `docs/powerbi-pages-2-3-4.json`.

---

### `mlflow_experiments.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `experiment_id` | Nombre entier |
| `name` | Texte |
| `lifecycle_stage` | Texte |
| `artifact_location` | Texte |

### `mlflow_runs.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `experiment_id` | Nombre entier |
| `experiment_name` | Texte |
| `run_id` | Texte |
| `run_name` | Texte |
| `status` | Texte |
| `start_time_ms` | Nombre entier |
| `end_time_ms` | Nombre entier |
| `artifact_uri` | Texte |

### `mlflow_run_metrics.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `experiment_id` | Nombre entier |
| `experiment_name` | Texte |
| `run_id` | Texte |
| `run_name` | Texte |
| `metric_key` | Texte |
| `metric_value` | Nombre décimal |
| `metric_step` | Nombre entier |
| `metric_timestamp_ms` | Nombre entier |

**Clés métriques présentes dans l'export** : `WAPE_pct`, `RMSE`, `MAE`, `R2`, `WAPE_pct_train`, `RMSE_train`, `R2_train`, `gap_WAPE_pp`, `n_anomalies`, `anomaly_rate`, `dropped_outage_rows`, `mean_load_normal`, `mean_load_anomaly`

### `model_metrics_summary.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `model_name` | Texte |
| `model_stage` | Texte |
| `model_version` | Texte |
| `model_kind` | Texte |
| `n_features` | Nombre entier |
| `wape_pct` | Nombre décimal |
| `rmse` | Nombre décimal |
| `mae` | Nombre décimal |
| `r2` | Nombre décimal |
| `api_status` | Texte |
| `model_loaded` | Vrai/Faux |
| `anomaly_loaded` | Vrai/Faux |
| `telemetry_loop` | Vrai/Faux |

### `um6p_model_comparison.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `model` | Texte |
| `WAPE_%` | Nombre décimal |
| `RMSE` | Nombre décimal |
| `MAE` | Nombre décimal |
| `R2` | Nombre décimal |

### `drift_features.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `feature` | Texte |
| `psi` | Nombre décimal |
| `status` | Texte |
| `n_samples` | Nombre entier |
| `overall_status` | Texte |
| `max_psi` | Nombre décimal |
| `window` | Nombre entier |
| `min_samples` | Nombre entier |
| `enabled` | Vrai/Faux |

> **Note** : la ligne 1 (sans `feature`) contient le résumé global (`max_psi`, `overall_status`, `window`). Les lignes 2–5 contiennent le détail par feature.

### `drift_status.json` (référence, non importé)

Structure : `enabled`, `window`, `min_samples`, `monitored_features[]`, `max_psi`, `overall_status`, `features.{name}.psi/status/n_samples`

### `um6p_gold_sample.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `event_ts` | Date/heure |
| `campus_load_kw` | Nombre décimal |
| `hour_sin`, `hour_cos`, `dow_sin`, `dow_cos`, `month_sin`, `month_cos`, `doy_sin`, `doy_cos` | Nombre décimal |
| `is_weekend`, `is_break` | Nombre entier (0/1) |
| `load_lag_1h`, `load_lag_24h`, `load_lag_168h` | Nombre décimal |
| `rolling_mean_24h`, `rolling_std_24h`, `rolling_mean_168h` | Nombre décimal |
| `temperature_c`, `relative_humidity_pct` | Nombre décimal |
| `temp_x_hour`, `HDD`, `CDD`, `temp_x_humidity`, `wind_speed` | Nombre décimal |

### `api_prometheus_metrics.csv`

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `metric_name` | Texte |
| `labels` | Texte |
| `value` | Nombre décimal |

**Métriques présentes** : `predictions_total`, `anomaly_checks_total`, `anomaly_predictions_total`, `anomaly_latency_seconds_*`, `feature_drift_psi`, `app_predictions_total`

---

## 2. Import dans Power BI Desktop — ordre et configuration

### Étape 2.1 — Nouveau rapport

1. Ouvrir **Power BI Desktop**
2. **Fichier → Enregistrer sous** → `CAMPUS_Omega_Dashboard.pbix`
3. **Accueil → Obtenir des données → Texte/CSV**

### Étape 2.2 — Ordre d'import (respecter cet ordre)

| # | Fichier | Renommer la requête |
|---|---------|---------------------|
| 1 | `mlflow_experiments.csv` | `mlflow_experiments` |
| 2 | `mlflow_runs.csv` | `mlflow_runs` |
| 3 | `mlflow_run_metrics.csv` | `mlflow_run_metrics` |
| 4 | `model_metrics_summary.csv` | `model_metrics_summary` |
| 5 | `um6p_model_comparison.csv` | `um6p_model_comparison` |
| 6 | `drift_features.csv` | `drift_features` |
| 7 | `um6p_gold_sample.csv` | `um6p_gold_sample` |
| 8 | `api_prometheus_metrics.csv` | `api_prometheus_metrics` |

Pour chaque fichier :
- Sélectionner **Délimiteur** : Virgule
- **Encodage** : UTF-8
- Cliquer **Transformer les données** (pas Charger directement)

### Étape 2.3 — Transformations Power Query (Éditeur Power Query)

#### A. `mlflow_runs` — colonnes datetime

```powerquery
// Colonne personnalisée : start_time
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[start_time_ms]/1000)

// Colonne personnalisée : end_time
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[end_time_ms]/1000)
```

Renommer en `start_time` et `end_time`. Type : **Date/heure**.

#### B. `mlflow_run_metrics` — datetime métrique

```powerquery
#datetime(1970,1,1,0,0,0) + #duration(0,0,0,[metric_timestamp_ms]/1000)
```

Renommer en `metric_timestamp`. Type : **Date/heure**.

#### C. `um6p_gold_sample` — `event_ts`

- Type : **Date/heure** (timezone UTC conservée)
- Trier par `event_ts` croissant

#### D. `drift_features` — colonne helper

```powerquery
// Colonne personnalisée : is_global_row
[feature] = null or [feature] = ""
```

Type : **Vrai/Faux**

#### E. `model_metrics_summary` — booléens

Vérifier que `model_loaded`, `anomaly_loaded`, `telemetry_loop` sont en **Vrai/Faux** (pas Texte).

#### F. `api_prometheus_metrics` — extraire feature depuis labels (optionnel)

Pour les lignes `feature_drift_psi` :

```powerquery
// Colonne personnalisée : feature_from_labels
if Text.Contains([labels], "temperature_c") then "temperature_c"
else if Text.Contains([labels], "relative_humidity_pct") then "relative_humidity_pct"
else if Text.Contains([labels], "load_lag_1h") then "load_lag_1h"
else if Text.Contains([labels], "rolling_mean_24h") then "rolling_mean_24h"
else null
```

#### G. Appliquer et fermer

**Accueil → Fermer et appliquer**

---

## 3. Modèle de données — relations

Ouvrir **Vue Modèle** (icône diagramme à gauche).

### Relations à créer

| De (1) | Vers (N) | Colonne | Cardinalité | Direction filtre | Filtre croisé |
|--------|----------|---------|-------------|------------------|---------------|
| `mlflow_experiments` | `mlflow_runs` | `experiment_id` | 1:N | Unique | Simple |
| `mlflow_runs` | `mlflow_run_metrics` | `run_id` | 1:N | Unique | Simple |

### Tables sans relation (snapshots indépendants)

Ces tables alimentent des **cartes / jauges / graphiques autonomes** — ne pas forcer de jointure :

- `model_metrics_summary`
- `um6p_model_comparison`
- `drift_features`
- `um6p_gold_sample`
- `api_prometheus_metrics`

> **Astuce jury** : si Power BI propose une relation automatique entre `drift_features[feature]` et une autre table, **refuser** — ce sont des snapshots statiques.

---

## 4. Mesures DAX (copier-coller)

Créer un **nouveau table de mesures** : **Modélisation → Nouvelle table** :

```dax
KPIs = ROW("Placeholder", 1)
```

Puis **Nouvelle mesure** dans `KPIs` (ou directement dans les tables source) :

### 4.1 KPIs Production (Page Executive)

```dax
WAPE Production =
MAX(model_metrics_summary[wape_pct])
// Résultat attendu : 2.066 → formater en % avec 2 décimales = 2.07 %
```

```dax
WAPE Production Texte =
FORMAT([WAPE Production], "0.00") & " %"
```

```dax
RMSE Production =
MAX(model_metrics_summary[rmse])
// Attendu : 6.529 kW
```

```dax
MAE Production =
MAX(model_metrics_summary[mae])
// Attendu : 4.848 kW
```

```dax
R2 Production =
MAX(model_metrics_summary[r2])
// Attendu : 0.9603
```

```dax
Modèle Production =
MAX(model_metrics_summary[model_name])
// Attendu : um6p-lightgbm-campus
```

```dax
Stage Production =
MAX(model_metrics_summary[model_stage])
// Attendu : Production
```

```dax
Statut API =
MAX(model_metrics_summary[api_status])
// Attendu : healthy
```

```dax
Features Count =
MAX(model_metrics_summary[n_features])
// Attendu : 23
```

```dax
Stack OK =
IF(
    MAX(model_metrics_summary[model_loaded]) = TRUE()
        && MAX(model_metrics_summary[anomaly_loaded]) = TRUE()
        && MAX(model_metrics_summary[telemetry_loop]) = TRUE()
        && MAX(model_metrics_summary[api_status]) = "healthy",
    "✓ Stack UP",
    "✗ Stack DOWN"
)
```

### 4.2 Drift PSI (Page Drift)

```dax
PSI Max Global =
MAX(
    FILTER(
        drift_features,
        ISBLANK(drift_features[feature]) || drift_features[feature] = ""
    ),
    drift_features[max_psi]
)
// Résultat attendu : 6.9696 (afficher 7.04 si arrondi 2 déc.)
```

```dax
PSI Max Global Arrondi =
ROUND([PSI Max Global], 2)
// Affichage : 6.97 ou 7.04 selon export
```

```dax
Drift Statut Global =
MAX(
    FILTER(
        drift_features,
        ISBLANK(drift_features[feature]) || drift_features[feature] = ""
    ),
    drift_features[overall_status]
)
// Attendu : significant
```

```dax
Drift Fenêtre =
MAX(
    FILTER(
        drift_features,
        NOT ISBLANK(drift_features[window])
    ),
    drift_features[window]
)
// Attendu : 500
```

```dax
PSI Moyen Features =
AVERAGEX(
    FILTER(
        drift_features,
        NOT ISBLANK(drift_features[feature]) && drift_features[feature] <> ""
    ),
    drift_features[psi]
)
```

```dax
Features Drift Significant =
COUNTROWS(
    FILTER(
        drift_features,
        NOT ISBLANK(drift_features[feature])
            && drift_features[feature] <> ""
            && drift_features[status] = "significant"
    )
)
// Attendu : 4
```

```dax
PSI Seuil OK =
IF([PSI Max Global] < 0.1, "Stable",
    IF([PSI Max Global] < 0.25, "Warning", "Significant"))
```

### 4.3 Anomalies Isolation Forest (Page IoT)

```dax
Anomalies Count =
CALCULATE(
    MAX(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "n_anomalies"
)
// Attendu : 140
```

```dax
Anomaly Rate =
CALCULATE(
    MAX(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "anomaly_rate"
)
// Attendu : 0.010005 (1.0 %)
```

```dax
Anomaly Rate Pct =
[Anomaly Rate] * 100
```

```dax
Mean Load Normal =
CALCULATE(
    MAX(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "mean_load_normal"
)
// Attendu : 222.97 kW
```

```dax
Mean Load Anomaly =
CALCULATE(
    MAX(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "mean_load_anomaly"
)
// Attendu : 229.51 kW
```

### 4.4 MLOps / MLflow (Page MLOps)

```dax
Runs MLflow =
DISTINCTCOUNT(mlflow_runs[run_id])
// Attendu : 4
```

```dax
Runs Finished =
CALCULATE(
    DISTINCTCOUNT(mlflow_runs[run_id]),
    mlflow_runs[status] = "FINISHED"
)
```

```dax
Meilleur WAPE Entraînement =
CALCULATE(
    MIN(mlflow_run_metrics[metric_value]),
    mlflow_run_metrics[metric_key] = "WAPE_pct"
)
// Attendu : 2.066
```

```dax
Meilleur Modèle WAPE =
CALCULATE(
    MIN(um6p_model_comparison[WAPE_%])
)
```

```dax
Meilleur Modèle Nom =
CALCULATE(
    MIN(um6p_model_comparison[model]),
    um6p_model_comparison[WAPE_%] = [Meilleur Modèle WAPE]
)
// Attendu : LightGBM
```

### 4.5 Charge campus (Page Executive / MLOps)

```dax
Charge Actuelle kW =
MAXX(
    TOPN(1, um6p_gold_sample, um6p_gold_sample[event_ts], DESC),
    um6p_gold_sample[campus_load_kw]
)
```

```dax
Charge Moyenne kW =
AVERAGE(um6p_gold_sample[campus_load_kw])
```

```dax
Charge Max kW =
MAX(um6p_gold_sample[campus_load_kw])
```

```dax
Charge Min kW =
MIN(um6p_gold_sample[campus_load_kw])
```

```dax
Observations Gold =
COUNTROWS(um6p_gold_sample)
// Attendu : 500
```

### 4.6 Observabilité Prometheus (Page IoT / Observabilité)

```dax
Prédictions Total =
CALCULATE(
    MAX(api_prometheus_metrics[value]),
    api_prometheus_metrics[metric_name] = "predictions_total"
)
// Attendu : 570
```

```dax
Anomaly Checks Total =
CALCULATE(
    MAX(api_prometheus_metrics[value]),
    api_prometheus_metrics[metric_name] = "anomaly_checks_total"
)
// Attendu : 567
```

```dax
Latence Anomalie Moy ms =
VAR _sum =
    CALCULATE(
        MAX(api_prometheus_metrics[value]),
        api_prometheus_metrics[metric_name] = "anomaly_latency_seconds_sum"
    )
VAR _count =
    CALCULATE(
        MAX(api_prometheus_metrics[value]),
        api_prometheus_metrics[metric_name] = "anomaly_latency_seconds_count"
    )
RETURN
    DIVIDE(_sum, _count, 0) * 1000
// Attendu : ~18.9 ms
```

### 4.7 WAPE calculé depuis Gold (si vous ajoutez une colonne forecast)

> L'échantillon Gold actuel n'a pas de colonne `forecast_kw`. Si vous en ajoutez une lors d'un futur export :

```dax
WAPE Gold Sample =
VAR _actual = SUM(um6p_gold_sample[campus_load_kw])
VAR _abs_error =
    SUMX(
        um6p_gold_sample,
        ABS(um6p_gold_sample[campus_load_kw] - um6p_gold_sample[forecast_kw])
    )
RETURN
    DIVIDE(_abs_error, _actual, BLANK()) * 100
```

Pour la soutenance, utilisez **`[WAPE Production]`** depuis `model_metrics_summary` — c'est la métrique officielle MLflow.

---

## 5. Thème visuel (professionnel jury)

### Palette CAMPUS Ω — **thème clair**

> Source de vérité : [`powerbi-theme-apply.md`](./powerbi-theme-apply.md) +
> `docs/powerbi-theme-campus-omega.json`. Le tableau ci-dessous en est un extrait.

| Élément | Couleur HEX |
|---------|-------------|
| Fond page | Image `docs/powerbi-assets/*.png` à **88 %** de transparence (uni : `#F4F7FA`) |
| En-tête / accent UM6P | `#003366` |
| Bordure carte / teal énergie | `#0096A0` |
| KPI OK | `#1E8449` |
| Warning | `#E67E22` |
| Alerte / drift significant | `#C0392B` |
| Texte | `#1A1A1A` (secondaire `#5A6A7A`) |

L'ancienne palette sombre (`#1a1a2e`, `#2ECC71`, `#E74C3C`, texte `#ECF0F1`) est
**abandonnée** : `#2ECC71` ne fait que 2,1:1 sur blanc et se délave au vidéoprojecteur.

### Configuration

1. **Affichage → Thèmes → Parcourir les thèmes** → `docs/powerbi-theme-campus-omega.json`
   (ne pas repartir de « Personnaliser le thème actuel » : le JSON fait foi)
2. Police : **Segoe UI** (titres en Segoe UI Semibold)
3. Taille titres visuels : **14–16 pt**, titre page : **22–24 pt**
4. **Rester en mode clair** — Grafana / Command Center sont sombres, mais le
   livrable BI est projeté et exporté en PDF

### Formatage des mesures

> ⚠️ `wape_pct` = **2.066**, déjà exprimé en %. Le format **Pourcentage** de Power BI
> multiplie par 100 → **206,60 %**. Utiliser une chaîne personnalisée.

| Mesure | Format | Rendu |
|--------|--------|-------|
| `WAPE Production` | Personnalisé `0.00 " %"` | `2.07 %` |
| `PSI Max Global` | Nombre décimal, 2 décimales | `6.97` |
| `RMSE Production`, `MAE Production`, charges kW | Personnalisé `0.0 " kW"` | `6.5 kW` |
| `R2 Production` | Nombre, 4 décimales | `0.9603` |
| `Anomaly Rate` | **Pourcentage**, 2 décimales (fraction → correct) | `1.00 %` |
| `Anomaly Rate Pct` | Personnalisé `0.00 " %"` | `1.00 %` |

---

## 6. Pages du dashboard — layout détaillé

### Page 1 — Executive Summary

**Titre** : `CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir`

**Disposition (grille 12 colonnes)** :

| Zone | Visuel | Champs | Format |
|------|--------|--------|--------|
| Bandeau haut (4 cards) | **Carte** × 4 | `[WAPE Production]`, `[Charge Actuelle kW]`, `[Anomalies Count]`, `[PSI Max Global]` | Couleurs conditionnelles |
| Sous bandeau (3 cards) | **Carte** × 3 | `[RMSE Production]`, `[R2 Production]`, `[Stack OK]` | |
| Centre gauche (60 %) | **Graphique en courbes** | Axe X : `um6p_gold_sample[event_ts]` · Axe Y : `um6p_gold_sample[campus_load_kw]` · Légende : ajouter `rolling_mean_24h` en 2e série | Titre : « Charge campus — 500 dernières heures » |
| Centre droit (40 %) | **Jauge** WAPE | Valeur : `[WAPE Production]` | Min 0, Max 10 · Zones : 0–5 vert, 5–8 orange, 8–10 rouge · **Cible ≤ 5 %** |
| Bas gauche | **Jauge** PSI | Valeur : `[PSI Max Global]` | Min 0, Max 1 (ou Max 8 si drift IoT) · Zones : 0–0.1 vert, 0.1–0.25 orange, >0.25 rouge |
| Bas droit | **Carte multi-lignes** | `model_name`, `model_stage`, `api_status`, `exported_at` depuis `model_metrics_summary` | |

**Textbox sous-titre** :
> Modèle Production : LightGBM campus · WAPE 2,07 % · 23 features · Stage MLflow Production

---

### Page 2 — Prévision & Modèle MLOps

**Titre** : `Prévision & MLOps — LightGBM Campus`

| Zone | Visuel | Champs |
|------|--------|--------|
| Haut gauche (50 %) | **Graphique en barres groupées** | Axe Y : `um6p_model_comparison[model]` · Axe X : `um6p_model_comparison[WAPE_%]` · Tri croissant · Couleur : dégradé bleu |
| Haut droit (50 %) | **Tableau** | Colonnes : `model`, `WAPE_%`, `RMSE`, `MAE`, `R2` · Tri par `WAPE_%` · Mettre en surbrillance la ligne LightGBM |
| Centre | **Graphique en courbes** | Axe X : `event_ts` · Axe Y : `campus_load_kw`, `load_lag_1h`, `rolling_mean_24h` · Légende activée |
| Bas gauche | **Tableau MLflow runs** | `run_name`, `status`, `start_time` depuis `mlflow_runs` · Ajouter colonnes pivotées WAPE/RMSE via `mlflow_run_metrics` |
| Bas droit | **Cartes** | `[Runs MLflow]`, `[Meilleur WAPE Entraînement]`, `[Meilleur Modèle Nom]` |

**Segmentation (filtres page)** :
- Filtre visuel `event_ts` (plage dates) sur `um6p_gold_sample`
- Info-bulle : « Période opérationnelle post 2024-05-15 (outage Jan–Mai exclu) »

**Matrice métriques MLflow (optionnel)** :
- Lignes : `run_name`
- Colonnes : pivot `metric_key` (WAPE_pct, RMSE, MAE, R2)
- Valeurs : `metric_value`

---

### Page 3 — Drift & Qualité des données

**Titre** : `Drift & Qualité — PSI Population Stability Index`

| Zone | Visuel | Champs |
|------|--------|--------|
| Bandeau | **Carte** × 4 | `[PSI Max Global]`, `[Drift Statut Global]`, `[Drift Fenêtre]`, `[Features Drift Significant]` |
| Gauche | **Jauge PSI global** | `[PSI Max Global]` · Seuils 0.1 / 0.25 / 1.0 |
| Centre | **Graphique en barres** | Axe X : `drift_features[psi]` · Axe Y : `drift_features[feature]` · **Filtre visuel** : `feature` n'est pas vide · Couleur par `status` |
| Droite | **Tableau** | `feature`, `psi`, `status`, `n_samples` · Filtre : feature non vide |
| Bas | **Graphique en aires** (proxy distribution) | Axe X : `event_ts` · Axe Y : `temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h` depuis `um6p_gold_sample` · Titre : « Évolution features monitorées (fenêtre 500) » |

**Textbox explicative jury** :
> PSI > 0,25 = dérive significative. Valeur élevée (~7) attendue pendant replay télémétrie IoT (fenêtre glissante 500 samples). Baseline = entraînement Gold post-outage.

**Carte conditionnelle couleur `status`** :
- `stable` → vert
- `warning` → orange
- `significant` → rouge

---

### Page 4 — Anomalies & IoT Edge

**Titre** : `Anomalies & IoT — Isolation Forest + Télémétrie`

| Zone | Visuel | Champs |
|------|--------|--------|
| Bandeau KPI | **Carte** × 5 | `[Anomalies Count]`, `[Anomaly Rate Pct]`, `[Prédictions Total]`, `[Anomaly Checks Total]`, `[Latence Anomalie Moy ms]` |
| Gauche (60 %) | **Graphique en nuage de points** | Axe X : `event_ts` · Axe Y : `campus_load_kw` · Taille : `rolling_std_24h` · Couleur : `temperature_c` · Titre : « Charge campus + variabilité » |
| Droite (40 %) | **Cartes comparaison** | `[Mean Load Normal]` vs `[Mean Load Anomaly]` · Sous-titre : « Profil charge normale vs points anomalie IF » |
| Bas | **Graphique en barres empilées** | `api_prometheus_metrics[metric_name]` filtré sur `predictions_total`, `anomaly_checks_total`, `anomaly_predictions_total` · Axe Y : `value` |

**Images statiques (Insérer → Image)** :
- `docs/report-screenshots/10-emqx-dashboard.png`
- `docs/report-screenshots/04-kafka-ui.png`
- `docs/report-screenshots/08-horizonx-dashboard.png`

**Textbox pipeline IoT** :
```
MQTT (EMQX) → Kafka (campus.sensors.raw) → Spark → ML API (:8000) → Grafana/Prometheus
Topics : campus.sensors.raw · campus.model.predictions
```

---

### Page 5 — Observabilité & Pipeline (annexe jury)

**Titre** : `Observabilité — Prometheus & Stack`

| Zone | Visuel | Champs |
|------|--------|--------|
| Tableau métriques | **Table** | `metric_name`, `labels`, `value`, `exported_at` depuis `api_prometheus_metrics` |
| Cartes services | **Carte** × 6 | Texte statique + icône : MLflow :5000, API :8000, Grafana :3000, Kafka :8080, EMQX :18083, Brain :8091 — statut depuis captures |
| Galerie | **Images** | Screenshots 01–11 de `docs/report-screenshots/` |

---

## 7. Jauges — configuration exacte

### Jauge WAPE

1. Visuel **Jauge**
2. **Champ Valeur** : `[WAPE Production]`
3. **Valeur minimale** : 0
4. **Valeur maximale** : 10
5. **Valeur cible** : 5
6. **Couleurs** :
   - 0 – 5 : `#1E8449` (vert — objectif jury)
   - 5 – 8 : `#E67E22` (orange)
   - 8 – 10 : `#C0392B` (rouge)

### Jauge PSI Drift

1. Visuel **Jauge**
2. **Champ Valeur** : `[PSI Max Global]`
3. **Valeur minimale** : 0
4. **Valeur maximale** : 8 (adapter si replay IoT actif)
5. **Couleurs** :
   - 0 – 0.1 : `#1E8449`
   - 0.1 – 0.25 : `#E67E22`
   - 0.25 – 8 : `#C0392B`

---

## 8. Checklist avant soutenance

- [ ] Export frais : `python scripts/export_powerbi_data.py` → `export_manifest.json` tout en `"success": true`
- [ ] **Accueil → Actualiser** dans Power BI
- [ ] Page Executive : WAPE affiche **2,07 %** (≤ 5 %)
- [ ] Page Drift : PSI max visible (**6,97** ou **~7**)
- [ ] Page IoT : **140 anomalies** affichées
- [ ] Relations MLflow actives (experiments → runs → metrics)
- [ ] Thème clair `powerbi-theme-campus-omega.json` appliqué + logo UM6P en en-tête
- [ ] Export PDF : **Fichier → Exporter → PDF** (backup offline jury)
- [ ] Captures statiques insérées en annexe (stack live en backup)

---

## 9. Refresh & dépannage

| Problème | Solution |
|----------|----------|
| WAPE = blank | Vérifier `model_metrics_summary.csv` importé · mesure `MAX(wape_pct)` |
| PSI = blank | Filtrer ligne globale (`feature` vide) · utiliser `[PSI Max Global]` |
| Relations cassées | Vérifier `experiment_id` et `run_id` en Texte/Entier cohérent |
| `event_ts` non trié | Power Query → Trier `event_ts` ascendant |
| PSI très élevé | Normal avec replay IoT — expliquer fenêtre 500 au jury |
| MLflow export FAIL | `http://localhost:5000/health` puis re-exporter |

---

## 10. Références

| Ressource | Chemin / URL |
|-----------|--------------|
| Plan dashboard | `docs/powerbi-dashboard-plan.md` |
| Données import | `data/powerbi_exports/` |
| Script export | `scripts/export_powerbi_data.py` |
| Captures jury | `docs/report-screenshots/` |
| API Swagger | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |

*Guide CAMPUS Ω — UM6P Benguerir — PFE Smart Campus Energy.*
