# CAMPUS Ω — Faîde de chaque outil de la pipeline

> **Plateforme d'Analyse Énergétique Dynamique** · jumeau numérique UM6P Benguerir (PFE Achraf ER-RAHOUTI)  
> Document jury — **honnêteté as-built** (sources : `AGENTS.md`, `docs/PROJECT_SPEC_FOR_AI.md`, `chapitre3.tex`, `docker-compose.yml`, `.gitlab-ci.yml`, `apps/brain/README.md`).

**Phrase jury (30 s)** : *« La pipeline va du capteur simulé (MQTT/Kafka) au Gold parquet contracté, entraîne LightGBM (WAPE ≈ 2,1 %), sert via FastAPI + MLflow, se surveille avec Prometheus/Grafana, se présente en Power BI, et s’explique via Brain — le tout versionné et CI/CD sur GitLab. »*

---

## 1. DevOps & orchestration

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **GitLab** | Dépôt monorepo, MR, CI/CD MLOps | Centralise le code, les revues et un pipeline **validate → test → monitor → train → build → deploy** ; garantit qu’une MR ne casse pas l’API ni le contrat V2. | Branche par défaut `master`. Job `lint` encore `allow_failure`. `train-um6p` et `deploy-cloud-run` sont **manuels**. |
| **Docker Compose** | Stack locale démo (`apps/ml-api/docker-compose.yml`) | Un seul `make stack-up` lance Kafka, MLflow, API, Prometheus, Grafana — démo jury reproductible sans installer chaque service à la main. | Pas de Kubernetes. EMQX/MinIO sont dans la stack **iot-edge** séparée, pas dans le compose ML principal. |
| **Makefile + `workflow.py`** | Orchestrateur local (`apps/ml-api/`) | `make dev-check` = gate pre-MR ; `train-um6p` / `register-um6p` / `pipeline-v2` enchaînent les étapes avec codes de sortie déterministes. | Sous Windows, préférer `python workflow.py --step …` si Make indisponible. |
| **Notion** | Export audit exécutif uniquement | Via `POST /audit/generate` → `audit_generator.py` : publie une page KPI pour traçabilité jury/stakeholders quand `NOTION_API_KEY` est configurée. | **N’est pas le RAG Brain.** Aucune sync Notion → vector store. Sans clé → `skipped=True`. |
| **Slack** (optionnel) | Alerting / coordination | Webhook CI (`SLACK_WEBHOOK_URL` dans `.gitlab-ci.yml` pour drift-check) ou outil Brain `send_slack_alert` pour notifier l’équipe. | **Hors stack technique** — pas une couche d’architecture. Inactif si webhook non défini (dry-run). |

**One-liner jury — GitLab** : *« GitLab versionne le code et enchaîne lint, tests, drift PSI, build Docker et déploiement Cloud Run. »*

**One-liner jury — Notion** : *« Notion reçoit l’audit PDF exécutif, pas les documents du chatbot RAG. »*

---

## 2. Ingestion & streaming

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **MQTT / EMQX** | Broker IoT edge (`apps/iot-edge/`) | Protocole publish/subscribe léger pour télémétrie campus (charge, météo, pôles) — modèle industriel du « dernier kilomètre » capteur. | Démo en **mode replay** (`TELEMETRY_DATA_MODE=replay`) : pas de compteurs campus réels. EMQX sur `host.docker.internal:1883`. |
| **Apache Kafka** (+ Zookeeper) | Journal d’événements central | Découple producteurs/consommateurs, permet rejeu et audit (topics `raw_consumption`, `campus.sensors.raw`). | Cluster single-broker prototype ; réplication factor = 1. |
| **Kafka UI** | Supervision topics | Interface web `:8080` pour montrer topics, partitions et consommateurs actifs au jury. | Outil de debug/démo, pas requis en production GCP (→ Pub/Sub). |

**One-liner jury — Kafka** : *« Kafka journalise les événements pour qu’on puisse rejouer et auditer la chaîne. »*

---

