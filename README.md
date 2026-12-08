# CAMPUS Ω

**Real-time smart campus energy supervision for UM6P Benguerir.**

Load forecasting, anomaly detection, and a closed MLOps loop — from MQTT telemetry to executive dashboards.

[![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)](apps/ml-api/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](apps/ml-api/pipeline_2_ai/serving/main.py)
[![LightGBM](https://img.shields.io/badge/model-LightGBM%20WAPE%202.07%25-2F6F4E)](docs/PARTIE_1_DATASCIENCE.md)
[![MLflow](https://img.shields.io/badge/registry-MLflow-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)

| | |
|---|---|
| **Author** | [Achraf ER-RAHOUTI](https://github.com/achrafS133) |
| **Program** | Master Data Science & Artificial Intelligence — Université Moulay Ismail |
| **Partner campus** | Université Mohammed VI Polytechnique (UM6P), Benguerir |
| **Year** | 2025–2026 |
| **Production model** | `um6p-lightgbm-campus` · WAPE **2.066%** · R² **0.960** · RMSE **6.53 kW** |

CAMPUS Ω is an energy digital twin and an operations platform. It ingests campus telemetry, builds a Medallion lakehouse, serves a champion forecasting model and an Isolation Forest, and exposes the result to engineers (Grafana) and decision-makers (Power BI, Command Center).

> **Data honesty.** Reported metrics are computed on a **digital twin**: ASHRAE-derived hourly load profiles placed on a 2024–2025 timeline, plus **real Benguerir weather** (Open-Meteo). They are not certified readings from physical UM6P meters. Feature contracts and APIs are built so live meters can replace the twin without a schema change.

---

## What the platform does

| Capability | How |
|---|---|
| Hourly campus load forecast | LightGBM, chosen after an 8-model MLflow bake-off |
| Unsupervised anomaly detection | Isolation Forest (`um6p-anomaly-if`), ~140 events at ~1% contamination |
| Drift monitoring | Population Stability Index on a 500-observation window (`GET /drift`) |
| Online inference | FastAPI `POST /predict`, `/predict/online`, `/anomaly` |
| Streaming ingestion | EMQX (MQTT) → Kafka, with a quarantine topic for bad payloads |
| Lakehouse | PySpark Medallion (Bronze / Silver / Gold) on Delta Lake, Gold feature contract `um6p-features-v1` |
| Decision surfaces | Grafana + Prometheus, Power BI, React Command Center, multi-agent RAG assistant |

Full project write-up: [docs/PROJECT_DESCRIPTION.md](docs/PROJECT_DESCRIPTION.md).

---

## Architecture

```mermaid
flowchart LR
  subgraph ingest [Ingestion]
    EMQX[EMQX]
    Kafka[Kafka]
  end
  subgraph lake [Medallion]
    Bronze[Bronze]
    Silver[Silver]
    Gold[Gold features]
  end
  subgraph mlops [MLOps]
    Train[Training]
    Registry[MLflow]
    API[FastAPI]
  end
  subgraph consume [Consumption]
    Grafana[Grafana]
    PowerBI[Power BI]
    Center[Command Center]
  end
  EMQX --> Kafka --> Bronze --> Silver --> Gold
  Gold --> Train --> Registry --> API
  API --> Grafana
  API --> Center
  Gold --> PowerBI
```

Hybrid target: the same serving image runs locally in Docker or on GCP (`europe-west1`: Pub/Sub, Cloud Storage, Cloud Run). Local is the source of truth for the jury demo; cloud jobs are optional.

Editable diagrams live in [docs/architecture/](docs/architecture/) (Eraser DSL).

![CAMPUS Ω pipeline](assets/figures/campus_omega_pipeline_v2.png)

---

## Repository layout

```
├── apps/
│   ├── ml-api/          Kafka, Medallion, training, MLflow, FastAPI, Grafana
│   ├── iot-edge/        EMQX, MQTT bridge, edge ONNX, HorizonX
│   ├── brain/           Multi-agent RAG assistant (LangGraph) — :8091
│   └── command-center/  React / Vite portal — :5173
├── data/                Twin timeline and weather (large Kaggle dumps are gitignored)
├── docs/                Architecture, data-science notes, jury guides
├── infra/gcp/           Terraform, Cloud Run, BigQuery views
├── powerbi/             PBIP semantic model and DAX (source of the dashboards)
├── scripts/             Demo, exports, screenshot capture
├── latex_report/        Master's thesis (LaTeX)
├── deliverables/        Jury presentation and progress reports
├── .gitlab-ci.yml       validate → test → monitor → train → build → deploy
└── campus_energy_CLEAN.pbix
```

Open **`campus_energy_CLEAN.pbix` only**. Do not regenerate `.pbix` files from scripts.

---

## Results

Eight forecasting families were trained on a temporal 80/20 split after an operational cut at **2024-05-15** and removal of a January–May outage (3,383 hours, ~19.3% of raw rows).

| Model | Role | Headline |
|---|---|---|
| LightGBM `um6p-lightgbm-campus` | Production forecast | WAPE 2.066% · MAE 4.85 kW · RMSE 6.53 kW · R² 0.9603 |
| Isolation Forest `um6p-anomaly-if` | Anomaly detection | ~140 events, 16 features, no labeled faults |
| PSI monitor | Drift | Sliding window of 500 observations |

Forecast features (`Um6pFeatures`, 23 columns) and anomaly features (`AnomalyFeatures`, 16 columns) are different contracts. Do not send ASHRAE payloads (`square_feet`, `air_temperature`) to UM6P endpoints.

---

## Quick start

**Requirements:** Python 3.11, Docker Desktop, Node.js 18+.

```powershell
# Full local demo: API, IoT, Brain, Command Center, telemetry replay
powershell -File scripts/start_demo.ps1 -Replay -LocalApi

# Pipeline V2 (feature contract → Gold → online predict), after :8000 is healthy
powershell -File scripts/demo_pipeline_v2.ps1 -Seed
```

| Service | URL |
|---|---|
| API (Swagger) | http://localhost:8000/docs |
| Command Center | http://localhost:5173 |
| PFE Brain | http://localhost:8091 |
| MLflow | http://localhost:5000 |
| Grafana | http://localhost:3000 |
| Kafka UI | http://localhost:8080 |
| Prometheus | http://localhost:9090 |
| HorizonX | http://localhost:8888 |

ML commands run from `apps/ml-api/`:

```powershell
cd apps/ml-api
make dev-check       # ruff + pytest — run this before a merge request
make train-um6p      # forecast bake-off
make test-um6p       # WAPE gate
make register-um6p   # MLflow Production stage
```

Copy [`.env.example`](.env.example) to `.env`. Brain settings: [`apps/brain/.env.example`](apps/brain/.env.example). Large ASHRAE CSVs are not in this repository; see [`apps/ml-api/data/README.md`](apps/ml-api/data/README.md).

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness. `?validate=true` runs a sample predict |
| `POST` | `/predict`, `/predict/batch` | Forecast. Batch is capped at 1,000 rows |
| `POST` | `/predict/online` | Forecast from the online feature cache |
| `POST` | `/anomaly` | Isolation Forest score |
| `GET` | `/drift` | PSI versus the training baseline |
| `GET` | `/metrics` | Prometheus scrape |
| `POST` | `/reload-model` | Hot reload of the registered artifact |

Default serving mode is `MODEL_KIND=um6p`. After editing the volume-mounted `serving/main.py`, restart the API container (`make restart` in `apps/ml-api/`). Do not rebuild the image for that change.

---

## Stack

| Layer | Technologies |
|---|---|
| Ingestion | EMQX, Apache Kafka |
| Lakehouse | PySpark, Delta Lake, Parquet Gold, MinIO |
| Learning | LightGBM, scikit-learn Isolation Forest, MLflow |
| Serving | FastAPI, Prometheus, ONNX (edge) |
| Product | Grafana, Power BI, React, LangGraph |
| Delivery | Docker Compose, GitLab CI, GCP Cloud Run (optional) |

---

## Documentation

| Document | Contents |
|---|---|
| [docs/PROJECT_DESCRIPTION.md](docs/PROJECT_DESCRIPTION.md) | CV snippets and full EN/FR description |
| [docs/PARTIE_1_DATASCIENCE.md](docs/PARTIE_1_DATASCIENCE.md) | Twin dataset, outage filter, model comparison |
| [docs/PARTIE_2_MLOPS_ENGINEERING.md](docs/PARTIE_2_MLOPS_ENGINEERING.md) | Streaming, registry, drift, cloud, dashboards |
| [docs/architecture/PIPELINE_V2.md](docs/architecture/PIPELINE_V2.md) | Seven-layer pipeline as built |
| [docs/guide-execution-jury.md](docs/guide-execution-jury.md) | Jury runbook |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branches, checks, what not to commit |

---

## Résumé (FR)

CAMPUS Ω est le Projet de Fin d'Études d'Achraf ER-RAHOUTI (UMI × UM6P Benguerir, 2025–2026) : une plateforme de supervision énergétique de campus. Elle enchaîne l'ingestion IoT (EMQX, Kafka), un lakehouse Medallion (PySpark, Delta Lake), la prévision de charge (**LightGBM, WAPE 2,07 %**), la détection d'anomalies (**Isolation Forest**) et le monitoring de dérive (PSI), servis par **FastAPI** et restitués dans **Grafana**, **Power BI** et un portail React. Les chiffres portent sur un jumeau numérique (profils ASHRAE + météo réelle de Benguerir), pas sur des compteurs physiques certifiés.

---

## License

Academic project, © 2025–2026 Achraf ER-RAHOUTI. Shared for review and portfolio. Third-party datasets (ASHRAE Great Energy Predictor III and others) stay under their original licenses and are not redistributed here.
