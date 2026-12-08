# CAMPUS Ω · Smart Campus Energy

[![GitHub](https://img.shields.io/badge/GitHub-smart__campus__energy-181717?logo=github)](https://github.com/achrafS133/smart_campus_energy)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](apps/ml-api/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-:8000-009688?logo=fastapi&logoColor=white)](apps/ml-api/pipeline_2_ai/serving/main.py)
[![LightGBM](https://img.shields.io/badge/Prévision-LightGBM-2F6F4E)](apps/ml-api/pipeline_2_ai/training/train_um6p_forecast.py)
[![Isolation Forest](https://img.shields.io/badge/Anomalies-Isolation%20Forest-F7931E?logo=scikitlearn&logoColor=white)](apps/ml-api/pipeline_2_ai/training/train_um6p_anomaly.py)
[![MLflow](https://img.shields.io/badge/MLflow-registry-0194E2?logo=mlflow&logoColor=white)](apps/ml-api/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](apps/ml-api/docker-compose.yml)
[![GitLab CI](https://img.shields.io/badge/GitLab%20CI-MLOps-FC6D26?logo=gitlab&logoColor=white)](.gitlab-ci.yml)

**Plateforme d'analyse énergétique dynamique** — UM6P Benguerir · jumeau numérique · MLOps · BI · assistant **AIDA** (Graph-RAG).

| | |
|---|---|
| **Auteur** | [Achraf ER-RAHOUTI](https://github.com/achrafS133) |
| **Mémoire (PDF)** | [`Rapport_PFE_ACHRAF_ERRAHOUTI.pdf`](deliverables/reports/Rapport_PFE_ACHRAF_ERRAHOUTI.pdf) |
| **Prévision production** | **LightGBM** · `um6p-lightgbm-campus` · `POST /predict` |
| **Anomalies production** | **Isolation Forest** · `um6p-anomaly-if` · `POST /anomaly` |

> Métriques sur **jumeau numérique** (profils re-datés + météo Benguerir), pas compteurs campus certifiés.

---

## Architecture

```text
MQTT (EMQX) → Kafka → Medallion (Bronze / Silver / Gold, 23 features)
    → entraînement & benchmark MLflow (8 modèles)
    → Production : LightGBM + Isolation Forest
    → FastAPI :8000 (+ PSI, Prometheus)
    → Grafana · Power BI · Command Center · AIDA :8091
```

![Schéma pipeline global](assets/report/pipeline-global.png)

| Couche | Rôle | Code / outil |
|--------|------|----------------|
| Ingestion | Télémétrie & rejeu | `apps/iot-edge/`, EMQX, Kafka |
| Data | Qualité, outage filter, Gold | `smart_campus_medallion_pipeline.py`, `um6p_preprocessing.py` |
| ML | Prévision + anomalies | `train_um6p_forecast.py`, `train_um6p_anomaly.py` |
| MLOps | Expériences, registre, CI | MLflow, `workflow.py`, `.gitlab-ci.yml` |
| Serving | API typée UM6P | `pipeline_2_ai/serving/main.py` |
| Décision | BI & portail | Power BI, `apps/command-center/` |
| Connaissance | Assistant agentique | `apps/brain/` (AIDA) |

---

## Modèles & métriques

| | **Prévision** | **Anomalies** |
|---|---|---|
| **Algorithme** | LightGBM | Isolation Forest |
| **Registre** | `um6p-lightgbm-campus` | `um6p-anomaly-if` |
| **Gate / usage** | WAPE **2,066 %** (CI &lt; 3 %) · R² **0,96** · RMSE **6,53 kW** | ~**140** événements (~1 % contamination) |

```bash
cd apps/ml-api
make train-um6p    # expérience MLflow « UM6P-Campus-Energy »
make test-um6p     # gate WAPE
make register-um6p   # promotion Production
make stack-up      # démo Docker
```

---

## AIDA (AI Data Advisor) — pas un chatbot générique

Service **`apps/brain/`** · port **8091** · Graph-RAG multi-agent (**LangGraph**) : citations sur le dépôt, appels outils vers l’API ML, boucle **Critic** (≤ 2 révisions). Complète Power BI / Grafana ; ne les remplace pas.

| | Chatbot classique | **AIDA** |
|---|---|---|
| Ancrage | Connaissances LLM | RAG + graphe projet + `/drift`, `/model-info`, … |
| Preuve | Rare | Citations `[1], [2]…` |
| LLM | Un fournisseur | NVIDIA NIM · Ollama · OpenAI-compatible |

```mermaid
flowchart LR
  O[Orchestrator] --> M[Memory / RAG]
  O --> T[Tools API ML]
  M --> G[Graph] --> P[Planner] --> C[Critic]
  C -.-> P
```

`POST /query` · `POST /query/stream` · `GET /graph` — [`apps/brain/.env.example`](apps/brain/.env.example)

---

## Démonstration locale

```powershell
powershell -File scripts/start_demo.ps1 -Replay -LocalApi
cd apps/ml-api && make dev-check
```

| Service | URL |
|---------|-----|
| API (LightGBM / IF) | http://localhost:8000/docs |
| AIDA | http://localhost:8091 |
| Command Center | http://localhost:5173 |
| Grafana | http://localhost:3000 |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |

Power BI : `campus_energy_CLEAN.pbix` *(local)* · exports [`scripts/export_powerbi_data.py`](scripts/export_powerbi_data.py) · pages HD [`assets/report/dashboards.pdf`](assets/report/dashboards.pdf)

---

## Structure du dépôt

```text
apps/ml-api/          # cœur MLOps
apps/brain/           # AIDA
apps/command-center/  # portail React
apps/iot-edge/        # MQTT / edge
assets/report/        # captures UI (démo)
data/powerbi_exports/
deliverables/reports/ # mémoire PDF
infra/gcp/
powerbi/              # doc sémantique + DAX
scripts/              # start_demo.ps1, export Power BI
```

---

## Aperçu visuel *(captures outil — hors légendes mémoire)*

| Ingestion | MLflow | API | AIDA | Grafana |
|:---:|:---:|:---:|:---:|:---:|
| ![EMQX](assets/report/ui-emqx.png) | ![MLflow](assets/report/ui-mlflow.png) | ![Swagger](assets/report/ui-fastapi.png) | ![AIDA](assets/report/ui-aida-dashboard.png) | ![Grafana](assets/report/ui-grafana.png) |

| Kafka | Power BI | Command Center |
|:---:|:---:|:---:|
| ![Kafka](assets/report/ui-kafka.png) | ![Power BI](assets/report/ui-powerbi-executive.png) | ![Command Center](assets/report/ui-command-center.png) |

Schémas détaillés, protocoles et chiffres : [**mémoire PDF**](deliverables/reports/Rapport_PFE_ACHRAF_ERRAHOUTI.pdf).

---

## Licence

© 2025–2026 **Achraf ER-RAHOUTI** · [Issues](https://github.com/achrafS133/smart_campus_energy/issues)