## 3. Données (Medallion & stockage)

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **MinIO** (local) | Object storage S3-compatible (`apps/iot-edge/infra/docker/`) | Miroir local de GCS pour artefacts MLflow S3 et couches Delta/Parquet en démo hybride. | **Absent** du `docker-compose.yml` ML-api ; stack iot-edge à lancer à part. |
| **GCS** (GCP) | Bronze/Silver/Gold cloud | Buckets `smart-eng-raw-*` et `smart-eng-delta-*` pour industrialisation ; trajectoire documentée dans `docs/architecture-gcp.md`. | Déploiement cloud **optionnel** ; Terraform dans `infra/gcp/`. |
| **Spark / Delta** | Traitement Medallion batch | Scripts `smart_campus_medallion_pipeline.py` et `batch_medallion_gcs.py` pour Bronze→Silver→Gold avec traçabilité. | **Chemin continu Spark/Delta = roadmap** ; prototype V2 s’appuie surtout sur `build_um6p_gold.py` (pandas/pyarrow). |
| **Gold Parquet + contrat** | Couche ML-ready (`pipeline_2_ai/scripts/build_um6p_gold.py`) | Produit `artifacts/um6p/gold/` avec manifest `um6p-features-v1`, filtrage outage (3 383 h), lags post-filtre — entrée fiable pour LightGBM. | Batch local, pas un pipeline Delta streaming 24/7. |

**One-liner jury — Gold** : *« Le Gold parquet contracté garantit les mêmes features à l’entraînement et au serving. »*

---

## 4. Machine Learning & MLOps

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **MLflow** | Tracking + Model Registry (`:5000`) | Enregistre 8 candidats forecast, métriques (WAPE, RMSE, R²), promotion `um6p-lightgbm-campus` et `um6p-anomaly-if` en Production. | Backend SQLite + volume local ; pas Vertex AI en prod jury. |
| **LightGBM + scikit-learn** | Modèles champion | Forecast campus WAPE **2,066 %** ; Isolation Forest ~**140** anomalies (~1 % contamination). | Entraînement CPU ; 8 modèles comparés, un seul servi par défaut. |
| **PSI (drift)** | Monitoring distributions | `GET /drift` compare features servies vs baseline JSON ; seuils 0,10 / 0,25. | En replay démo, PSI « significant » est **attendu** — preuve que le moniteur fonctionne, pas que le modèle est mort. |

**One-liner jury — MLflow** : *« MLflow trace chaque expérience et tient le registre du modèle Production. »*

---

## 5. Serving (inférence)

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **FastAPI** (`smart-eng-api` `:8000`) | API de serving MLOps | `/predict`, `/anomaly`, `/drift`, `/predict/online`, Swagger `:8000/docs` — validation Pydantic stricte (`Um6pFeatures`). | Inférence ≈ 2 ms ; `MODEL_KIND=um6p` imposé par compose. Ne pas mélanger schéma ASHRAE. |
| **Online features** (`online_features.py`) | Cache in-process V2 | Maintient lags/rolling sans Redis pour rapprocher le serving du flux Kafka/MQTT. | Cache mémoire process — pas Feast/Redis en prod prototype. |

**One-liner jury — FastAPI** : *« FastAPI sert LightGBM et l’Isolation Forest avec contrat de features strict. »*

---

## 6. Observabilité

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **Prometheus** (`:9090`) | Collecte métriques | Scrape `GET /metrics` : latence, compteurs prédiction/anomalie, `feature_drift_psi`. | Stack locale ; en GCP → Cloud Logging/Run metrics en complément. |
| **Grafana** (`:3000`) | Dashboards ops | Visualise santé API, latence, drift PSI — public **équipe data / SRE**, pas décideurs métier. | Dashboards provisionnés ; mot de passe démo documenté (`admin` / `smarteng123`). |

**One-liner jury — Grafana** : *« Grafana montre la santé technique en quasi temps réel ; Power BI, le reporting décideur. »*

---

## 7. Business Intelligence

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **Power BI** | BI exécutive | Rapport `campus_energy_CLEAN.pbix` : charge campus, pôles, météo, KPI MLOps (WAPE, PSI) pour gestionnaires énergétiques. | **Desktop manuel uniquement** — ne jamais éditer le `.pbix` en script. Données : CSV (`export_powerbi_data.py`) + vues BigQuery optionnelles. |

