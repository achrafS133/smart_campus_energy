# CAMPUS Ω · Smart Campus Energy

[![Repo](https://img.shields.io/badge/GitHub-smart__campus__energy-181717?logo=github)](https://github.com/achrafS133/smart_campus_energy)
[![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)](apps/ml-api/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/serving-FastAPI-009688?logo=fastapi&logoColor=white)](apps/ml-api/pipeline_2_ai/serving/main.py)
[![LightGBM](https://img.shields.io/badge/forecast-WAPE%202.07%25-2F6F4E)](apps/ml-api/pipeline_2_ai/training/train_um6p_forecast.py)
[![MLflow](https://img.shields.io/badge/registry-MLflow-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)

**Master's PFE (UMI × UM6P Benguerir)** — real-time energy supervision, hourly load forecasting, anomaly detection, and MLOps on a campus digital twin.

| | |
|---|---|
| **Author** | [Achraf ER-RAHOUTI](https://github.com/achrafS133) |
| **Full report (PDF)** | [`deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf`](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf) |
| **Production models** | `um6p-lightgbm-campus` · `um6p-anomaly-if` |
| **Serving** | `MODEL_KIND=um6p` · FastAPI `:8000` |

> **Scope of results.** Metrics come from a **digital twin** (ASHRAE-derived hourly profiles on 2024–2025 + **real Benguerir weather**). They are not certified UM6P meter readings. Schemas and APIs are ready for live sensor hookup.

---

## At a glance

| Pillar | What you get |
|---|---|
| **Ingestion** | EMQX (MQTT) → Kafka · replay or live telemetry · quarantine topic for bad payloads |
| **Lakehouse** | Medallion Bronze → Silver → Gold · feature contract `um6p-features-v1` · ~13.9k operational hours |
| **Forecast** | LightGBM champion after **8-model** MLflow comparison · **WAPE 2.07%** |
| **Anomalies** | Isolation Forest · **~140** flagged events (~1% contamination) · no labeled faults |
| **Drift** | PSI vs training baseline (`GET /drift`) · scheduled CI checks |
| **Automation** | GitLab CI: lint → test → monitor → train → build → optional Cloud Run deploy |
| **Engineering dashboards** | Grafana + Prometheus (latency, PSI, anomaly counters) |
| **Executive BI** | Power BI — Executive, MLOps, Drift, IoT (semantic model + `campus_energy_CLEAN.pbix`) |
| **AI assistant** | **PFE Brain** — 6-agent LangGraph RAG to explain the platform to operators and jury |
| **Portal** | React **Command Center** — health strip, campus graph, drift & audit views |

---

## Architecture

```mermaid
flowchart LR
  subgraph edge [IoT]
    EMQX[EMQX]
    Kafka[Kafka]
  end
  subgraph data [Lakehouse]
    B[Bronze]
    S[Silver]
    G[Gold]
  end
  subgraph ml [MLOps]
    ML[MLflow]
    API[FastAPI]
  end
  subgraph ui [Surfaces]
    GF[Grafana]
    PBI[Power BI]
    CC[Command Center]
    BR[Brain RAG]
  end
  EMQX --> Kafka --> B --> S --> G
  G --> ML --> API
  API --> GF
  API --> CC
  G --> PBI
  BR --> CC
```

![Pipeline V2 — as built](assets/figures/pipeline_v2_as_built.png)

---

## Tools & stack

| Layer | Tools | Role in CAMPUS Ω |
|---|---|---|
| **IoT / streaming** | [EMQX](https://www.emqx.io/), [Apache Kafka](https://kafka.apache.org/), Kafka UI | MQTT ingest, durable topics (`campus.sensors.raw`, `raw_consumption`, …) |
| **Processing** | [PySpark](https://spark.apache.org/), [Delta Lake](https://delta.io/), MinIO | Medallion streaming/batch; S3-compatible object storage locally |
| **Features** | `um6p-features-v1`, Gold Parquet, online cache | 23 forecast + 16 anomaly features; causal lags after outage filter |
| **ML** | [LightGBM](https://lightgbm.readthedocs.io/), [scikit-learn](https://scikit-learn.org/) Isolation Forest | Forecast + unsupervised anomaly scoring |
| **MLOps** | [MLflow](https://mlflow.org/), `workflow.py`, Makefile | Experiments, registry, Production promotion, WAPE gates |
| **API** | [FastAPI](https://fastapi.tiangolo.com/), Uvicorn, Prometheus client | `/predict`, `/predict/online`, `/anomaly`, `/drift`, `/metrics` |
| **Observability** | [Prometheus](https://prometheus.io/), [Grafana](https://grafana.com/) | SRE view: latency histograms, PSI, prediction/anomaly counters |
| **BI** | [Power BI](https://www.microsoft.com/power-platform/products/power-bi), DAX, PBIP under `powerbi/` | Executive KPIs, model comparison, drift heatmaps, IoT flux |
| **Frontend** | React 19, Vite, Recharts, Cytoscape | Command Center `:5173` |
| **AI assistant** | LangGraph, FlashRank, MiniLM (embed), NVIDIA NIM / Ollama (LLM) | PFE Brain `:8091` — architecture, ML, and MLOps Q&A |
| **Edge (optional)** | HorizonX, ONNX | IoT stack demo `:8888` |
| **CI/CD** | GitLab CI, Docker, Terraform (`infra/gcp/`) | Image build; manual Cloud Run; drift schedule |
| **Cloud (mirror)** | GCP Pub/Sub, GCS, Cloud Run, BigQuery views | Same logic as local stack in `europe-west1` |

**Languages:** Python 3.11 (pipelines, ML, API) · TypeScript/React (UI) · SQL/DAX (BI) · LaTeX (thesis, not duplicated in this repo).

---

## Automation & quality gates

End-to-end lifecycle is defined in [`.gitlab-ci.yml`](.gitlab-ci.yml):

```text
validate → test → monitor → train → build → deploy
```

| Stage | What runs automatically |
|---|---|
| **validate** | `ruff` + `black` on serving, features, training scripts |
| **test** | Pytest on UM6P FastAPI contracts (`test_um6p_api.py`) |
| **monitor** | Scheduled `drift-check` — calls `/drift`, compares PSI to threshold (0.25) |
| **train** | UM6P retrain + smoke WAPE gate (`make test-um6p`) |
| **build** | Docker image `smart-eng-api` to GitLab Container Registry |
| **deploy** | Manual job to **Google Cloud Run** (production API URL in CI vars) |

Local orchestration (same steps as the jury demo):

```powershell
cd apps/ml-api
make dev-check          # lint + tests before any merge
make train-um6p         # 8-model bake-off
make test-um6p          # WAPE < ~3% gate
make register-um6p      # MLflow Production
make stack-up           # Docker: Kafka, MLflow, API, Grafana, …
```

One-command demo: `powershell -File scripts/start_demo.ps1 -Replay -LocalApi`

---

## Model accuracy & reliability

Training window: **operational start 2024-05-15** · January–May outage removed (**3,383 h**, ~19.3% of raw rows) · temporal 80/20 split · **13,993** Gold rows.

### Forecast (production)

| Metric | Value |
|---|---|
| **Model** | LightGBM `um6p-lightgbm-campus` |
| **WAPE** | **2.066%** |
| **MAE** | 4.848 kW |
| **RMSE** | 6.529 kW |
| **R²** | 0.9603 |

Eight families were compared under MLflow (baseline persistence, Ridge, ElasticNet, RF, ExtraTrees, HistGBM, LightGBM, XGBoost). LightGBM generalizes best on campus cyclic features + Benguerir weather without leaking target into lags (`shift(1)`).

### Anomaly detection

| Item | Value |
|---|---|
| **Model** | Isolation Forest `um6p-anomaly-if` |
| **Pipeline** | RobustScaler → IF (300 estimators, ~1% contamination) |
| **Features** | 16 (`AnomalyFeatures` — residuals, z-score, pole shares) |
| **Output** | ~**140** anomalous hours in evaluation |

### Drift monitoring

PSI on a **500-sample** sliding window vs `um6p_drift_baseline.json`. During IoT **replay**, PSI can read **significant** — expected distribution shift vs static training baseline, not necessarily model failure.

---

## Power BI dashboards

Canonical Desktop file: **`campus_energy_CLEAN.pbix`** (open manually only — do not script-edit `.pbix`).

Semantic source lives in [`powerbi/`](powerbi/) (PBIP, DAX). Typical pages aligned with the thesis:

| Page | Audience | Content |
|---|---|---|
| **Executive** | Direction campus | WAPE gauge, load timeline, service health |
| **MLOps** | Data / ML engineers | Model comparison, MLflow metrics, feature importance |
| **Drift** | MLOps / qualité | PSI global + per-feature, baseline vs current distributions |
| **IoT** | Exploitation | MQTT/Kafka flux, anomalies timeline, edge status |

Data paths: Gold sample CSV / exports under `data/powerbi_exports/` · optional BigQuery views in `infra/gcp/bigquery/views/`.

---

## PFE Brain — AI assistant

Multi-agent **Graph-RAG** assistant for explaining the project ([`apps/brain/`](apps/brain/), port **8091**).

```text
Orchestrator → Memory / Graph → Planner (LLM) → Critic
```

| Capability | Detail |
|---|---|
| **RAG** | Project docs, metrics, architecture entities (~28 nodes) |
| **Retrieval** | `all-MiniLM-L6-v2` + FlashRank rerank (optional NVIDIA embed) |
| **LLM** | OpenRouter / NVIDIA NIM / Ollama — configured via `apps/brain/.env` |
| **API** | `/query`, `/query/stream`, `/graph`, `/health` |
| **Use case** | Jury Q&A, operator runbooks, audit narrative generation |

Start: `.\scripts\start.ps1` inside `apps/brain/` after API `:8000` is up.

---

## Repository (what matters on GitHub)

This mirror is **code-first**: platform sources, one PDF report, BI semantics — not the full jury doc tree (kept locally / on GitLab).

```
smart_campus_energy/
├── apps/
│   ├── ml-api/           # Kafka, Medallion, training, FastAPI, Grafana provisioning
│   ├── iot-edge/         # EMQX, MQTT→Kafka, HorizonX
│   ├── brain/            # LangGraph RAG assistant
│   └── command-center/   # React portal
├── powerbi/              # PBIP + DAX (dashboard source)
├── infra/gcp/            # Terraform, Cloud Run, BigQuery
├── scripts/              # start_demo.ps1, exports
├── assets/figures/       # Architecture & ML charts for README
├── deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf
├── campus_energy_CLEAN.pbix
└── .gitlab-ci.yml
```

Large Kaggle/ASHRAE dumps and trained `*.pkl` artifacts are **not** in git — see [`apps/ml-api/data/README.md`](apps/ml-api/data/README.md).

---

## Quick start

**Prerequisites:** Docker Desktop · Python 3.11 · Node 18+

```powershell
powershell -File scripts/start_demo.ps1 -Replay -LocalApi
powershell -File scripts/demo_pipeline_v2.ps1 -Seed   # after :8000 healthy
```

| Service | URL |
|---|---|
| API Swagger | http://localhost:8000/docs |
| Command Center | http://localhost:5173 |
| PFE Brain | http://localhost:8091 |
| Grafana (`admin` / `smarteng123`) | http://localhost:3000 |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |

Copy [`.env.example`](.env.example) → `.env` and [`apps/brain/.env.example`](apps/brain/.env.example) → `apps/brain/.env`.

---

## API (UM6P schema)

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health; `?validate=true` smoke predict |
| `POST` | `/predict` · `/predict/batch` | Forecast (`Um6pFeatures`, batch ≤ 1000) |
| `POST` | `/predict/online` | Forecast from online feature cache |
| `POST` | `/anomaly` | Isolation Forest (`AnomalyFeatures`) |
| `GET` | `/drift` | PSI report |
| `GET` | `/metrics` | Prometheus |
| `POST` | `/reload-model` | Hot reload from MLflow artifact path |

Do **not** mix `AshraeFeatures` (`square_feet`, …) with UM6P endpoints.

---

## Résumé (FR)

**CAMPUS Ω** industrialise la chaîne **capteurs → lakehouse → ML → décision** pour le campus UM6P : streaming **EMQX/Kafka**, Medallion **PySpark/Delta**, prévision **LightGBM (WAPE 2,07 %, R² 0,96)**, anomalies **Isolation Forest**, dérive **PSI**, **CI/CD GitLab** automatisée, supervision **Grafana/Prometheus**, tableaux de bord **Power BI** (Executive, MLOps, Drift, IoT) et assistant **IA multi-agent (PFE Brain)**. Rapport complet : [RAPPORT_PFE_CAMPUS_OMEGA.pdf](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf). Résultats sur **jumeau numérique** + météo Benguerir, pas compteurs physiques certifiés.

---

## License & contact

Academic portfolio project © 2025–2026 **Achraf ER-RAHOUTI**. ASHRAE and other third-party datasets are not redistributed here.

**Issues:** [GitHub Issues](https://github.com/achrafS133/smart_campus_energy/issues) · **GitLab (CI source):** private group pipeline on `apps/ml-api`.