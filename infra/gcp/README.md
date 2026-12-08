# ML API — Cloud Pipeline (GCP & Azure)

Cloud deployment for the **ML API stack** (`apps/ml-api`) on **GCP** or **Azure**, parallel to the local
`docker-compose` workflow.

```
PFE_IDEA/
├── apps/ml-api/      ← local pipeline (Kafka → Spark → MLflow → FastAPI)
└── infra/gcp/        ← cloud extensions (this folder)
    ├── config/       ← shared settings (CLOUD_PROVIDER env)
    ├── env/          ← .env templates (gcp / azure)
    ├── gcp/          ← Terraform + deploy scripts
    ├── azure/        ← Terraform + deploy scripts
    ├── producers/    ← Pub/Sub (GCP) / Event Hubs (Azure)
    ├── spark/        ← batch Medallion on GCS / ADLS
    ├── k8s/          ← AKS deployment manifest
    └── workflow_cloud.py
```

---

## Architecture comparison

| Component | Local | GCP | Azure |
|-----------|-------|-----|-------|
| Raw data | `project/data/` | GCS `gs://.../ashrae/` | ADLS `abfss://.../raw/ashrae` |
| Streaming | Kafka | Pub/Sub | Event Hubs (Kafka API) |
| Processing | Spark local | Dataproc Serverless | Synapse Spark / local spark-submit |
| Delta Lake | `project/delta/` | GCS bucket | ADLS Gen2 |
| ML tracking | MLflow :5000 | Vertex AI / MLflow | Azure ML |
| API | FastAPI :8000 | Cloud Run | AKS / Container Apps |
| BI | Grafana | Looker Studio | Power BI + Synapse |

---

## Prerequisites

### GCP
- GCP account + project with billing enabled
- `gcloud` CLI authenticated
- `terraform` >= 1.5
- `gsutil`, Docker

### Azure
- Azure subscription
- `az` CLI logged in
- `terraform` >= 1.5
- Docker (for ACR push)

### Both
- Python 3.11+, ASHRAE data in `project/data/`
- Optional: Apache Spark locally for Azure batch path

---

## Quick start — GCP

### 1. Provision infrastructure

```powershell
cd infra\gcp\gcp\terraform
copy terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your GCP project ID

terraform init
terraform apply
terraform output env_snippet
```

### 2. Configure environment

```powershell
cd apps\ml-api
copy ..\cloud\env\gcp.env.example .env
# Fill in values from terraform output

$env:CLOUD_PROVIDER = "gcp"
$env:GCP_PROJECT_ID = "your-project-id"
$env:GCS_RAW_BUCKET = "smart-eng-raw-your-project-id"
$env:GCS_DELTA_BUCKET = "smart-eng-delta-your-project-id"
gcloud auth application-default login
```

### 3. Upload ASHRAE data

```powershell
gsutil -m cp -r data/* gs://smart-eng-raw-YOUR_ID/ashrae/
```

### 4. Run cloud workflow

```powershell
cd apps\ml-api

# Streaming ingest (Pub/Sub)
python ..\cloud\producers\pubsub_consumption_producer.py

# Batch Medallion (Bronze→Silver→Gold on GCS)
python ..\cloud\spark\batch_medallion_cloud.py
# Or on Dataproc:
# gcloud dataproc batches submit pyspark ..\cloud\spark\batch_medallion_cloud.py ...

# Train models (uses local MLflow or point MLFLOW_TRACKING_URI to cloud)
python pipeline_2_ai\training\train_xgboost.py

# Deploy API to Cloud Run
powershell ..\cloud\gcp\deploy_api.ps1
```

### Or use orchestrator

```powershell
cd apps\ml-api
python ..\cloud\workflow_cloud.py --provider gcp --step all
```

### Continue pipeline (after initial setup)

```powershell
cd infra\gcp

# Fix: use ASCII-only script (no parse errors)
powershell -File run_gcp_continue.ps1 -Step verify
powershell -File run_gcp_continue.ps1 -Step ingest
powershell -File run_gcp_continue.ps1 -Step train    # MLflow + features + XGBoost
powershell -File run_gcp_continue.ps1 -Step medallion
```

**ML train manual steps** (if train step fails):

```powershell
cd apps\ml-api
docker compose up -d mlflow          # http://localhost:5000
pip install "mlflow==2.11.0"       # must match Docker MLflow server
python ..\cloud\scripts\prepare_ml_data.py --max-buildings 50
python pipeline_2_ai\features\feature_engineering.py
python pipeline_2_ai\training\train_xgboost.py
powershell ..\cloud\gcp\deploy_api.ps1
```

**Current project:** `pfe-smart-eng-achraf` · region `europe-west1`

| Step | Status |
|------|--------|
| GCS raw upload | `gs://smart-eng-raw-pfe-smart-eng-achraf/ashrae/` |
| Medallion Parquet | `gs://smart-eng-delta-pfe-smart-eng-achraf/` (Bronze/Silver/Gold) |
| Pub/Sub topics | `raw_consumption`, `raw_weather` |
| Pub/Sub streaming | `pubsub_consumption_producer.py --max-rows 5000` |
| ML + Cloud Run | run `--step train` then `deploy_api.ps1` |

