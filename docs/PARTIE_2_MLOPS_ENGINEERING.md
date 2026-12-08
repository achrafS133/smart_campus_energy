# Partie 2 — MLOps & Data/AI Engineering

**Projet :** CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir  
**Auteur :** Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026  
**Périmètre :** pipeline IoT → serving → cloud → observabilité → CI/CD → interfaces jury

> Cette partie décrit l'**industrialisation** des modèles de la [Partie 1 — Data Science](./PARTIE_1_DATASCIENCE.md) : ingestion temps réel, registre MLflow, API FastAPI, déploiement GCP, dashboards et assistant jury.

---

## 1. Vue d'ensemble

```mermaid
flowchart TB
  subgraph Edge["IoT Edge — apps/iot-edge"]
    MQTT["MQTT / EMQX<br/>22 salles"]
    KAFKA["Kafka :9092"]
    MED["Medallion lite<br/>Bronze→Silver→Gold"]
    FEAST["Feast → Redis<br/>features online"]
    HX["HorizonX SSE :8888"]
  end

  subgraph ML["ML API — apps/ml-api"]
    TRAIN["train_um6p_*.py"]
    MLF["MLflow :5000<br/>Production"]
    API["FastAPI :8000<br/>predict · anomaly · drift"]
    DRIFT["PSI DriftMonitor<br/>retrain loop"]
  end

  subgraph Cloud["GCP — infra/gcp"]
    PS["Pub/Sub"]
    GCS["GCS raw + delta"]
    CR["Cloud Run<br/>smart-eng-api"]
  end

  subgraph UX["Interfaces"]
    CC["Command Center :5173"]
    GRAF["Grafana :3000"]
    BRAIN["PFE Brain :8091"]
  end

  MQTT --> KAFKA --> MED --> FEAST
  MQTT --> HX --> CC
  TRAIN --> MLF --> API
  FEAST --> API
  API --> DRIFT
  API --> GRAF
  KAFKA --> PS --> GCS
  MLF --> CR
  CR --> CC
  BRAIN --> CC
  API --> CC
```

---

## 2. Pipeline globale — 7 couches

![Pipeline CAMPUS Ω — vue Eraser](../assets/figures/chart_pipeline_v2_eraser_hd.png)

| Artefact | Lien |
|----------|------|
| PNG HD (soutenance) | [`assets/figures/chart_pipeline_v2_eraser_hd.png`](../assets/figures/chart_pipeline_v2_eraser_hd.png) |
| PNG 4K | [`assets/figures/chart_pipeline_v2_eraser_4k.png`](../assets/figures/chart_pipeline_v2_eraser_4k.png) |
| **Eraser (éditable)** | [Smart Campus Energy — Global Pipeline V2](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6jqnYo8U05x3Lin1VyXJ) |
| Régénérer PNG | `python scripts/generate_pipeline_v2_diagram.py` |

Documentation complémentaire : [`docs/architecture/PIPELINE_V2.md`](./architecture/PIPELINE_V2.md)

### 2.1 Flux de bout en bout

| Étape | Composant | Dossier |
|-------|-----------|---------|
| 1. Sources | ASHRAE jumeau, ENTSO-E grid, capteurs MQTT twin | `data/`, `apps/iot-edge/` |
| 2. Ingestion | EMQX → Kafka → Medallion lite → Feast/Redis | `apps/iot-edge/` |
| 3. Entraînement | LightGBM + IF → MLflow Production | `apps/ml-api/pipeline_2_ai/` |
| 4. Serving | FastAPI predict/anomaly/drift → Cloud Run | `apps/ml-api/pipeline_2_ai/serving/` |
| 5. Streaming live | HorizonX SSE → Command Center 3D | `apps/iot-edge/scripts/` |
| 6. Intelligence | PFE Brain RAG multi-agent (NVIDIA / Ollama) | `apps/brain/` |
| 7. Cloud | GCS + Pub/Sub + Cloud Run | `infra/gcp/` |

