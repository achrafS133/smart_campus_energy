# BigQuery views — CAMPUS Ω Power BI

Vues SQL du schéma étoile pour Power BI Desktop → BigQuery.

| Fichier | Vue BQ | Rôle |
|---------|--------|------|
| `v_dim_date.sql` | `v_dim_date` | Dimension temps |
| `v_fact_campus_load.sql` | `v_fact_campus_load` | Fait charge campus |
| `v_fact_drift.sql` | `v_fact_drift` | Fait drift PSI |
| `v_dim_mlflow_runs.sql` | `v_dim_mlflow_runs` | Dimension MLflow runs |
| `v_fact_mlflow_metrics.sql` | `v_fact_mlflow_metrics` | Fait métriques MLflow |
| `v_fact_model_production.sql` | `v_fact_model_production` | Snapshot KPI production |
| `v_dim_model_comparison.sql` | `v_dim_model_comparison` | Comparaison 8 modèles |
| `v_fact_prometheus.sql` | `v_fact_prometheus` | Métriques API Prometheus |

## Déploiement

```powershell
gcloud config set project pfe-smart-eng-achraf
bq mk --location=EU --dataset pfe-smart-eng-achraf:campus_omega   # si absent

# Exécuter chaque vue (exemple)
bq query --use_legacy_sql=false < infra/gcp/bigquery/views/v_dim_date.sql
```

Guide complet : `docs/powerbi-gcp-integration-guide.md` (étapes A–G, IAM, DAX, refresh).

## GCS external table (Gold → DirectQuery)

Pour lire le Parquet Gold UM6P **directement sur GCS** sans `bq load` :

1. Suivre [`../BIGLAKE_GOLD_SETUP.md`](../BIGLAKE_GOLD_SETUP.md) (upload GCS, IAM BigQuery SA → bucket).
2. Exécuter [`../create_biglake_gold.sql`](../create_biglake_gold.sql) → crée `um6p_gold_features` (external) + vue `fact_campus_load` (cast TIMESTAMP).
   Parquet stocke `event_ts` en INT64 (nanosecondes) ; le cast `TIMESTAMP_MICROS(DIV(CAST(event_ts AS INT64), 1000))` est dans `fact_campus_load`, pas dans les vues étoile.
3. Déployer les vues ci-dessus (`v_dim_date`, `v_fact_campus_load`, …) **après** `create_biglake_gold.sql`.

GCS cible : `gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet`
