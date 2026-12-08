# Pipeline V2 — UM6P MLOps (pragmatique)

Boucle améliorée par rapport au chemin CSV → train → joblib de la v1, **sans**
prétendre à un Feast/Spark complet en local Windows.

## Implémenté (code réel)

| Brique | Emplacement |
|--------|-------------|
| Contrat de features versionné (`um6p-features-v1`) | `pipeline_2_ai/features/feature_contract.py` |
| Couche Gold locale (parquet + manifest) | `pipeline_2_ai/scripts/build_um6p_gold.py` → `artifacts/um6p/gold/` |
| Train depuis Gold | `train_um6p_forecast.py --from-gold` |
| Online feature cache (mémoire, Redis optionnel) | `serving/online_features.py` |
| API online | `GET/POST /features/online`, `POST /predict/online`, `GET /pipeline/v2/status` |
| Gates (contrat, WAPE, baseline PSI) | `pipeline_v2/gates.py` |
| Orchestrateur | `pipeline_v2/run_pipeline_v2.py` + `workflow.py --step pipeline-v2` |
| Métriques Prometheus | `online_feature_age_seconds`, `predict_from_online_total`, `pipeline_v2_stage` |

## Comment lancer

```bash
cd apps/ml-api

# Gold seulement
make gold-um6p
# ou: python workflow.py --step gold-um6p

# Boucle complète V2 (Gold → train → IF → baseline → gates)
make pipeline-v2

# Gate focalisé (lint scope + tests V2) — utile en CI / pre-MR
make pipeline-v2-check

# Démo jury (inchangée) + chemins online après stack-up
make stack-up
# Swagger: http://localhost:8000/docs  → Pipeline V2 tags
```

## Aspirations (pas encore en code)

- Feast / feature store distribué (le contrat versionné est le substitut local)
- Kafka → Spark → Delta Gold **continu** branché sur l’entraînement servi
  (les jobs Spark médallion existent encore, mais le modèle UM6P servi lit Gold local / CSV)
- MLflow durable Postgres + object store (compose reste SQLite par défaut)
- Lint CI globalement bloquant (`allow_failure` conservé sur le job lint historique ;
  le job `pipeline-v2-check` est bloquant sur le scope V2)

## Compatibilité

- Schémas `Um6pFeatures` / ASHRAE **inchangés**
- `make stack-up` / `start_demo.ps1` / `workflow.py --step um6p` restent valides
- Pipeline V2 est **additif**
