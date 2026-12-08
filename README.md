# CAMPUS Ω · Smart Campus Energy

[![GitHub](https://img.shields.io/badge/GitHub-smart__campus__energy-181717?logo=github)](https://github.com/achrafS133/smart_campus_energy)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-serving-009688?logo=fastapi&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/serving/main.py)
[![LightGBM](https://img.shields.io/badge/LightGBM-WAPE%202.07%25-2F6F4E)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/training/train_um6p_forecast.py)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Isolation%20Forest-F7931E?logo=scikitlearn&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/training/train_um6p_anomaly.py)
[![MLflow](https://img.shields.io/badge/MLflow-registry-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)
[![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-streaming-231F20?logo=apachekafka&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api)
[![EMQX](https://img.shields.io/badge/EMQX-MQTT-5C4EE5)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/iot-edge)
[![PySpark](https://img.shields.io/badge/PySpark-Medallion-E25A1C?logo=apachespark&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/smart_campus_medallion_pipeline.py)
[![Delta Lake](https://img.shields.io/badge/Delta%20Lake-lakehouse-00ADD8)](https://delta.io/)
[![MinIO](https://img.shields.io/badge/MinIO-S3-C72E49?logo=minio&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/docker-compose.yml)
[![Prometheus](https://img.shields.io/badge/Prometheus-metrics-E6522C?logo=prometheus&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api/pipeline_3_analytics)
[![Grafana](https://img.shields.io/badge/Grafana-monitoring-F46800?logo=grafana&logoColor=white)](https://grafana.com/)
[![Power BI](https://img.shields.io/badge/Power%20BI-executive-F2C811?logo=powerbi&logoColor=black)](https://github.com/achrafS133/smart_campus_energy/blob/main/assets/report/dashboards.pdf)
[![React](https://img.shields.io/badge/React-Command%20Center-61DAFB?logo=react&logoColor=black)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/command-center)
[![LangGraph](https://img.shields.io/badge/LangGraph-PFE%20Brain-1C3C3C)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/brain)
[![GitLab CI](https://img.shields.io/badge/GitLab%20CI-MLOps-FC6D26?logo=gitlab&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/.gitlab-ci.yml)
[![Google Cloud](https://img.shields.io/badge/GCP-Cloud%20Run-4285F4?logo=googlecloud&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/infra/gcp)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA?logo=terraform&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/infra/gcp)
[![ONNX](https://img.shields.io/badge/ONNX-edge-005CED?logo=onnx&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/iot-edge)

**Plateforme d'analyse énergétique dynamique** d'un Smart Campus (UM6P Benguerir) — jumeau numérique, prévision de charge, anomalies, MLOps, BI et assistant IA.

| | |
|---|---|
| **Auteur** | [Achraf ER-RAHOUTI](https://github.com/achrafS133) |
| **Rapport PFE (PDF)** | [`RAPPORT_PFE_CAMPUS_OMEGA.pdf`](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf) *(aligné sur Rapport_PFE_ACHRAF_ERRAHOUTI)* |
| **Modèles prod.** | `um6p-lightgbm-campus` · `um6p-anomaly-if` |

> Les métriques portent sur un **jumeau numérique** (profils horaires re-datés + météo réelle Benguerir), **pas** des compteurs campus certifiés — comme dans le rapport UM6P/UMI.

---

## C'est quoi le projet ?

Le PFE livre une **chaîne complète données → ML → décision** pour superviser l'énergie du campus :

1. **Capter** la télémétrie (MQTT / Kafka) et la timeline horaire du jumeau.
2. **Raffiner** en Medallion (Bronze → Silver → Gold) et contrat `um6p-features-v1`.
3. **Entraîner** huit modèles sous MLflow et promouvoir **LightGBM** en Production.
4. **Servir** prévisions et anomalies via **FastAPI** (~2 ms d'inférence en démo).
5. **Surveiller** drift (PSI), latence et flux (**Prometheus / Grafana**).
6. **Piloter** avec **Power BI** (direction) et **Command Center** (exploitation).
7. **Interroger** la plateforme via **AIDA** (Graph-RAG agentique — pas un chatbot générique).

---

## Structure du dépôt

```text
smart_campus_energy/
├── apps/
│   ├── ml-api/           # Kafka, Medallion, entraînement, MLflow, FastAPI, Grafana
│   ├── brain/            # PFE Brain (LangGraph / RAG)
│   ├── command-center/   # Portail React
│   └── iot-edge/         # MQTT / EMQX, inférence edge
├── assets/report/        # Figures & dashboards PDF (alignés mémoire — ce README)
├── data/powerbi_exports/ # CSV MLOps / drift pour Power BI
├── deliverables/reports/ # Rapport PFE (PDF)
├── infra/gcp/            # BigQuery, Terraform, Cloud Run
├── powerbi/              # Doc sémantique + mesures DAX (pas de .pbix sur GitHub)
└── scripts/              # start_demo.ps1 · export_powerbi_data.py
```

---

## Pipeline global *(Fig. 3.1 — rapport)*

![Fig. 3.1 — Pipeline global Smart Campus Energy](assets/report/fig-3-01-pipeline-global.png)

*IoT & edge → Kafka → Medallion → entraînement LightGBM → MLflow → FastAPI → Grafana, Power BI, portail React (prototype Docker ; Cloud Run en option).*

---

## Comment les données sont traitées ?

```text
Publish MQTT (EMQX) → Topics Kafka → Bronze / Silver / Gold → Gold Parquet (23 features)
→ train_um6p_* → MLflow Registry → FastAPI (:8000) → Grafana · Power BI · Brain · Command Center
```

### Ingestion temps réel *(Fig. 3.7–3.8)*

| Fig. 3.7 — EMQX | Fig. 3.8 — Kafka UI |
|:---:|:---:|
| ![Broker MQTT](assets/report/fig-3-07-emqx.png) | ![Topics & consumers](assets/report/fig-3-08-kafka.png) |

### Qualité des données & modèles

| Fig. 3.5 — Filtre outage (janv.–mai 2024) | Fig. 3.6 — Corrélations features Gold |
|:---:|:---:|
| ![Impact filtrage sur IF](assets/report/fig-3-05-outage-filter.png) | ![Matrice Pearson](assets/report/fig-3-06-correlation-matrix.png) |

| Fig. 3.13 — Split temporel | Fig. 3.14 — Isolation Forest |
|:---:|:---:|
| ![Train/test causal](assets/report/fig-3-13-split-temporel.png) | ![Scores d'anomalie](assets/report/fig-3-14-isolation-forest.png) |

### MLflow — traçabilité & registre *(comme au mémoire, ch. 4)*

**MLflow** ferme la boucle MLOps : chaque entraînement UM6P est journalisé, comparé, puis promu en **Production** avant bundling dans l’image Docker API.

```text
make train-um6p  →  expérience « UM6P-Campus-Energy » (8 runs, WAPE/RMSE/R², params)
make test-um6p   →  gate WAPE < 3 %
make register-um6p  →  um6p-lightgbm-campus · um6p-anomaly-if (stage Production)
```

| Registre MLflow | Rôle |
|---|---|
| `um6p-lightgbm-campus` | Prévision charge campus (champion LightGBM) |
| `um6p-anomaly-if` | Détection d’anomalies (Isolation Forest, ONNX export) |
| *(runs historiques)* | Baseline, Ridge, ElasticNet, RF, ExtraTrees, HistGBM, XGBoost — benchmark reproductible |

**Fig. 3.15 — Suivi d’expériences** *(22 runs UM6P, métriques & sources de scripts)*

![Expérience MLflow UM6P-Campus-Energy](assets/report/fig-3-15-mlflow.png)

**Registre — modèles Production servis par FastAPI** (`MODEL_KIND=um6p`)

![Registre MLflow — um6p-lightgbm-campus et um6p-anomaly-if](assets/report/fig-3-15-mlflow-registry.png)

### Huit modèles & champion LightGBM

![Comparaison WAPE / RMSE — huit estimateurs](assets/report/fig-3-11-model-comparison.png)

| Indicateur | LightGBM Production |
|---|---|
| **WAPE** | **2,066 %** *(gate CI &lt; 3 %)* |
| **R²** | **0,9603** |
| **RMSE** | **6,529 kW** |
| Gain vs baseline `lag_1h` | ~**1,12 pt** WAPE (~35 % rel.) |
| Anomalies IF | ~**140** (~1 % contamination) |

### Serving API *(Fig. 3.16)*

![Fig. 3.16 — OpenAPI FastAPI](assets/report/fig-3-16-fastapi.png)

---

## AIDA — assistant agentique *(≠ chatbot classique)* · Fig. 3.17–3.19

**AIDA** (*AI Data Advisor*, service [`apps/brain/`](apps/brain/), port **8091**, relié au Command Center) n’est **pas** un assistant IA « généraliste » à une seule fenêtre de chat. C’est une couche **Graph-RAG multi-agent** : réponses **ancrées** dans le monorepo, le graphe projet (~28 entités) et l’état **réel** de l’API ML (`:8000`), avec **citations** vérifiables et boucle de **critique** avant réponse finale.

| | Chatbot classique | **AIDA (CAMPUS Ω)** |
|---|---|---|
| Source de vérité | Modèle pré-entraîné | RAG + graphe code/docs + outils HTTP MLOps |
| Citations | Souvent absentes | Extraits `[1], [2]…` avec sources |
| Drift / modèle / audit | Inaccessible | `/drift`, `/model-info`, `/retrain`, `/audit/generate` |
| Contrôle qualité | Aucun | Agent **Critic** — jusqu’à 2 révisions (`MAX_ITERATIONS=2`) |
| LLM | Fournisseur unique | NVIDIA NIM · Ollama `llama3.2` · OpenAI-compatible *(sans fine-tuning campus)* |

### Pipeline LangGraph *(six agents — rapport ch. 4)*

```mermaid
flowchart TB
  O[Orchestrator<br/>intent + routage]
  T[Tool Executor<br/>API ML · audit]
  M[Memory Manager<br/>embed + FlashRank]
  G[Graph Navigator<br/>entités projet]
  P[Planner<br/>synthèse LLM]
  C[Critic<br/>revise ≤ 2×]
  O -->|action| T
  O -->|rag| M
  T --> M
  M --> G --> P --> C
  C -.->|révision| P
```

**Avantages pour la démo / l’exploitation**

- **Traçabilité jury** : on peut contrôler que la réponse vient du dépôt ou de l’API, pas d’une invention du LLM.
- **Complément des dashboards** : Power BI et Grafana restent la vérité chiffrée ; AIDA accélère l’exploration orale et l’onboarding technique.
- **Souveraineté** : preset Ollama local possible (démo hors cloud) ; embeddings `all-MiniLM-L6-v2` ou Nemotron selon clés.
- **Smart tools** : pas d’hallucination de capacités — seuls les endpoints et scripts réellement câblés sont invoqués.

| Fig. 3.17 — Dashboard AIDA | Fig. 3.18 — Sélecteur LLM |
|:---:|:---:|
| ![Tableau de bord agents LangGraph](assets/report/fig-3-17-brain-dashboard.png) | ![Nemotron / Ollama / OpenRouter](assets/report/fig-3-18-llm-selector.png) |

![Fig. 3.19 — Requête Graph-RAG avec citations](assets/report/fig-3-19-brain-chat.png)

`POST /query` · `POST /query/stream` · `GET /graph` — configuration : [`apps/brain/.env.example`](apps/brain/.env.example)

---

## Power BI & supervision *(Fig. 3.21–3.24)*

Livrable Desktop **`campus_energy_CLEAN.pbix`** *(local)* · export GitHub [`assets/report/dashboards.pdf`](assets/report/dashboards.pdf) · données [`scripts/export_powerbi_data.py`](scripts/export_powerbi_data.py) · doc [`powerbi/README.md`](powerbi/README.md).

**Fig. 3.21 — Modèle sémantique** *(tables Import + vues BigQuery, aligné chapitre 3)*

![Modèle sémantique Power BI — campus_energy_CLEAN](assets/report/fig-3-21-powerbi-semantic.png)

**Fig. 3.22 — Quatre pages du rapport** *(source mémoire : [`assets/report/dashboards.pdf`](assets/report/dashboards.pdf) — 4 pages Power BI)*

| Executive | Tendances charge / pôles |
|:---:|:---:|
| ![Power BI — Executive KPI WAPE & charge horaire](assets/report/fig-3-22-powerbi-executive.png) | ![Power BI — tendances campus](assets/report/fig-3-22-powerbi-trends.png) |
| Météo & corrélations | MLOps & dérive |
| ![Power BI — météo Benguerir](assets/report/fig-3-22-powerbi-weather.png) | ![Power BI — MLflow, PSI, stack](assets/report/fig-3-22-powerbi-mlops.png) |

| Fig. 3.23 — Grafana campus | Fig. 3.24 — Command Center |
|:---:|:---:|
| ![Latence API & PSI](assets/report/fig-3-23-grafana.png) | ![Portail unifié](assets/report/fig-3-24-command-center.png) |

---

## Automation

Pipeline GitLab : `validate → test → monitor → train → build → deploy` ([`.gitlab-ci.yml`](.gitlab-ci.yml)) — drift planifié, gate WAPE, image Docker, déploiement Cloud Run manuel.

```powershell
powershell -File scripts/start_demo.ps1 -Replay -LocalApi
cd apps/ml-api && make dev-check
```

| Service | URL locale |
|---|---|
| API | http://localhost:8000/docs |
| Brain | http://localhost:8091 |
| Command Center | http://localhost:5173 |
| Grafana | http://localhost:3000 |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |

---

## Résumé

**CAMPUS Ω** matérialise le rapport *Plateforme d'analyse énergétique dynamique* : streaming **EMQX/Kafka**, lakehouse **Medallion**, **MLflow** (8 modèles → Production), **LightGBM** (WAPE 2,07 %), **Isolation Forest**, **PSI**, **CI/CD**, **Grafana**, **Power BI** et **AIDA** (Graph-RAG agentique). Figures README = mêmes visuels que le [rapport PDF](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf).

---

## Licence

© 2025–2026 **Achraf ER-RAHOUTI** · [Issues](https://github.com/achrafS133/smart_campus_energy/issues)