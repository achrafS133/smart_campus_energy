# Smart-Eng — Jumeau numérique énergétique UM6P Benguerir

Pipeline end-to-end : Kafka → Spark/Delta → MLflow → FastAPI (UM6P) → Grafana/Prometheus

**Modèle servi par défaut** : XGBoost campus UM6P (`MODEL_KIND=um6p`, WAPE ≈ 2,1 %).
Modèle ASHRAE historique disponible via `MODEL_KIND=ashrae` (schéma de features différent).

## Project Structure

```
project/
├── data/                          # Raw ASHRAE CSV files (extract zip here)
├── pipeline_1_data/               # Data Engineering Pipeline
│   ├── producers/
│   │   ├── consumption_producer.py
│   │   └── weather_producer.py
│   ├── spark_jobs/
│   │   ├── bronze_ingest.py
│   │   ├── silver_transform.py
│   │   └── gold_aggregate.py
│   └── quality/
│       └── dq_checks.py
├── pipeline_2_ai/                 # AI Engineering Pipeline
│   ├── features/
│   │   └── feature_engineering.py
│   ├── training/
│   │   ├── train_xgboost.py
│   │   └── train_lstm.py
│   ├── serving/
│   │   ├── main.py                # FastAPI app
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── optimization/
│       └── rules_engine.py
├── pipeline_3_analytics/          # Analytics Pipeline
│   └── grafana/
│       └── dashboard.json
├── docker-compose.yml             # Kafka + Zookeeper + MLflow + FastAPI
├── requirements.txt
└── workflow.py                    # Master workflow runner
```

## Quick Start

```bash
# 1. Extract ASHRAE data
unzip ashrae-energy-prediction.zip -d data/

# 2. Start infrastructure
docker-compose up -d

# 3. Run full pipeline
python workflow.py --step all

# Or step by step:
python workflow.py --step ingest    # Kafka producers
python workflow.py --step bronze    # Bronze layer
python workflow.py --step silver    # Silver layer
python workflow.py --step gold      # Gold layer
python workflow.py --step features  # Feature engineering
python workflow.py --step train     # Model training
python workflow.py --step serve     # Start FastAPI

# UM6P campus digital twin (same dates as notebook):
    python workflow.py --step um6p       # forecast multi-model + Isolation Forest
    python workflow.py --step um6p-test  # end-to-end smoke test + report
    python workflow.py --step register-um6p  # MLflow registry (Production)
    python workflow.py --step dev-check  # lint + unit tests (pre-MR)
    python workflow.py --step stack-up   # docker compose up (UM6P API)

# Pipeline V2 (Gold contracté + train-from-Gold + online features + gates):
    python workflow.py --step gold-um6p          # build local Gold parquet
    python workflow.py --step pipeline-v2        # Gold → train → IF → baseline → gates
    python workflow.py --step pipeline-v2-check  # lint + tests V2 (bloquant)
```

### Pipeline V2 (amélioré)

Voir le détail honnête (implémenté vs aspirational) :
[`pipeline_2_ai/pipeline_v2/README.md`](pipeline_2_ai/pipeline_v2/README.md)

```bash
make gold-um6p           # artefacts/um6p/gold/*.parquet
make pipeline-v2         # boucle MLOps V2
make pipeline-v2-check   # gate focalisé
# Après stack-up : POST /features/online · POST /predict/online · GET /pipeline/v2/status
```

### Makefile (Linux / macOS / WSL)

```bash
make install-dev    # deps + ruff/black/pytest
make lint           # qualité de code
make test           # tests API
make train-um6p     # entraînement campus + IF
make test-um6p      # smoke test avec gates WAPE
make register-um6p  # enregistrement MLflow
make gold-um6p / pipeline-v2 / pipeline-v2-check
make up / restart   # stack locale (API UM6P sur :8000)
```

Windows : équivalents PowerShell dans `start_local_stack.ps1` ou `docker compose up -d`.

### CI/CD (GitLab)

Pipeline à la racine du repo : `.gitlab-ci.yml`

```
validate → test → train (manual) → build → deploy (manual Cloud Run)
```

Variables CI : `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_SA_KEY`. Détails : `CONTRIBUTING.md`.

UM6P data files (already under `data/`):
- `um6p_hourly_timeline.csv` (2024-01-01 → 2025-12-31)
- `weather_benguerir.csv` (wind + temp/humidity)

Artefacts: `pipeline_2_ai/artifacts/um6p/`

## Cloud deployment (GCP or Azure)

See **`../cloud/README.md`** for Terraform, cloud producers (Pub/Sub / Event Hubs),
batch Medallion on GCS/ADLS, and Cloud Run / AKS deployment.

```bash
python ../cloud/workflow_cloud.py --provider gcp --step all
python ../cloud/workflow_cloud.py --provider azure --step all
```
