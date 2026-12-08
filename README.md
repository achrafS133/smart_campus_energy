# CAMPUS Ω · Smart Campus Energy

[![GitHub](https://img.shields.io/badge/GitHub-smart__campus__energy-181717?logo=github)](https://github.com/achrafS133/smart_campus_energy)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-serving-009688?logo=fastapi&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/serving/main.py)
[![LightGBM](https://img.shields.io/badge/LightGBM-WAPE%202.07%25-2F6F4E)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/training/train_um6p_forecast.py)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Isolation%20Forest-F7931E?logo=scikitlearn&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/training/train_um6p_anomaly.py)
[![MLflow](https://img.shields.io/badge/MLflow-registry-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)
[![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-streaming-231F20?logo=apachekafka&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api)
[![EMQX](https://img.shields.io/badge/EMQX-MQTT%20broker-5C4EE5)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/iot-edge)
[![PySpark](https://img.shields.io/badge/PySpark-Medallion-E25A1C?logo=apachespark&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/smart_campus_medallion_pipeline.py)
[![Delta Lake](https://img.shields.io/badge/Delta%20Lake-lakehouse-00ADD8)](https://delta.io/)
[![MinIO](https://img.shields.io/badge/MinIO-object%20storage-C72E49?logo=minio&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/docker-compose.yml)
[![Prometheus](https://img.shields.io/badge/Prometheus-metrics-E6522C?logo=prometheus&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/ml-api/pipeline_3_analytics)
[![Grafana](https://img.shields.io/badge/Grafana-dashboards-F46800?logo=grafana&logoColor=white)](https://grafana.com/)
[![Power BI](https://img.shields.io/badge/Power%20BI-executive%20BI-F2C811?logo=powerbi&logoColor=black)](https://github.com/achrafS133/smart_campus_energy/tree/main/powerbi)
[![React](https://img.shields.io/badge/React-Command%20Center-61DAFB?logo=react&logoColor=black)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/command-center)
[![Vite](https://img.shields.io/badge/Vite-frontend-646CFF?logo=vite&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/command-center)
[![LangGraph](https://img.shields.io/badge/LangGraph-PFE%20Brain-1C3C3C)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/brain)
[![GitLab CI](https://img.shields.io/badge/GitLab%20CI-MLOps-FC6D26?logo=gitlab&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/blob/main/.gitlab-ci.yml)
[![Google Cloud](https://img.shields.io/badge/Google%20Cloud-Run%20%7C%20Pub%2FSub-4285F4?logo=googlecloud&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/infra/gcp)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA?logo=terraform&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/infra/gcp)
[![ONNX](https://img.shields.io/badge/ONNX-edge%20inference-005CED?logo=onnx&logoColor=white)](https://github.com/achrafS133/smart_campus_energy/tree/main/apps/iot-edge)
[![Parquet](https://img.shields.io/badge/Parquet-Gold%20features-50BAE2)](https://github.com/achrafS133/smart_campus_energy/blob/main/apps/ml-api/pipeline_2_ai/features/feature_contract.py)

**Master's PFE · UMI × UM6P Benguerir (2025–2026)** — plateforme de supervision énergétique campus : prévision de charge horaire, détection d'anomalies, pipeline MLOps et tableaux de bord pour décideurs et ingénieurs.

| | |
|---|---|
| **Auteur** | [Achraf ER-RAHOUTI](https://github.com/achrafS133) |
| **Rapport complet** | [`RAPPORT_PFE_CAMPUS_OMEGA.pdf`](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf) |
| **Modèles prod.** | `um6p-lightgbm-campus` · `um6p-anomaly-if` |

> **Honnêteté données.** Les métriques sont calculées sur un **jumeau numérique** (profils ASHRAE + **météo réelle Benguerir**), pas sur des compteurs campus certifiés. Les contrats `Um6pFeatures` / APIs sont prêts pour brancher des capteurs réels.

---

## C'est quoi le projet ?

**CAMPUS Ω** est une **plateforme bout-en-bout** qui répond à une question opérationnelle : *comment prévoir la charge électrique du campus, détecter les comportements anormaux, et rendre tout cela audible pour la direction et les équipes techniques ?*

Au lieu d'un notebook isolé, le PFE livre une **chaîne industrialisée** :

1. **Collecter** la télémétrie (MQTT / Kafka) et l'historique structuré (timeline jumeau + météo).
2. **Transformer** en couches **Medallion** (Bronze → Silver → Gold) avec contrat de features versionné.
3. **Entraîner & enregistrer** les modèles dans **MLflow** (8 candidats → LightGBM champion).
4. **Servir** prévisions et anomalies via **FastAPI** en temps quasi réel.
5. **Surveiller** drift (PSI), latence et flux via **Prometheus / Grafana**.
6. **Décider** avec **Power BI** (KPIs exécutifs) et le **Command Center** React.
7. **Expliquer** le système avec l'assistant **PFE Brain** (RAG multi-agent).

---

## Comment les données sont traitées ?

```text
Capteurs / replay  →  EMQX (MQTT)  →  Kafka  →  Bronze / Silver / Gold (Delta + Parquet)
                              ↓
                    Gold um6p-features-v1 (23 vars, ~13 993 h opérationnelles)
                              ↓
              Entraînement MLflow  →  Registry Production  →  FastAPI (:8000)
                              ↓
         Grafana · Prometheus · Power BI · Command Center · PFE Brain
```

| Étape | Rôle | Outils |
|---|---|---|
| **Ingestion** | Flux temps réel + topics de quarantaine | EMQX, Kafka, `telemetry_loop` |
| **Lakehouse** | Nettoyage, enrichissement météo, Gold horaire | PySpark (roadmap streaming), `workflow.py`, Delta / Parquet |
| **Feature store** | Contrat `um6p-features-v1`, cache online | `build_um6p_gold.py`, `/predict/online` |
| **ML** | Prévision + anomalies | LightGBM, Isolation Forest |
| **MLOps** | Gates WAPE, drift planifié, image Docker | MLflow, GitLab CI |
| **Consommation** | KPIs, chat, portail | Power BI, Grafana, Brain, React |

![Architecture & flux de données](assets/figures/chart_architecture_pipeline.png)

*Schéma exécutif : sources → streaming → lakehouse → ML → surfaces de pilotage.*

![Pipeline V2 — as built](assets/figures/pipeline_v2_as_built.png)

---

## Aperçu visuel de la plateforme

### Ingestion IoT (MQTT → Kafka)

| Broker EMQX | Kafka UI |
|:---:|:---:|
| ![EMQX — télémétrie campus](assets/screenshots/emqx_dashboard.png) | ![Kafka — topics de consommation](assets/screenshots/kafka_ui_v2_2026-08-02.png) |

*Messages structurés `campus/{bâtiment}/…/sensor` → topics durables (`raw_consumption`, `campus.sensors.raw`, …).*

### MLOps & modèles

![MLflow — comparaison des expériences](assets/screenshots/mlflow_experiments.png)

![Comparaison des 8 modèles (WAPE / RMSE)](assets/figures/chart_model_comparison.png)

*Champion production : **LightGBM** — WAPE **2,07 %**, R² **0,96**, RMSE **6,53 kW**.*

![Prévision vs charge réelle](assets/figures/chart_actual_vs_predicted.png)

### API de serving

![FastAPI OpenAPI — /predict, /anomaly, /drift](assets/screenshots/fastapi_swagger_v2_2026-08-02.png)

### Observabilité (Prometheus → Grafana)

![Dashboard Grafana — API & drift](assets/screenshots/grafana_dashboard_v2_2026-08-02.png)

### Power BI — pilotage direction & MLOps

![Power BI — vue exécutive campus](assets/screenshots/powerbi_overview.png)

*Pages rapport : **Executive**, **MLOps**, **Drift**, **IoT** · fichier canonique `campus_energy_CLEAN.pbix` · sémantique [`powerbi/`](powerbi/).*

### Portail Command Center

![Command Center — santé stack & vue exécutive](assets/screenshots/command_center_executive_dashboard_v2_2026-08-02.png)

---

## Assistant IA — PFE Brain

**PFE Brain** (`:8091`) est un **copilote Graph-RAG multi-agent** (LangGraph) entraîné sur la documentation et les métriques du projet. Il sert à :

- expliquer l'architecture et le pipeline au **jury** ou à un nouvel ingénieur ;
- répondre sur les **modèles**, features, drift et endpoints API ;
- générer des **schémas Mermaid** et des réponses sourcées (RAG + rerank FlashRank).

```text
Orchestrator → Memory / Graph Navigator → Planner (LLM) → Critic
```

| Composant | Technologie |
|---|---|
| Orchestration | LangGraph (6 agents) |
| Embeddings | `all-MiniLM-L6-v2` ou NVIDIA Nemotron (option) |
| LLM | OpenRouter / NVIDIA NIM / Ollama (`apps/brain/.env`) |
| API | `/query`, `/query/stream`, `/graph`, `/health` |

![PFE Brain — chat d'analyse énergétique](assets/screenshots/brain_chat_v2_2026-08-02.png)

*Exemple : question sur la plateforme, réponse ancrée sur le graphe de connaissances (~28 entités : stacks, modèles, pipelines).*

Démarrage : `apps/brain/scripts/start.ps1` (après API `:8000` healthy).

---

## Résultats clés (précision & fiabilité)

| Indicateur | Valeur |
|---|---|
| WAPE (LightGBM prod.) | **2,066 %** |
| MAE | 4,848 kW |
| RMSE | 6,529 kW |
| R² | **0,9603** |
| Anomalies IF | ~**140** événements (~1 % contamination) |
| Fenêtre opérationnelle | depuis **2024-05-15** (outage janv.–mai filtré) |

Drift **PSI** (fenêtre 500 obs.) : signal fort en **replay IoT** = écart de distribution attendu vs baseline d'entraînement, pas nécessairement panne modèle.

---

## Automation (CI/CD)

```text
validate → test → monitor → train → build → deploy
```

Défini dans [`.gitlab-ci.yml`](.gitlab-ci.yml) : lint (**ruff/black**), tests API UM6P, **drift-check** planifié, ré-entraînement avec gate WAPE, build image **Docker**, déploiement manuel **Cloud Run**.

```powershell
powershell -File scripts/start_demo.ps1 -Replay -LocalApi
cd apps/ml-api && make dev-check
```

---

## Démarrage rapide

| Service | URL |
|---|---|
| API Swagger | http://localhost:8000/docs |
| Command Center | http://localhost:5173 |
| **PFE Brain** | http://localhost:8091 |
| Grafana | http://localhost:3000 |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |

Copier [`.env.example`](.env.example) et [`apps/brain/.env.example`](apps/brain/.env.example). Données ASHRAE volumineuses : voir [`apps/ml-api/data/README.md`](apps/ml-api/data/README.md).

---

## Structure GitHub (portfolio)

```
apps/ml-api · apps/iot-edge · apps/brain · apps/command-center
powerbi/ · infra/gcp/ · scripts/ · assets/
deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf
```

Ce miroir **code + rapport PDF + captures** : la doc jury complète reste en local / GitLab.

---

## Résumé FR

**CAMPUS Ω** transforme des flux IoT et un jumeau énergétique UM6P en **décisions actionnables** : prévision **LightGBM**, anomalies **Isolation Forest**, **MLOps** automatisé, **Grafana**, **Power BI**, portail **React** et assistant **IA PFE Brain**. Rapport : [PDF](deliverables/reports/RAPPORT_PFE_CAMPUS_OMEGA.pdf).

---

## Licence

Projet académique © 2025–2026 **Achraf ER-RAHOUTI** · [Issues](https://github.com/achrafS133/smart_campus_energy/issues)