---

## 3. Stack Docker Compose (`apps/ml-api/docker-compose.yml`)

Services locaux pour la démo et le développement :

| Service | Image | Port | Rôle |
|---------|-------|------|------|
| **zookeeper** | confluentinc/cp-zookeeper:7.5.0 | 2181 | Coordination Kafka |
| **kafka** | confluentinc/cp-kafka:7.5.0 | 9092 | Bus streaming |
| **kafka-ui** | provectuslabs/kafka-ui | 8080 | Console topics |
| **mlflow** | ghcr.io/mlflow/mlflow:v2.11.0 | 5000 | Tracking + registre |
| **api** | build local (Dockerfile serving) | 8000 | FastAPI LightGBM + IF + drift |
| **prometheus** | prom/prometheus:v2.50.0 | 9090 | Métriques API |
| **grafana** | grafana/grafana:10.3.0 | 3000 | Dashboards (admin / smarteng123) |

Variables clés du service `api` :

```yaml
MODEL_KIND: um6p
MODEL_NAME: um6p-lightgbm-campus
MODEL_STAGE: Production
UM6P_ANOMALY_PATH: /app/um6p_artifacts/um6p_if_campus.pkl
UM6P_DRIFT_BASELINE_PATH: /app/um6p_artifacts/um6p_drift_baseline.json
TELEMETRY_LOOP_ENABLED: "1"
TELEMETRY_DATA_MODE: "replay"
```

Démarrage :

```powershell
cd apps/ml-api
docker compose up -d
# ou ciblé :
docker compose up -d zookeeper kafka kafka-ui mlflow prometheus grafana
make restart   # après édition main.py (volume monté, pas de rebuild)
```

---

## 4. MLflow — registre et promotion

### 4.1 Modèles enregistrés

| Nom registre | Artefact | Stage | Rôle |
|--------------|----------|-------|------|
| `um6p-lightgbm-campus` | `um6p_lightgbm_campus.pkl` | **Production** | Prévision horaire campus |
| `um6p-anomaly-if` | `um6p_if_campus.pkl` | **Production** | Détection anomalies |

### 4.2 Chaîne de promotion

```powershell
cd apps/ml-api
make train-um6p           # entraîne + export pkl
make test-um6p             # gate WAPE < 3 %
python pipeline_2_ai/scripts/register_um6p_model.py   # → Production
python pipeline_2_ai/scripts/build_drift_baseline.py    # baseline PSI
```

Orchestrateur : `workflow.py --step um6p | register-um6p | drift-baseline | drift-retrain`

### 4.3 Cohérence served == registered

Le script `register_um6p_model.py` enregistre le **bundle servi** (`um6p_lightgbm_campus.pkl`) — le registre MLflow reflète exactement ce que FastAPI charge en production.

---

## 5. API FastAPI — endpoints

Fichier : `apps/ml-api/pipeline_2_ai/serving/main.py`

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/health` | GET | Statut modèle + MLflow |
| `/predict` | POST | Prévision campus (schéma `Um6pFeatures`, 23 features) |
| `/predict-batch` | POST | Inférence batch |
| `/anomaly` | POST | Score Isolation Forest |
| `/drift` | GET | Résumé PSI par feature |
| `/metrics` | GET | Prometheus exposition |
| `/audit` | GET | Rapport audit jury (PDF-ready) |

Schéma features : voir [Partie 1 §4](./PARTIE_1_DATASCIENCE.md#4-feature-engineering).

---

## 6. Drift monitoring et boucle de retrain

Documentation détaillée : [`docs/architecture/MLOPS_DRIFT_RETRAIN.md`](./architecture/MLOPS_DRIFT_RETRAIN.md)

### 6.1 Population Stability Index (PSI)

| Seuil PSI | Interprétation |
|-----------|----------------|
| < 0,10 | Pas de drift significatif |
| 0,10 – 0,25 | Drift modéré (surveillance) |
| ≥ 0,25 | Drift significatif → candidat retrain |

Features monitorées : `temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h`.

Chaque appel `/predict` alimente `DriftMonitor.record()` ; Prometheus expose `feature_drift_psi{feature}`.

### 6.2 Boucle fermée

```mermaid
flowchart TD
  PRED["/predict live"] --> MON["DriftMonitor.record()"]
  MON --> DRIFT["GET /drift → max_psi"]
  DRIFT --> CHECK{"max_psi ≥ 0.25 ?"}
  CHECK -->|Non| NOOP["Exit 0 — aucune action"]
  CHECK -->|Oui| RETRAIN["drift_retrain_loop.py"]
  RETRAIN --> T1["train_um6p_forecast.py"]
  T1 --> T2["train_um6p_anomaly.py"]
  T2 --> T3["build_drift_baseline.py"]
  T3 --> T4["register_um6p_model.py → Production"]