Use `batch_medallion_gcs.py` on Windows (no Spark/Java). Do **not** use `batch_medallion_cloud.py` locally.

---

## Quick start — Azure

### 1. Provision infrastructure

```powershell
cd infra\gcp\azure\terraform
copy terraform.tfvars.example terraform.tfvars
# Edit: unique storage_account_name and acr_name

az login
terraform init
terraform apply
terraform output env_snippet
terraform output -raw eventhub_connection_string
```

### 2. Configure environment

```powershell
cd apps\ml-api
copy ..\cloud\env\azure.env.example .env

$env:CLOUD_PROVIDER = "azure"
$env:AZURE_STORAGE_ACCOUNT = "smartengdldev001"
$env:AZURE_CONTAINER = "delta"
$env:AZURE_EVENTHUB_NAMESPACE = "smart-eng-eh"
$env:KAFKA_BOOTSTRAP_SERVERS = "smart-eng-eh.servicebus.windows.net:9093"
$env:EVENTHUB_CONNECTION_STRING = "<from terraform output>"
$env:AZURE_STORAGE_KEY = "<storage account key from portal>"
```

### 3. Upload data

```powershell
az storage blob upload-batch `
  --destination delta/raw/ashrae `
  --source data `
  --account-name smartengdldev001 `
  --auth-mode login
```

### 4. Run cloud workflow

```powershell
# Streaming ingest (Event Hubs Kafka API)
python ..\cloud\producers\eventhub_consumption_producer.py

# Batch Medallion on ADLS
spark-submit --packages io.delta:delta-spark_2.12:3.1.0 `
  ..\cloud\spark\batch_medallion_cloud.py

# Train + deploy
python pipeline_2_ai\training\train_xgboost.py
powershell ..\cloud\azure\deploy_api.ps1
kubectl apply -f ..\cloud\k8s\smart-eng-api.yaml
```

### Or use orchestrator

```powershell
python ..\cloud\workflow_cloud.py --provider azure --step all
```

---

## Workflow steps (`workflow_cloud.py`)

| Step | GCP | Azure |
|------|-----|-------|
| `terraform` | `gcp/terraform/` | `azure/terraform/` |
| `upload` | `gsutil cp` | `az storage blob upload-batch` |
| `ingest` | Pub/Sub producer | Event Hub producer |
| `medallion` | Dataproc batch | spark-submit |
| `train` | XGBoost + LSTM | XGBoost + LSTM |
| `deploy-api` | Cloud Run | ACR + AKS |

```powershell
python cloud/workflow_cloud.py --provider gcp --step medallion
python cloud/workflow_cloud.py --provider azure --step ingest
```

---

## Environment variables

See `env/gcp.env.example` and `env/azure.env.example`.

Key variable: **`CLOUD_PROVIDER`** = `local` | `gcp` | `azure`

All paths resolved in `config/settings.py`:
- `delta_base` → Bronze/Silver/Gold Delta paths
- `kafka_bootstrap` → Event Hubs endpoint (Azure) or local Kafka
- `mlflow_uri` → training tracking server

---

## PFE presentation story

| Pipeline | Stack | Demo |
|----------|-------|------|
| **Pipeline 1** (`smart-campus-iot`) | Local MQTT + Azure Terraform target | Live dashboard Chrome |
| **Pipeline 2 local** | Docker Kafka + Spark | `workflow.py --step all` |
| **Pipeline 2 GCP** | GCS + Pub/Sub + Dataproc + Cloud Run | Cloud console screenshots |
| **Pipeline 2 Azure** | ADLS + Event Hubs + Synapse/AKS + Power BI | Unified with UM6P |

---

## Cost tips (student / free tier)

- **GCP**: use Dataproc Serverless (pay per batch), Cloud Run free tier, GCS nearline after 30 days
- **Azure**: Event Hubs Standard (1 TU), ADLS LRS, ACR Basic — delete RG after demo
- Always run `terraform destroy` when done

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `Connection refused` Kafka | Start docker-compose OR use cloud producers |
| GCS access denied | `gcloud auth application-default login` + check SA IAM |
| ADLS abfss error | Set `AZURE_STORAGE_KEY` in env |
| Event Hub auth fail | Set `EVENTHUB_CONNECTION_STRING` from terraform output |
| Dataproc batch fails | Upload job + deps to GCS staging bucket first |

---

## File map

```
cloud/
├── README.md                          ← this file
├── workflow_cloud.py                  ← orchestrator
├── config/settings.py                 ← path resolver
├── env/gcp.env.example
├── env/azure.env.example
├── gcp/terraform/                     ← GCS + Pub/Sub + SA + ACR
├── gcp/deploy_api.ps1                   ← Cloud Run deploy
├── azure/terraform/                   ← ADLS + Event Hubs + ACR
├── azure/deploy_api.ps1                 ← ACR push
├── producers/
│   ├── pubsub_consumption_producer.py
│   └── eventhub_consumption_producer.py
├── spark/batch_medallion_cloud.py       ← Bronze→Silver→Gold batch
└── k8s/smart-eng-api.yaml               ← AKS manifest
```