**One-liner jury — Power BI** : *« Power BI agrège charge, météo et KPI MLOps pour le décideur énergétique. »*

---

## 8. Intelligence artificielle & portail

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **Brain** (`:8091`) | Assistant Graph-RAG multi-agent | 6 agents LangGraph : explique architecture, modèles, métriques avec citations ; actions MLOps (health, retrain, audit). | RAG = MiniLM local ou Nemotron embed **optionnel** + FlashRank + graphe **in-memory** (~28 entités). |
| **Nemotron / Ollama** | LLM Planner | Nemotron 3 Ultra (NVIDIA NIM) ou Ollama llama3.2 pour synthèse jury ; safety NVIDIA optionnelle. | **Pas de failover LLM auto** (`failover.py` non câblé). GPT-4 hors sélecteur UI. |
| **Qdrant** | Vector DB persistante | Scaffold `knowledge/qdrant_store.py` pour persistance future des embeddings. | **Non branché au démarrage** — store in-memory par défaut. |
| **Command Center** (`:5173`) | Portail React/Vite | Entrée unique démo : graphe Cytoscape, liens MLflow/Kafka/Grafana/Brain, widget support. | Ne remplace pas les outils spécialisés — agrégateur visuel. |

**One-liner jury — Brain** : *« Brain répond en citant la doc du repo ; Qdrant et Notion ne sont pas sa base RAG. »*

---

## 9. Cloud (optionnel)

| Outil | Rôle dans la pipeline | Faîde concrète (1–2 phrases) | Honnêteté / limite |
|-------|----------------------|------------------------------|-------------------|
| **Cloud Run + GCP** | Serving cloud | Job GitLab `deploy-cloud-run` pousse la **même image** FastAPI ; drift-check CI pointe vers URL prod. | Déploiement **manuel** ; secrets `GCP_*` dans CI/CD GitLab, jamais commités. |
| **Pub/Sub + BigQuery** | Ingestion/analytique cloud | Cible GCP pour remplacer Kafka/MinIO ; BigQuery alimente Power BI en mode hybride. | Trajectoire documentée ; stack jury = locale Docker. |

**One-liner jury — Cloud Run** : *« Même API UM6P en local et sur Cloud Run — seule l’infra change. »*

---

## 10. Synthèse par couche (vue jury)

```
DevOps     : GitLab · Docker Compose · Makefile/workflow.py · Notion (audit) · Slack (alerte opt.)
Ingestion  : MQTT/EMQX · Kafka · Kafka UI
Data       : MinIO ↔ GCS · Spark/Delta (roadmap) · Gold Parquet + contrat um6p-features-v1
ML         : MLflow · LightGBM · Isolation Forest · PSI
Serving    : FastAPI · online_features (cache in-process)
Observabilité : Prometheus · Grafana
BI         : Power BI Desktop (campus_energy_CLEAN.pbix)
IA         : Brain (LangGraph) · Nemotron/Ollama · Command Center · Qdrant (scaffold)
Cloud      : Cloud Run · GCS · Pub/Sub (optionnel)
```

---

## 11. Comparatif express — 4 outils clés

| | **GitLab** | **Notion** | **MLflow** | **Grafana** |
|--|------------|------------|------------|-------------|
| **Rôle** | CI/CD + versioning | Publication audit exécutif | Registre modèles & expériences | Supervision technique temps réel |
| **Public** | Développeurs / MLOps | Stakeholders / jury (trace audit) | Data scientists | Équipe ops / démo technique |
| **Dans la démo** | Pipeline MR + jobs planifiés drift | Page KPI si clé API | UI `:5000` + promotion Production | Dashboard `:3000` latence + PSI |
| **Limite honnête** | Train/deploy manuels | **Pas** source RAG Brain | SQLite local, pas cloud ML géré | Complète Power BI, ne la remplace pas |

---

*Généré pour la soutenance CAMPUS Ω — ne pas committer de secrets (`.env`, clés Notion/GCP/NVIDIA).*
