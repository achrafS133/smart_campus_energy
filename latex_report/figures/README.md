# CAMPUS Ω — Smart Campus Energy

[![GitLab CI](https://gitlab.com/achrafS133-group/pfe-smart-campus-energy/badges/master/pipeline.svg)](https://gitlab.com/achrafS133-group/pfe-smart-campus-energy/-/pipelines)

**Plateforme intelligente de prédiction et d'optimisation énergétique** pour le campus UM6P Benguerir — jumeau numérique, streaming IoT, Medallion, MLOps.

| | |
|---|---|
| **Auteur** | Achraf ER-RAHOUTI |
| **Institution** | UMI / UM6P Benguerir |
| **Année** | 2025–2026 |
| **Modèle prod.** | LightGBM campus · WAPE ≈ 2,1 % |

---

## Executive overview

CAMPUS Ω est un **jumeau numérique énergétique** qui combine :

- **Prévision de charge** (LightGBM, MLflow, FastAPI) sur profils campus UM6P
- **Détection d'anomalies** (Isolation Forest) et **surveillance du drift** (PSI)
- **Streaming IoT** (MQTT → Kafka → Spark) avec inférence edge ONNX
- **Command Center** React — graphe campus 3D, drift, audit, health strip
- **PFE Brain** — chatbot RAG multi-agent pour expliquer le projet au jury

> Les données UM6P sont un **jumeau numérique** (profils ASHRAE cyclés + météo réelle Benguerir), pas des compteurs campus en direct.

---

## Documentation PFE — Partie 1 & Partie 2

Guides jury-ready couvrant l'ensemble du projet :

| Partie | Document | Contenu |
|--------|----------|---------|
| **Partie 1 — Data Science** | [`docs/PARTIE_1_DATASCIENCE.md`](docs/PARTIE_1_DATASCIENCE.md) | Dataset jumeau UM6P, EDA, filtre outage, 8 modèles, LightGBM WAPE 2,07 %, notebooks, figures |
| **Partie 2 — MLOps & Engineering** | [`docs/PARTIE_2_MLOPS_ENGINEERING.md`](docs/PARTIE_2_MLOPS_ENGINEERING.md) | Pipeline IoT→Kafka→MLflow→FastAPI→Cloud Run, Docker, drift PSI, CI/CD, GCP, dashboards, Brain |

---

## Architecture

![CAMPUS Ω — Pipeline V2](assets/figures/campus_omega_pipeline_v2.png)

*Diagramme éditable : [Eraser — CAMPUS Ω workspace](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy) · Export HD : [`assets/figures/campus_omega_pipeline_v2.png`](assets/figures/campus_omega_pipeline_v2.png)*

### Pipeline V1 vs V2 (honnête)

| | V1 (baseline) | V2 (as-built) |
|---|---------------|---------------|
| Data | CSV → train | **Contract → Gold parquet → train** |
| Online | `POST /predict` (body features) | **`POST /predict/online`** + cache |
| Gates | Smoke WAPE | **Contract + WAPE + PSI + CI `pipeline-v2-check`** |
| Target (pas encore) | — | GraphQL, persistance RAG, Feast continu, failover Ollama auto |

Documentation détaillée :

- [`docs/PARTIE_1_DATASCIENCE.md`](docs/PARTIE_1_DATASCIENCE.md) — data science, modèles, notebook soutenance
- [`docs/PARTIE_2_MLOPS_ENGINEERING.md`](docs/PARTIE_2_MLOPS_ENGINEERING.md) — pipeline MLOps, cloud, dashboards
- [`docs/architecture/PIPELINE_V2.md`](docs/architecture/PIPELINE_V2.md) — pipeline 7 couches, stacks complémentaires
- [`docs/operations/MONOREPO_MAP.md`](docs/operations/MONOREPO_MAP.md) — navigation jury / arborescence
- [`docs/architecture/README.md`](docs/architecture/README.md) — vue d'ensemble technique

---

## Applications (`apps/`)

| App | Rôle | Port | Démarrage |
|-----|------|------|-----------|
| [`apps/ml-api/`](apps/ml-api/) | Pipeline Data + AI : Kafka, LightGBM, MLflow, FastAPI, drift | `:8000` | `docker compose up -d` dans `apps/ml-api/` |
| [`apps/iot-edge/`](apps/iot-edge/) | Pipeline IoT : MQTT, EMQX, Spark, ONNX edge, HorizonX | `:8888` | `docker compose up -d emqx` dans `apps/iot-edge/infra/docker/` |
| [`apps/brain/`](apps/brain/) | Chatbot RAG multi-agent (LangGraph, NVIDIA NIM / Ollama) | `:8091` | `.\scripts\start.ps1` dans `apps/brain/` |
| [`apps/command-center/`](apps/command-center/) | Portail React — graphe campus, drift, audit, health | `:5173` | `npm run dev` dans `apps/command-center/` |

---

## Quick start — démo jury

**Prérequis :** Python 3.11+, Docker Desktop, Node.js 18+

```powershell
# Stack complète (~5 min) : ML API, IoT, Brain, Command Center + replay
powershell -File scripts/start_demo.ps1 -Replay -LocalApi

# Pipeline V2 — 5 étapes (après :8000 healthy)
powershell -File scripts/demo_pipeline_v2.ps1 -Seed
```

| Service | URL |
|---------|-----|
| Command Center | http://localhost:5173/ |
| FastAPI (docs) | http://localhost:8000/docs |
| PFE Brain | http://localhost:8091/ |
| HorizonX (IoT) | http://localhost:8888/ |
| MLflow | http://localhost:5000/ |
| Grafana | http://localhost:3000/ |
| Kafka UI | http://localhost:8080/ |

### Tests

```powershell
cd apps/command-center && npm run build
cd apps/ml-api && make dev-check          # ou pytest pipeline_2_ai/serving/tests/test_um6p_api.py -q
```

---

## Choix modèle production

| Contexte | Meilleur MAPE CV | Modèle prod. |
|----------|------------------|--------------|
| 80k samples, 3-fold CV | Persistence **7,5 %** | — |
| 424k samples, multi-bâtiments | LightGBM **~2,1 %** WAPE | **LightGBM** (MLflow) |

Persistence = baseline ; LightGBM = généralisation + MLOps.

---

## Livrables

| Fichier | Description |
|---------|-------------|
| `deliverables/presentation/Presentation_PFE_Energie_COMPLETE.pptx` | Présentation soutenance (38 slides) |
| `deliverables/reports/rapport_avancement.tex` | Rapport PDF |
| `deliverables/docs/DESCRIPTION_PROJET.md` | Description technique complète |

---

## CI/CD

Pipeline GitLab : `validate → test → monitor → train → build → deploy`

Voir [`.gitlab-ci.yml`](.gitlab-ci.yml) — drift monitoring planifié via `SCHEDULE_TASK=drift-check`.

---

## Variables d'environnement

Voir [`.env.example`](.env.example). Chemins data résolus via `PFE_ROOT`, `ASHRAE_LEAK_PATH`, etc.