```

Script : `apps/ml-api/pipeline_2_ai/scripts/drift_retrain_loop.py`

---

## 7. GitLab CI/CD

Fichier : [`.gitlab-ci.yml`](../.gitlab-ci.yml)

```
validate → test → monitor → train → build → deploy
```

| Stage | Job | Rôle |
|-------|-----|------|
| validate | `lint` | ruff + black (non bloquant) |
| test | `unit-tests` | Tests API serving |
| monitor | `drift-check` | PSI via pipeline planifié (`SCHEDULE_TASK=drift-check`) |
| train | `train-um6p` | Ré-entraînement + gates WAPE |
| build | `docker-build` | Image `smart-eng-api` → GitLab Registry |
| deploy | `deploy-cloud-run` | Déploiement manuel GCP Cloud Run |

Variables CI : `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_SA_KEY`, `DRIFT_API_URL`, `PSI_THRESHOLD=0.25`

Pipelines planifiés (Settings → CI/CD → Schedules) :

- `SCHEDULE_TASK=drift-check` — détection seule
- `SCHEDULE_TASK=drift-retrain` — boucle complète si drift

---

## 8. GCP — Cloud Run, GCS, Pub/Sub

Dossier : [`infra/gcp/`](../infra/gcp/)

| Composant | Local | GCP Production |
|-----------|-------|------------------|
| Données brutes | `data/` | `gs://smart-eng-raw-pfe-smart-eng-achraf/ashrae/` |
| Delta / Medallion | `delta/` | `gs://smart-eng-delta-pfe-smart-eng-achraf/` |
| Streaming | Kafka :9092 | Pub/Sub `raw_consumption`, `raw_weather` |
| API | FastAPI :8000 | **Cloud Run** `smart-eng-api-dsutlwsmiq-ew.a.run.app` |
| ML tracking | MLflow :5000 | MLflow local + artefacts GCS |

**Projet GCP :** `pfe-smart-eng-achraf` · région `europe-west1`

### 8.1 Déploiement Cloud Run

```powershell
cd infra/gcp/gcp/terraform
terraform init && terraform apply

cd apps/ml-api
powershell ..\..\infra\gcp\gcp\deploy_api.ps1
```

Orchestrateur cloud : `python infra/gcp/workflow_cloud.py --provider gcp --step all`

### 8.2 Producers Pub/Sub

```powershell
python infra/gcp/producers/pubsub_consumption_producer.py --max-rows 5000
python infra/gcp/scripts/batch_medallion_gcs.py   # Bronze→Silver→Gold sur GCS
```

Documentation : [`infra/gcp/README.md`](../infra/gcp/README.md)

---

## 9. Databricks — statut

> **Non implémenté dans le monorepo.** Databricks est cité dans le mémoire (`platform/memoire/chapters/04_etat_art.tex`) comme référence académique pour l'architecture Medallion. L'implémentation effective utilise :
>
> - **Medallion lite** local (`apps/iot-edge/src/processing/`)
> - **Spark batch** sur GCS (`infra/gcp/spark/batch_medallion_cloud.py`)
> - **Feast** pour features online (`apps/iot-edge/config/feast/`)
>
> Une migration Databricks (Unity Catalog, Delta Live Tables) reste une **évolution optionnelle / future**, non requise pour la soutenance.

