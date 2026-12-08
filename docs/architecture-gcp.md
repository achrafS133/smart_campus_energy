# Architecture hybride — Local ↔ GCP (CAMPUS Ω)

Ce document décrit comment la stack locale de développement/démo **miroir** le déploiement cloud GCP du projet CAMPUS Ω (jumeau numérique énergétique UM6P Benguerir), sans dupliquer la logique métier.

---

## Vue d'ensemble

Le projet suit une architecture **hybride** : la même image FastAPI et les mêmes artefacts MLflow servent en local (Docker Compose) et en production (Cloud Run). Seuls les composants d'infrastructure changent ; le schéma de features UM6P, le modèle LightGBM campus et le moniteur PSI restent identiques.

```mermaid
flowchart LR
  subgraph Local["Stack locale (docker-compose)"]
    IOT[IoT / EMQX / Kafka]
    MINIO[(MinIO S3 :9000)]
    MLF_L[MLflow :5000]
    API_L[FastAPI smart-eng-api :8000]
    GRAF[Grafana / Prometheus]
    IOT --> MINIO
    IOT --> API_L
    API_L --> MLF_L
    API_L --> GRAF
  end

  subgraph GCP["GCP (europe-west1)"]
    PS[Pub/Sub]
    GCS_RAW[(GCS raw bucket)]
    GCS_DELTA[(GCS delta bucket)]
    CR[Cloud Run smart-eng-api]
    PS --> GCS_RAW
    GCS_RAW --> GCS_DELTA
    CR --> GCS_DELTA
  end

  Local -.->|"même Dockerfile / env MODEL_KIND=um6p"| GCP
```

---

## Correspondance des composants

| Rôle | Local | GCP |
|------|-------|-----|
| **Ingestion streaming** | Kafka `:9092` + EMQX MQTT `:1883` | Pub/Sub (`raw_consumption`, `raw_weather`) |
| **Stockage objet / Medallion** | MinIO `:9000` / `:9001` (Delta, artefacts S3) | GCS `smart-eng-raw-*` (Bronze) + `smart-eng-delta-*` (Silver/Gold Parquet) |
| **Traitement batch** | Spark local / scripts Gold UM6P | `batch_medallion_gcs.py` (Parquet via gcloud) ou Dataproc Serverless |
| **Tracking ML** | MLflow `:5000` (SQLite + volume local) | MLflow local ou Vertex AI ; registre `um6p-lightgbm-campus` |
| **Serving API** | `smart-eng-api` Docker `:8000` | Cloud Run `smart-eng-api` (HTTPS, région `europe-west1`) |
| **Observabilité** | Prometheus `:9090` + Grafana `:3000` | Cloud Logging + métriques Cloud Run ; dashboards Grafana locaux pour la démo jury |
| **CI/CD déploiement** | `make stack-up` / `workflow.py --step stack-up` | GitLab job `deploy-cloud-run` (`.gitlab-ci.yml`) + `infra/gcp/gcp/deploy_api.ps1` |

---

## Variables d'environnement clés

Les templates sont dans `infra/gcp/env/gcp.env.example` et `apps/ml-api/.env.gcp`.

| Variable | Usage |
|----------|--------|
| `CLOUD_PROVIDER=gcp` | Sélectionne les scripts cloud (`infra/gcp/workflow_cloud.py`) |
| `GCP_PROJECT_ID` | Projet GCP (ex. `pfe-smart-eng-achraf`) |
| `GCP_REGION` | Région Cloud Run / buckets (défaut `europe-west1`) |
| `GCS_RAW_BUCKET` | Bronze — données brutes (`gs://…/ashrae/`) |
| `GCS_DELTA_BUCKET` | Silver/Gold — Parquet Medallion |
| `GOOGLE_APPLICATION_CREDENTIALS` | Chemin JSON compte de service (CI/CD) ; en local, `gcloud auth login` suffit via `gcloud_util.py` |
| `MLFLOW_TRACKING_URI` | URI MLflow (local `:5000` en dev) |
| `MODEL_KIND=um6p` | Active le schéma campus UM6P (LightGBM + IF + drift PSI) |

> **Note :** le projet utilise `GCS_RAW_BUCKET` / `GCS_DELTA_BUCKET` plutôt qu'un unique `GCS_BUCKET_NAME`. Les deux buckets sont provisionnés par Terraform (`infra/gcp/gcp/terraform/main.tf`).

