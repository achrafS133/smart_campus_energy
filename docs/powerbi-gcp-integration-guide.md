# CAMPUS Ω — Guide complet GCP → Power BI

> **Projet** : Plateforme d'Analyse Énergétique Dynamique — jumeau numérique UM6P Benguerir  
> **Public** : débutant Power BI · niveau intermédiaire GCP  
> **Fichier de travail Power BI** : `campus_energy_CLEAN.pbix` uniquement (ne jamais éditer un `.pbix` en script)

---

## Table des matières

1. [Ce qui existe vs ce qu'il faut construire](#1-ce-qui-existe-vs-ce-quil-faut-construire)
2. [Prérequis](#2-prérequis)
3. [Architecture cible](#3-architecture-cible)
4. [Étape A — Provisionner BigQuery sur GCP](#4-étape-a--provisionner-bigquery-sur-gcp)
5. [Étape B — Vues SQL BigQuery (schéma étoile)](#5-étape-b--vues-sql-bigquery-schéma-étoile)
6. [Étape C — Compte de service & IAM pour Power BI](#6-étape-c--compte-de-service--iam-pour-power-bi)
7. [Étape D — Connecter Power BI Desktop à BigQuery](#7-étape-d--connecter-power-bi-desktop-à-bigquery)
8. [Étape E — Modèle, relations & mesures DAX](#8-étape-e--modèle-relations--mesures-dax)
9. [Étape F — Pages du dashboard (layout jury)](#9-étape-f--pages-du-dashboard-layout-jury)
10. [Étape G — Publier & planifier le refresh](#10-étape-g--publier--planifier-le-refresh)
11. [Chemin alternatif — CSV local (démo jury immédiate)](#11-chemin-alternatif--csv-local-démo-jury-immédiate)
12. [Import vs DirectQuery — recommandation projet](#12-import-vs-directquery--recommandation-projet)
13. [Contraintes & avertissements](#13-contraintes--avertissements)
14. [Références internes](#14-références-internes)

---

## 1. Ce qui existe vs ce qu'il faut construire

### ✅ Déjà en place (repo + GCP)

| Composant | Emplacement | Détail |
|-----------|-------------|--------|
| **Terraform GCP** | `infra/gcp/gcp/terraform/main.tf` | GCS raw + delta, Pub/Sub, Cloud Run SA, Artifact Registry |
| **Projet GCP** | `pfe-smart-eng-achraf` | Région `europe-west1` |
| **Bucket raw** | `gs://smart-eng-raw-pfe-smart-eng-achraf/ashrae/` | Données brutes ASHRAE |
| **Bucket delta** | `gs://smart-eng-delta-pfe-smart-eng-achraf/` | Bronze / Silver / Gold Parquet |
| **Gold UM6P local** | `apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet` | **13 993 lignes**, 25 colonnes |
| **Export Power BI** | `scripts/export_powerbi_data.py` → `data/powerbi_exports/` | 8 CSV + manifest |
| **Modèle CLEAN** | `campus_energy_CLEAN.pbix` | 1 page Executive, 8 tables CSV, 6 mesures DAX |
| **Mesures DAX** | `docs/powerbi-kpi-measures.dax` | 37 mesures documentées |
| **Thème & assets** | `docs/powerbi-theme-campus-omega.json`, `docs/powerbi-assets/` | Palette UM6P claire |
| **KPIs production** | WAPE **2,066 %**, RMSE **6,529 kW**, R² **0,9603** | LightGBM campus |

### ❌ Pas encore déployé (à construire pour GCP → Power BI automatisé)

| Composant | Statut | Action |
|-----------|--------|--------|
| **BigQuery** | Roadmap (`docs/architecture/campus_omega_hybrid_cloud.eraser`) | Activer API + dataset `campus_omega` |
| **Cloud SQL** | Non utilisé | **Ne pas utiliser** — données analytiques = Parquet/GCS |
| **Tables/vues BQ** | Absentes | Créer vues SQL ci-dessous |
| **SA Power BI** | Absent | Créer `powerbi-reader@…` avec rôles BQ |
| **Job refresh cloud** | Absent | Cloud Scheduler + Cloud Run (optionnel) |
| **Pages 2–4 du dashboard** | Partielles | MLOps, Drift, IoT à ajouter manuellement dans Desktop |

---

## 2. Prérequis

### Comptes & outils

- [ ] Compte Google Cloud avec projet `pfe-smart-eng-achraf` (billing actif)
- [ ] `gcloud` CLI installé et authentifié
- [ ] **Power BI Desktop** (dernière version) — [powerbi.microsoft.com/desktop](https://powerbi.microsoft.com/desktop/)
- [ ] Licence **Power BI Pro** ou **Premium Per User** (pour refresh planifié dans le Service)
- [ ] Stack locale démarrée pour générer les exports live :
  ```powershell
  cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
  make stack-up
  # ou
  powershell -File C:\Users\MSI\Desktop\PFE_IDEA\scripts\start_demo.ps1
  ```

### Données de référence (valeurs réelles du projet)

| KPI | Valeur | Source |
|-----|--------|--------|
| Modèle production | `um6p-lightgbm-campus` | `model_metrics_summary.csv` |
| WAPE | 2,066 % | idem |
| RMSE | 6,529 kW | idem |
| R² | 0,9603 | idem |
| Anomalies IF | 140 (~1 % contamination) | MLflow run `um6p-anomaly-if-register` |
| PSI max (replay IoT) | ~6,97 (significant) | `drift_features.csv` — **normal en démo**, pas une panne |
| Gold rows total | 13 993 | `um6p_gold_sample_manifest.json` |
| Modèles comparés | 8 (LightGBM → Baseline lag_1h) | `um6p_model_comparison.csv` |

---

## 3. Architecture cible

```
┌─────────────────────────────────────────────────────────────────────────┐
│  SOURCES (existantes)                                                    │
│  GCS Parquet Gold  ·  MLflow :5000  ·  FastAPI :8000 (/drift, /metrics) │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
              ┌─────────────────┴─────────────────┐
              │  Option 1 — HYBRIDE JURY (rapide)  │
              │  export_powerbi_data.py → CSV      │
              │  campus_energy_CLEAN.pbix (Import) │
              └─────────────────┬─────────────────┘
                                │
              ┌─────────────────┴─────────────────┐
              │  Option 2 — GCP AUTOMATISÉ (cible) │
              │  GCS → BigQuery (external/load)    │
              │  Vues SQL star schema              │
              │  Power BI Desktop → BigQuery       │
              │  Publish → Refresh planifié        │
              └───────────────────────────────────┘
```

**Pourquoi BigQuery et pas Cloud SQL ?**  
Le Terraform actuel ne provisionne que GCS + Pub/Sub + Cloud Run. Les données analytiques sont en **Parquet** (~14K lignes Gold UM6P). BigQuery lit nativement le Parquet GCS ; Cloud SQL serait surdimensionné et hors architecture Medallion du projet.

---

## 4. Étape A — Provisionner BigQuery sur GCP

### A.1 Activer l'API BigQuery

```powershell
gcloud config set project pfe-smart-eng-achraf

gcloud services enable bigquery.googleapis.com bigqueryconnection.googleapis.com
```

### A.2 Créer le dataset

```powershell
bq mk --location=EU --dataset pfe-smart-eng-achraf:campus_omega
```

> Utilisez `EU` (multi-région) car vos buckets sont en `europe-west1`.

### A.3 Charger le Gold UM6P depuis GCS (table native)

**Option recommandée** — table matérielle pour refresh Power BI rapide :

```powershell
# 1. Copier le parquet Gold local vers GCS (si pas déjà fait)
gcloud storage cp `
  "C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api\pipeline_2_ai\artifacts\um6p\gold\um6p_gold_features.parquet" `
  "gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet"

# 2. Charger dans BigQuery
bq load `
  --source_format=PARQUET `
  --replace `
  pfe-smart-eng-achraf:campus_omega.fact_campus_load `
  "gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet"
```

**Option BigLake external table** (pas de copie, lecture directe GCS — **recommandé pour DirectQuery cloud**) :

> Scripts et procédure détaillée : [`infra/gcp/bigquery/BIGLAKE_GOLD_SETUP.md`](../infra/gcp/bigquery/BIGLAKE_GOLD_SETUP.md)  
> SQL : [`infra/gcp/bigquery/create_biglake_gold.sql`](../infra/gcp/bigquery/create_biglake_gold.sql)  
> Schéma vérifié depuis le Parquet local (25 colonnes). `event_ts` est INT64 (nanosecondes) dans l’external table ; `create_biglake_gold.sql` le cast en TIMESTAMP dans la vue `fact_campus_load`.

**Option external table simple** (sans connexion BigLake — legacy, **déconseillé pour UM6P Gold**) :

> Pour ce Parquet, déclarer `event_ts` comme TIMESTAMP (ci-dessous) provoque une erreur de type — utiliser [`create_biglake_gold.sql`](../infra/gcp/bigquery/create_biglake_gold.sql) (INT64 + cast dans `fact_campus_load`).

```sql
CREATE OR REPLACE EXTERNAL TABLE `pfe-smart-eng-achraf.campus_omega.ext_campus_load`
(
  event_ts            TIMESTAMP,
  campus_load_kw      FLOAT64,
  hour_sin            FLOAT64,
  hour_cos            FLOAT64,
  dow_sin             FLOAT64,
  dow_cos             FLOAT64,
  month_sin           FLOAT64,
  month_cos           INT64,
  doy_sin             FLOAT64,
  doy_cos             FLOAT64,
  is_weekend          INT64,
  is_break            INT64,
  load_lag_1h         FLOAT64,
  load_lag_24h        FLOAT64,
  load_lag_168h       FLOAT64,
  rolling_mean_24h    FLOAT64,
  rolling_std_24h     FLOAT64,
  rolling_mean_168h   FLOAT64,
  temperature_c       FLOAT64,
  relative_humidity_pct INT64,
  temp_x_hour         FLOAT64,
  HDD                 FLOAT64,
  CDD                 INT64,
  temp_x_humidity     FLOAT64,
  wind_speed          FLOAT64
)
OPTIONS (
  format = 'PARQUET',
  uris = ['gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet']
);
```

### A.4 Charger les tables « snapshot » (métriques, drift, MLflow)

Ces tables proviennent de `scripts/export_powerbi_data.py`. Automatisez avec un job Cloud Run ou exécutez manuellement avant chaque refresh :

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/export_powerbi_data.py

# Upload CSV vers GCS
gcloud storage cp data/powerbi_exports/*.csv gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/exports/

# Charger chaque table (répéter --replace à chaque export)
$tables = @(
  @("model_metrics_summary", "model_metrics_summary.csv"),
  @("um6p_model_comparison", "um6p_model_comparison.csv"),
  @("drift_features", "drift_features.csv"),
  @("mlflow_experiments", "mlflow_experiments.csv"),
  @("mlflow_runs", "mlflow_runs.csv"),
  @("mlflow_run_metrics", "mlflow_run_metrics.csv"),
  @("api_prometheus_metrics", "api_prometheus_metrics.csv")
)

foreach ($t in $tables) {
  bq load --source_format=CSV --skip_leading_rows=1 --replace `
    "pfe-smart-eng-achraf:campus_omega.$($t[0])" `
    "gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/exports/$($t[1])"
}
```

---

## 5. Étape B — Vues SQL BigQuery (schéma étoile)

Exécutez dans la **Console BigQuery** ou via `bq query`.

### B.1 Vue dimension temps (depuis Gold)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_date` AS
SELECT DISTINCT
  DATE(event_ts)                          AS date_key,
  EXTRACT(YEAR FROM event_ts)             AS year,
  EXTRACT(MONTH FROM event_ts)            AS month,
  EXTRACT(DAY FROM event_ts)              AS day,
  EXTRACT(DAYOFWEEK FROM event_ts)        AS day_of_week,
  EXTRACT(HOUR FROM event_ts)             AS hour,
  is_weekend                              AS is_weekend,
  is_break                                AS is_break
FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`
WHERE event_ts >= TIMESTAMP('2024-05-15')  -- operational_start UM6P (filtre outage Jan-Mai)
;
```

### B.2 Vue fait charge campus (filtrée opérationnelle)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_campus_load` AS
SELECT
  event_ts,
  DATE(event_ts)                          AS date_key,
  campus_load_kw,
  load_lag_1h,
  load_lag_24h,
  load_lag_168h,
  rolling_mean_24h,
  rolling_std_24h,
  rolling_mean_168h,
  temperature_c,
  relative_humidity_pct,
  temp_x_humidity,
  wind_speed,
  HDD,
  CDD,
  is_weekend,
  is_break
FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`
WHERE event_ts >= TIMESTAMP('2024-05-15')
;
```

### B.3 Vue drift PSI (normalise la ligne globale vs features)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_drift` AS
SELECT
  exported_at,
  COALESCE(NULLIF(feature, ''), '__GLOBAL__') AS feature,
  psi,
  status,
  n_samples,
  overall_status,
  max_psi,
  `window`                                    AS drift_window,
  min_samples,
  enabled,
  CASE WHEN feature IS NULL OR feature = '' THEN TRUE ELSE FALSE END AS is_global_row
FROM `pfe-smart-eng-achraf.campus_omega.drift_features`
;
```

### B.4 Vue MLflow runs (timestamps convertis)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_mlflow_runs` AS
SELECT
  exported_at,
  experiment_id,
  experiment_name,
  run_id,
  run_name,
  status,
  TIMESTAMP_MILLIS(CAST(start_time_ms AS INT64))  AS start_time,
  TIMESTAMP_MILLIS(CAST(end_time_ms AS INT64))    AS end_time,
  artifact_uri
FROM `pfe-smart-eng-achraf.campus_omega.mlflow_runs`
;
```

### B.5 Vue métriques MLflow (pivot-ready pour DAX)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_mlflow_metrics` AS
SELECT
  m.exported_at,
  m.experiment_id,
  m.experiment_name,
  m.run_id,
  m.run_name,
  m.metric_key,
  m.metric_value,
  m.metric_step,
  TIMESTAMP_MILLIS(CAST(m.metric_timestamp_ms AS INT64)) AS metric_timestamp
FROM `pfe-smart-eng-achraf.campus_omega.mlflow_run_metrics` m
;
```

### B.6 Vue KPI production (snapshot API)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_model_production` AS
SELECT
  exported_at,
  model_name,
  model_stage,
  model_version,
  model_kind,
  n_features,
  wape_pct,
  rmse,
  mae,
  r2,
  api_status,
  model_loaded,
  anomaly_loaded,
  telemetry_loop
FROM `pfe-smart-eng-achraf.campus_omega.model_metrics_summary`
;
```

### B.7 Vue comparaison modèles (8 candidats entraînés)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_model_comparison` AS
SELECT
  model,
  `WAPE_%`    AS wape_pct,
  RMSE        AS rmse,
  MAE         AS mae,
  R2          AS r2,
  RANK() OVER (ORDER BY `WAPE_%` ASC) AS rank_by_wape
FROM `pfe-smart-eng-achraf.campus_omega.um6p_model_comparison`
;
```

### B.8 Vue Prometheus (métriques API filtrées)

```sql
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_prometheus` AS
SELECT
  exported_at,
  metric_name,
  labels,
  value
FROM `pfe-smart-eng-achraf.campus_omega.api_prometheus_metrics`
WHERE metric_name IN (
  'predictions_total',
  'anomaly_checks_total',
  'anomaly_predictions_total',
  'anomaly_latency_seconds_sum',
  'anomaly_latency_seconds_count',
  'feature_drift_psi'
)
;
```

### Schéma étoile — relations Power BI

| Table BQ | Rôle | Relations |
|----------|------|-----------|
| `v_dim_date` | Dimension | `date_key` → `v_fact_campus_load[date_key]` (1:N) |
| `v_fact_campus_load` | Fait | Charge campus horaire |
| `v_fact_model_production` | Fait (snapshot) | **Aucune** — table isolée |
| `v_dim_model_comparison` | Dimension | **Aucune** — référence modèles |
| `v_fact_drift` | Fait | **Aucune** — snapshot PSI |
| `v_dim_mlflow_runs` | Dimension | `run_id` → `v_fact_mlflow_metrics[run_id]` (1:N) |
| `v_fact_mlflow_metrics` | Fait | Métriques par run |
| `mlflow_experiments` | Dimension | `experiment_id` → runs (1:N) |
| `v_fact_prometheus` | Fait | **Aucune** — snapshot API |

---

## 6. Étape C — Compte de service & IAM pour Power BI

### C.1 Créer le compte de service Power BI

```powershell
gcloud iam service-accounts create powerbi-reader `
  --display-name="Power BI BigQuery Reader"

$SA = "powerbi-reader@pfe-smart-eng-achraf.iam.gserviceaccount.com"

# BigQuery — lire données + exécuter requêtes
gcloud projects add-iam-policy-binding pfe-smart-eng-achraf `
  --member="serviceAccount:$SA" `
  --role="roles/bigquery.dataViewer"

gcloud projects add-iam-policy-binding pfe-smart-eng-achraf `
  --member="serviceAccount:$SA" `
  --role="roles/bigquery.jobUser"

# GCS — si vous utilisez des external tables
gcloud storage buckets add-iam-policy-binding gs://smart-eng-delta-pfe-smart-eng-achraf `
  --member="serviceAccount:$SA" `
  --role="roles/storage.objectViewer"
```

### C.2 Générer la clé JSON (pour Power BI Service)

```powershell
gcloud iam service-accounts keys create C:\Users\MSI\Desktop\powerbi-reader-key.json `
  --iam-account=$SA
```

> ⚠️ **Ne jamais committer** ce fichier JSON. Ajoutez-le à `.gitignore`.  
> Pour Desktop en local, préférez **OAuth utilisateur** (votre compte Google) plutôt que la clé JSON.

### C.3 Accès dataset BigQuery (optionnel, plus restrictif)

```powershell
bq show --format=prettyjson pfe-smart-eng-achraf:campus_omega
# Puis dans Console → Partager dataset → ajouter powerbi-reader@… avec rôle Lecteur de données
```

---

## 7. Étape D — Connecter Power BI Desktop à BigQuery

### D.1 Première connexion (OAuth — recommandé en dev)

1. Ouvrir **Power BI Desktop**
2. **Accueil → Obtenir des données → Plus…**
3. Rechercher **Google BigQuery** → **Connecter**
4. Choisir **Se connecter** (pas "DirectQuery" pour l'instant — voir §12)
5. Authentification : **Compte Microsoft** ou **Compte Google** selon votre config
6. Navigateur : sélectionner projet `pfe-smart-eng-achraf`
7. Cocher le dataset **`campus_omega`**
8. Sélectionner les vues :
   - `v_fact_campus_load`
   - `v_dim_date`
   - `v_fact_model_production`
   - `v_dim_model_comparison`
   - `v_fact_drift`
   - `v_dim_mlflow_runs`
   - `v_fact_mlflow_metrics`
   - `mlflow_experiments`
   - `v_fact_prometheus`
9. **Charger** (mode Import) ou **Transformer les données** si vous voulez ajuster les types

### D.2 Power Query — transformations recommandées

**`v_dim_mlflow_runs`** — types déjà corrects si vous utilisez la vue SQL.

**`v_fact_drift`** — ajouter colonne calculée :

```powerquery
is_global_row = [feature] = "__GLOBAL__"
```

**`v_fact_campus_load`** — trier `event_ts` croissant ; filtrer `date_key >= #date(2024, 5, 15)`.

Cliquez **Fermer et appliquer**.

### D.3 Migrer depuis campus_energy_CLEAN.pbix

Si vous partez du fichier existant :

1. Ouvrir `campus_energy_CLEAN.pbix`
2. **Enregistrer sous** → `campus_energy_GCP.pbix`
3. **Accueil → Transformer les données**
4. Pour chaque requête CSV : clic droit → **Dupliquer** (backup) puis sur l'originale :
   - **Source** → remplacer par la connexion BigQuery correspondante
   - Ou : supprimer les requêtes CSV et re-importer depuis BQ (plus propre)
5. **Actualiser** et vérifier que les mesures DAX existantes retournent les mêmes ordres de grandeur

---

## 8. Étape E — Modèle, relations & mesures DAX

### E.1 Créer la table KPIs

**Modélisation → Nouvelle table** :

```dax
KPIs = ROW("Placeholder", 1)
```

### E.2 Relations à créer (Vue Modèle)

| De (1) | Vers (*) | Colonne | Active |
|--------|----------|---------|--------|
| `mlflow_experiments` | `v_dim_mlflow_runs` | `experiment_id` | ✅ |
| `v_dim_mlflow_runs` | `v_fact_mlflow_metrics` | `run_id` | ✅ |
| `v_dim_date` | `v_fact_campus_load` | `date_key` | ✅ |

**Tables SANS relation** (snapshots indépendants — refuser les auto-relations) :

- `v_fact_model_production`
- `v_dim_model_comparison`
- `v_fact_drift`
- `v_fact_prometheus`

### E.3 Mesures DAX — copier-coller dans la table `KPIs`

Sources mesures :
- **`powerbi/dax_measures.dax`** — mesures campus load + time intelligence + MLOps pour modèle BigQuery (`v_fact_campus_load`, `v_dim_date`, DirectQuery-compatible)
- **`docs/powerbi-kpi-measures.dax`** — référence complète CSV + variantes GCP (37 mesures)

Mesures essentielles (extrait) :

```dax
// ── Production (Page Executive) ──
WAPE Production =
MAX(v_fact_model_production[wape_pct])

RMSE Production =
MAX(v_fact_model_production[rmse])

R2 Production =
MAX(v_fact_model_production[r2])

Charge Actuelle kW =
MAXX(
    TOPN(1, v_fact_campus_load, v_fact_campus_load[event_ts], DESC),
    v_fact_campus_load[campus_load_kw]
)

Charge Moyenne kW =
AVERAGE(v_fact_campus_load[campus_load_kw])

// ── Drift PSI (Page Drift) ──
PSI Max Global =
MAXX(
    FILTER(v_fact_drift, v_fact_drift[is_global_row] = TRUE),
    v_fact_drift[max_psi]
)

Drift Statut Global =
MAXX(
    FILTER(v_fact_drift, v_fact_drift[is_global_row] = TRUE),
    v_fact_drift[overall_status]
)

Drift Fenêtre =
MAX(v_fact_drift[drift_window])

Features Drift Significant =
COUNTROWS(
    FILTER(
        v_fact_drift,
        v_fact_drift[is_global_row] = FALSE
            && v_fact_drift[status] = "significant"
    )
)

PSI Seuil OK =
IF(
    [PSI Max Global] < 0.1, "Stable",
    IF([PSI Max Global] < 0.25, "Warning", "Significant")
)

// ── Anomalies (Page IoT) ──
Anomalies Count =
CALCULATE(
    MAX(v_fact_mlflow_metrics[metric_value]),
    v_fact_mlflow_metrics[metric_key] = "n_anomalies"
)

Anomaly Rate Pct =
CALCULATE(
    MAX(v_fact_mlflow_metrics[metric_value]),
    v_fact_mlflow_metrics[metric_key] = "anomaly_rate"
) * 100

// ── MLOps (Page MLOps) ──
Runs MLflow =
DISTINCTCOUNT(v_dim_mlflow_runs[run_id])

Meilleur Modèle WAPE =
MIN(v_dim_model_comparison[wape_pct])

Meilleur Modèle Nom =
CALCULATE(
    MIN(v_dim_model_comparison[model]),
    v_dim_model_comparison[wape_pct] = [Meilleur Modèle WAPE]
)

// ── Prometheus (Page IoT) ──
Prédictions Total =
CALCULATE(
    MAX(v_fact_prometheus[value]),
    v_fact_prometheus[metric_name] = "predictions_total"
)

Latence Anomalie Moy ms =
VAR _sum = CALCULATE(MAX(v_fact_prometheus[value]), v_fact_prometheus[metric_name] = "anomaly_latency_seconds_sum")
VAR _count = CALCULATE(MAX(v_fact_prometheus[value]), v_fact_prometheus[metric_name] = "anomaly_latency_seconds_count")
RETURN DIVIDE(_sum, _count, 0) * 1000

// ── Stack health ──
Stack OK =
IF(
    MAX(v_fact_model_production[model_loaded]) = TRUE()
        && MAX(v_fact_model_production[anomaly_loaded]) = TRUE()
        && MAX(v_fact_model_production[telemetry_loop]) = TRUE()
        && MAX(v_fact_model_production[api_status]) = "healthy",
    "✓ Stack UP",
    "✗ Stack DOWN"
)
```

> Si vous gardez les noms de tables CSV d'origine (`um6p_gold_sample`, etc.), reprenez les noms exacts depuis `docs/powerbi-kpi-measures.dax` — les formules y sont déjà testées.

### E.4 Formatage des mesures

| Mesure | Format |
|--------|--------|
| `WAPE Production` | Pourcentage, 2 décimales |
| `RMSE Production` | Nombre, 2 décimales + suffixe « kW » |
| `R2 Production` | Nombre, 4 décimales |
| `PSI Max Global` | Nombre, 2 décimales |
| `Charge Actuelle kW` | Nombre, 1 décimale |
| `Anomaly Rate Pct` | Pourcentage, 2 décimales |

---

## 9. Étape F — Pages du dashboard (layout jury)

Aligné sur `docs/powerbi-dashboard-plan.md` et la page Executive existante dans `campus_energy_CLEAN.pbix`.

### Page 1 — Executive Summary ✅ (existe)

| Visuel | Champ | Mesure / Colonne |
|--------|-------|----------------|
| Carte | WAPE | `[WAPE Production]` — cible ≤ 5 %, actuel 2,07 % |
| Carte | RMSE | `[RMSE Production]` kW |
| Carte | R² | `[R2 Production]` |
| Carte | Charge | `[Charge Actuelle kW]` |
| Carte | Anomalies | `[Anomalies Count]` |
| Carte | Drift | `[PSI Max Global]` + `[PSI Seuil OK]` |
| Graphique linéaire | Axe X : `event_ts` | Axe Y : `campus_load_kw` |
| Texte | Titre | CAMPUS Ω — Jumeau numérique UM6P Benguerir |

**Fond** : `docs/powerbi-assets/bg-executive.png` à 88 % transparence  
**Thème** : `docs/powerbi-theme-campus-omega.json`

### Page 2 — MLOps & Modèles

Runbook détaillé : `docs/powerbi-page-mlops-runbook.md`

| Visuel | Données |
|--------|---------|
| 4 cartes | `[Runs MLflow]`, `[Meilleur Modèle Nom]`, `[Meilleur Modèle WAPE]`, `[WAPE Production]` |
| Barres cluster | `v_dim_model_comparison[model]` vs `[wape_pct]` |
| Table | modèle, WAPE, RMSE, MAE, R² |
| Linéaire | `event_ts` vs `campus_load_kw` (500+ points) |
| Matrice | runs × métriques (`metric_key`, `metric_value`) |

### Page 3 — Drift & Qualité

| Visuel | Données |
|--------|---------|
| Jauge | `[PSI Max Global]` — zones 0–0,1 / 0,1–0,25 / >0,25 |
| Barres | `feature` vs `psi` (filtrer `is_global_row = FALSE`) |
| Cartes | `[Drift Statut Global]`, `[Features Drift Significant]`, `[Drift Fenêtre]` |
| Texte explicatif | PSI élevé en replay IoT = signal attendu, pas panne plateforme |

### Page 4 — IoT & Observabilité

| Visuel | Données |
|--------|---------|
| Cartes | `[Prédictions Total]`, `[Anomaly Checks Total]`, `[Latence Anomalie Moy ms]` |
| Carte | `[Stack OK]` |
| Barres | `metric_name` vs `value` (Prometheus) |

---

## 10. Étape G — Publier & planifier le refresh

### G.1 Publier sur Power BI Service

1. **Accueil → Publier** → choisir votre workspace
2. Attendre la confirmation → **Ouvrir dans Power BI Service**

### G.2 Configurer la connexion BigQuery (Service)

1. Power BI Service → workspace → dataset `campus_energy_GCP`
2. **Paramètres** → **Sources de données** → **Modifier les informations d'identification**
3. Authentification **BigQuery** :
   - **OAuth2** (compte Google organisation) — plus simple
   - **Compte de service** : coller le contenu de `powerbi-reader-key.json`
4. **Test connexion** → OK

### G.3 Planifier le refresh

| Paramètre | Valeur recommandée | Justification |
|-----------|-------------------|---------------|
| Fréquence | **4×/jour** (6h, 12h, 18h, 0h) | Données campus horaires, pas temps réel |
| Fuseau | `(UTC+01:00) Casablanca` | Campus Benguerir |
| Mode | **Import** | Volume ~14K lignes — rapide |
| Gateway | **Non requis** pour BigQuery cloud | Gateway seulement si source locale (CSV/API localhost) |

**Prérequis refresh** : un job amont doit recharger les tables BQ (export API + `bq load`). Exemple Cloud Scheduler → Cloud Run qui exécute :

```bash
python scripts/export_powerbi_data.py
gsutil cp data/powerbi_exports/*.csv gs://smart-eng-delta-.../powerbi/exports/
# bq load … (voir §A.4)
```

### G.4 Refresh local (stack jury — sans BigQuery)

```powershell
# 1. Démarrer la stack
cd C:\Users\MSI\Desktop\PFE_IDEA\apps\ml-api
make stack-up

# 2. Exporter
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/export_powerbi_data.py

# 3. Power BI Desktop → Actualiser
```

Vérifier `data/powerbi_exports/export_manifest.json` — toutes les entrées `"success": true`.

---

## 11. Chemin alternatif — CSV local (démo jury immédiate)

**Si BigQuery n'est pas encore provisionné**, utilisez le flux existant (100 % fonctionnel) :

1. `python scripts/export_powerbi_data.py`
2. Ouvrir `campus_energy_CLEAN.pbix`
3. **Actualiser**
4. Suivre `docs/powerbi-manual-build-SAFE.md` pour ajouter les pages 2–4

Les 8 CSV dans `data/powerbi_exports/` :

| Fichier | Lignes | Rôle |
|---------|--------|------|
| `um6p_gold_sample.csv` | 500 | Série charge (échantillon des 13 993 lignes Gold) |
| `model_metrics_summary.csv` | 1 | KPI production |
| `um6p_model_comparison.csv` | 8 | Comparaison modèles |
| `drift_features.csv` | 5 | PSI global + 4 features |
| `mlflow_experiments.csv` | 2 | Expériences |
| `mlflow_runs.csv` | 4 | Runs |
| `mlflow_run_metrics.csv` | 21 | Métriques |
| `api_prometheus_metrics.csv` | ~19 | Compteurs API |

---

## 12. Import vs DirectQuery — recommandation projet

| Critère | Import ✅ recommandé | DirectQuery |
|---------|---------------------|-------------|
| Volume Gold | ~14K lignes | Surdimensionné |
| Snapshots API/MLflow | < 100 lignes | OK mais inutile |
| Latence visuels | Instantanée | 1–3 s par visuel |
| Refresh | Planifié 4×/jour | « Temps réel » mais coûteux BQ |
| Mode CLEAN.pbix | Déjà en Import | Nécessite rebuild |
| Offline jury | ✅ Export PDF | ❌ Nécessite connexion |

**DirectQuery** uniquement si vous exposez BigQuery à des **millions** de lignes live ou un pub/sub streaming. Ce n'est **pas** le cas du jumeau UM6P (digital twin horaire).

---

## 13. Contraintes & avertissements

### ⛔ Ne jamais faire

- Éditer / repacker `campus_energy_*.pbix` avec Python (`build_powerbi_report.py`, `inject_powerbi_measures.py`) → erreur Desktop *« encrypted or corrupted »*
- Committer des clés JSON (`powerbi-reader-key.json`, `.env`)
- Mélanger schémas ASHRAE et UM6P dans le même modèle
- Entraîner/servir sur données Jan–Mai sans filtre outage (`operational_start=2024-05-15`)

### ⚠️ Narratif jury — PSI élevé

Le PSI ~7 en replay télémétrie IoT est **attendu** (distribution replay ≠ baseline entraînement). Présenter comme **signal de monitoring MLOps**, pas comme échec du modèle (WAPE production reste ~2,1 %).

### Fichiers Power BI autorisés

| Fichier | Usage |
|---------|-------|
| `campus_energy_CLEAN.pbix` | ✅ Point de départ |
| `campus_energy_*_MANUAL.pbix` | ✅ Vos sauvegardes manuelles |
| `campus_energy_JURY*.pbix`, `*_COMPLETE.pbix` | ❌ Corrompus |

---

## 14. Références internes

| Document | Contenu |
|----------|---------|
| `docs/powerbi-manual-build-SAFE.md` | Workflow Desktop sans script |
| `powerbi/dax_measures.dax` | Mesures BQ DirectQuery (campus load + time intel) |
| `docs/powerbi-kpi-measures.dax` | 37 mesures DAX (CSV + GCP) |
| `docs/powerbi-theme-apply.md` | Thème clair UM6P |
| `docs/powerbi-dashboard-plan.md` | Plan 6 pages + KPIs |
| `docs/powerbi-page-mlops-runbook.md` | Page MLOps clic par clic |
| `docs/architecture-gcp.md` | Hybrid local ↔ GCP |
| `infra/gcp/README.md` | Terraform, buckets, workflow cloud |
| `scripts/export_powerbi_data.py` | Export CSV/API |
| `infra/gcp/bigquery/views/` | 8 vues SQL reproductibles (§5) |
| `AGENTS.md` | Règles absolues projet |

---

*Guide CAMPUS Ω — Achraf ER-RAHOUTI · UM6P Benguerir · PFE Smart Campus Energy*