---

## 10. IoT Edge — MQTT, Kafka, Medallion, Feast

Dossier : [`apps/iot-edge/`](../apps/iot-edge/)

| Composant | Port | Rôle |
|-----------|------|------|
| EMQX | 1883 / 8883 | Broker MQTT campus twin |
| Redis | 6379 | Feast online store |
| Spark (local) | — | Traitement batch Medallion |
| Feast | 6566 | Feature store online |
| HorizonX | 8888 | Dashboard SSE temps réel |

Pipeline Omega grid (ENTSO-E + Feast) :

```powershell
cd apps/iot-edge
powershell -File .\scripts\run_omega_pipeline.ps1 -EntsoeOnce
```

Replay MQTT démo jury :

```powershell
powershell -File apps/iot-edge/scripts/demo_one_day_um6p.ps1
```

Documentation SSE : [`docs/architecture/HORIZONX_SSE.md`](./architecture/HORIZONX_SSE.md)

---

## 11. Dashboards et interfaces

### 11.1 Grafana + Prometheus

| URL | Identifiants | Contenu |
|-----|--------------|---------|
| http://localhost:3000 | admin / smarteng123 | Dashboard `smart-eng-api` : latence, drift PSI, prédictions |
| http://localhost:9090 | — | Prometheus raw metrics |

Provisioning : `apps/ml-api/pipeline_3_analytics/grafana/provisioning/`

### 11.2 Command Center (executive)

Dossier : [`apps/command-center/`](../apps/command-center/)

Portail React + Vite + Three.js — graphe campus 3D, KPIs exécutifs, drift, audit, health strip.

| Fonctionnalité | Composant |
|----------------|-----------|
| Graphe 3D campus | `CampusGraphView.tsx` |
| KPIs exécutifs | `ExecutiveKpiRow.tsx`, `CostSavingsPanel.tsx` |
| Drift monitoring | `AnomalyPanel.tsx` |
| Modèles production | `ModelProductionCards.tsx` |
| Audit jury | `AuditReportButton.tsx` |

```powershell
cd apps/command-center
npm install && npm run dev
# → http://localhost:5173/command-center
```

Profils outils : `batch` (ML API) · `iot` (HorizonX, EMQX) · `full` (union)

### 11.3 HorizonX (IoT live)

Dashboard Python SSE — pont MQTT → navigateur.

| URL | Description |
|-----|-------------|
| http://localhost:8888/dashboard.html | Vue capteurs temps réel |
| http://localhost:8888/health | Health check |

Script : `apps/iot-edge/scripts/mqtt_live_dashboard.py`

---

## 12. PFE Brain — NVIDIA API et Ollama local

Dossier : [`apps/brain/`](../apps/brain/)

Assistant **multi-agent Graph-RAG** (LangGraph) pour expliquer le projet au jury.

### 12.1 Architecture agents

```
Orchestrator → Memory Manager → Graph Navigator → Planner → Critic
                     ↓                ↓
              Vector RAG      Knowledge Graph (28 entités)
```

### 12.2 Basculement provider LLM

Configuration : `apps/brain/.env` — sélection UI sans redémarrage via `apps/brain/.model_selection.json`

| Provider | Variable | Endpoint | Modèles |
|----------|----------|----------|---------|
| **NVIDIA NIM** | `LLM_PROVIDER=nvidia` | `integrate.api.nvidia.com/v1` | Nemotron 3 Ultra, MiniMax-M3 |
| **Ollama local** | `LLM_PROVIDER=ollama` | `localhost:11434/v1` | llama3.2 |
| OpenRouter | `LLM_PROVIDER=openrouter` | openrouter.ai | tencent/hy3:free |
| OpenAI | `LLM_PROVIDER=openai` | api.openai.com | gpt-4o-mini |