---

## Parcours de données

### 1. Local (démo jury)

1. **Telemetry loop** (`TELEMETRY_LOOP_ENABLED=1` dans `docker-compose.yml`) : replay des features campus → MQTT/Kafka → inférence automatique `/predict/online` + `/anomaly`.
2. **MLflow** enregistre runs d'entraînement (`make train-um6p`, `workflow.py --step um6p`).
3. **MinIO** (stack IoT `apps/iot-edge/infra/docker/`) stocke les artefacts S3-compatibles pour MLflow et Delta.
4. **Drift PSI** exposé sur `GET /drift` et métrique Prometheus `feature_drift_psi`.

### 2. Cloud GCP

1. **Upload Bronze** : `python infra/gcp/scripts/upload_to_gcs.py` → `gs://smart-eng-raw-*/ashrae/`.
2. **Medallion batch** : `python infra/gcp/scripts/batch_medallion_gcs.py` → Bronze/Silver/Gold Parquet sur `gs://smart-eng-delta-*/`.
3. **Streaming** (optionnel) : `infra/gcp/producers/pubsub_consumption_producer.py`.
4. **Deploy API** : `infra/gcp/gcp/deploy_api.ps1` ou job GitLab `deploy-cloud-run` → Cloud Run avec les mêmes variables `MODEL_KIND`, `UM6P_MODEL_PATH`, `UM6P_DRIFT_BASELINE_PATH`.

L'orchestrateur unifié est `infra/gcp/workflow_cloud.py` (`--provider gcp --step upload|medallion|deploy-api|all`).

---

## MinIO ↔ GCS : même rôle, interfaces différentes

Il n'existe pas de script de synchronisation bidirectionnelle MinIO↔GCS : les deux jouent le **même rôle logique** (object storage Medallion + artefacts) avec des API compatibles S3 (MinIO) vs native GCS.

| Couche | MinIO (local) | GCS (cloud) |
|--------|---------------|-------------|
| Bronze | volumes Docker / buckets Delta IoT | `gs://smart-eng-raw-*/ashrae/` |
| Gold features | `pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet` | `gs://smart-eng-delta-*/gold/hourly_features/data.parquet` |

Les scripts cloud (`upload_to_gcs.py`, `batch_medallion_gcs.py`) utilisent `gcloud storage cp` via `infra/gcp/scripts/gcloud_util.py`, ce qui permet l'authentification par compte utilisateur (`gcloud auth login`) sans fichier JSON en développement.

---

## Stack locale — points d'entrée

| Service | URL | Rôle |
|---------|-----|------|
| FastAPI | http://localhost:8000/docs | Prédiction, drift, MLOps |
| MLflow | http://localhost:5000 | Expériences & registre modèles |
| MinIO Console | http://localhost:9001 | Artefacts S3 / Delta |
| Kafka UI | http://localhost:8080 | Topics consommation |
| Grafana | http://localhost:3000 | Dashboard campus |

Démarrage : `cd apps/ml-api && make stack-up` ou `powershell -File scripts/start_demo.ps1`.

---

## Déploiement Cloud Run (résumé)

Infrastructure Terraform : buckets GCS, topics Pub/Sub, APIs activées (`storage`, `pubsub`, `run`, `dataproc`, `artifactregistry`).

```powershell
cd infra\gcp\gcp\terraform
terraform apply

cd ..\..
$env:GCP_PROJECT_ID = "pfe-smart-eng-achraf"
$env:GCP_REGION = "europe-west1"
powershell -File gcp\deploy_api.ps1
```

Le service Cloud Run expose les mêmes endpoints que l'API locale : `/health`, `/predict`, `/anomaly`, `/drift`, `/metrics`.

---

## Export Power BI

Les snapshots pour Power BI Desktop sont générés depuis les endpoints live :

```powershell
python scripts/export_powerbi_data.py --output-dir data/powerbi_exports
```

Fichiers produits : runs MLflow, métriques modèle, scores PSI drift, échantillon Gold, métriques Prometheus.

---

## Références

- Stack locale : `apps/ml-api/docker-compose.yml`
- Cloud pipeline : `infra/gcp/README.md`
- CI/CD : `.gitlab-ci.yml` (stage `deploy-cloud-run`)
- Workflow local : `apps/ml-api/workflow.py`
- Plan dashboards : `docs/powerbi-dashboard-plan.md`