Preset NVIDIA :

```env
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=nvapi-...
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=minimaxai/minimax-m3
```

Preset Ollama (gratuit, offline) :

```powershell
ollama pull llama3.2
ollama serve
```

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
```

API modèles : `GET /models` · `POST /models/select` · Dashboard http://localhost:8091/

> Le RAG documentaire fonctionne **sans clé API** (embeddings locaux `sentence-transformers`). Seule la synthèse Planner/Critic nécessite un LLM.

Documentation : [`apps/brain/README.md`](../apps/brain/README.md)

---

## 13. Table des ports

| Port | Service | Stack | URL |
|------|---------|-------|-----|
| 1883 | EMQX MQTT | IoT | — |
| 2181 | Zookeeper | ML API | — |
| 3000 | Grafana | ML API | http://localhost:3000 |
| 5000 | MLflow | ML API | http://localhost:5000 |
| 5173 | Command Center (Vite) | Frontend | http://localhost:5173/command-center |
| 6379 | Redis (Feast) | IoT | — |
| 6566 | Feast serving | IoT | — |
| 8000 | FastAPI | ML API | http://localhost:8000/docs |
| 8080 | Kafka UI | ML API | http://localhost:8080 |
| 8091 | PFE Brain | Brain | http://localhost:8091 |
| 8888 | HorizonX SSE | IoT | http://localhost:8888/dashboard.html |
| 9090 | Prometheus | ML API | http://localhost:9090 |
| 9092 | Kafka | ML API | — |
| 11434 | Ollama | Brain (local) | — |

Cloud Run prod : https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs

---

## 14. Démo jury — `scripts/start_demo.ps1`

Script orchestrateur **Full Cinema** (~5 min) :

```powershell
# Stack complète + replay MQTT + API locale
powershell -File scripts/start_demo.ps1 -Replay -LocalApi

# Cloud Run prod (sans API locale)
powershell -File scripts/start_demo.ps1 -Replay

# Sans frontend
powershell -File scripts/start_demo.ps1 -SkipFrontend
```

| Étape | Action |
|-------|--------|
| 1/6 | Docker ML API (Kafka, MLflow, Grafana, Prometheus) |
| 2/6 | Docker IoT (EMQX, Redis) |
| 3/6 | FastAPI local LightGBM (:8000) |
| 4/6 | HorizonX dashboard (:8888) |
| 5/6 | PFE Brain (:8091) |
| 6/6 | Command Center Vite (:5173) |
| Replay | MQTT replay 1 jour UM6P |

Health checks automatiques + ouverture navigateur Command Center.

---

## 15. Contrats et gates production

| Contrat | Valeur |
|---------|--------|
| Schéma features | `Um6pFeatures` uniquement (`MODEL_KIND=um6p`) |
| Qualité forecast | WAPE campus **< 3 %** (prod ≈ **2,07 %**) |
| Modèles MLflow | `um6p-lightgbm-campus` · `um6p-anomaly-if` |
| Drift PSI | Seuil retrain **≥ 0,25** |
| SSE HorizonX | Snapshot + updates MQTT, keepalive 15 s |
| Cloud | `europe-west1` · project `pfe-smart-eng-achraf` |

---

## 16. Documentation liée

- [Partie 1 — Data Science](./PARTIE_1_DATASCIENCE.md)
- [`docs/architecture/PIPELINE_V2.md`](./architecture/PIPELINE_V2.md)
- [`docs/architecture/MLOPS_DRIFT_RETRAIN.md`](./architecture/MLOPS_DRIFT_RETRAIN.md)
- [`docs/architecture/HORIZONX_SSE.md`](./architecture/HORIZONX_SSE.md)
- [`docs/operations/MONOREPO_MAP.md`](./operations/MONOREPO_MAP.md)
- [`infra/gcp/README.md`](../infra/gcp/README.md)
- [`apps/ml-api/CONTRIBUTING.md`](../apps/ml-api/CONTRIBUTING.md)
