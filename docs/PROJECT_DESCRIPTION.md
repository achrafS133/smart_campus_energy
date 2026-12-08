# CAMPUS Ω — Descriptions projet (CV + académique)

> Project description for the Master's PFE **CAMPUS Ω** — a real-time smart campus energy supervision, load forecasting, and anomaly detection platform for UM6P Benguerir. This document provides copy-paste ready CV snippets (FR + EN) and a full bilingual academic description.

---

## Livrable principal — Version CV (à copier-coller)

### Format recommandé pour le CV

**CAMPUS Ω — Plateforme Smart Campus Énergétique**
*PFE Master Data Science & IA · UMI × UM6P Benguerir · 2025–2026*

**Résumé (2 lignes)**
Conception et industrialisation d'une plateforme de supervision énergétique en temps réel pour le campus UM6P : ingestion IoT (MQTT/Kafka), lakehouse Medallion (PySpark/Delta Lake), prévision de charge (LightGBM, WAPE 2,1 %) et détection d'anomalies (Isolation Forest), servies via API FastAPI et visualisées dans Grafana et Power BI.

**Réalisations clés**
- Architecturé et déployé un pipeline de données bout-en-bout (EMQX → Kafka → Bronze/Silver/Gold Delta Lake) avec contrat de features versionné et stack Docker containerisée.
- Comparé 8 modèles de prévision sous MLflow ; mis en production un modèle LightGBM atteignant **WAPE 2,07 %**, **R² 0,96** et **RMSE 6,5 kW** sur la charge horaire campus.
- Implémenté la détection d'anomalies non supervisée (Isolation Forest) et le monitoring de dérive (PSI) exposés via API REST FastAPI avec métriques Prometheus/Grafana.
- Développé des interfaces de pilotage : portail React (Command Center), dashboards Power BI (Executive, MLOps, Drift, IoT) et assistant RAG multi-agent (LangGraph).
- Intégré une chaîne MLOps complète : entraînement, registry MLflow, serving, CI/CD GitLab et architecture hybride locale/GCP (Cloud Run, Pub/Sub, BigQuery).

**Stack :** Python · PySpark · Delta Lake · Kafka · EMQX · LightGBM · scikit-learn · FastAPI · MLflow · Docker · Grafana · Prometheus · Power BI · React · GCP

---

### English CV version

**CAMPUS Ω — Smart Campus Energy Platform**
*Master's Thesis (PFE) · UMI × UM6P Benguerir · 2025–2026*

**Summary (2 lines)**
Designed and productionized a real-time energy supervision platform for UM6P campus: IoT ingestion (MQTT/Kafka), Medallion lakehouse (PySpark/Delta Lake), load forecasting (LightGBM, 2.1% WAPE) and anomaly detection (Isolation Forest), served via FastAPI and visualized in Grafana and Power BI.

**Key achievements**
- Architected and deployed an end-to-end data pipeline (EMQX → Kafka → Bronze/Silver/Gold Delta Lake) with versioned feature contracts and a containerized Docker stack.
- Benchmarked 8 forecasting models under MLflow; deployed a LightGBM model achieving **2.07% WAPE**, **R² 0.96** and **6.5 kW RMSE** on hourly campus load.
- Implemented unsupervised anomaly detection (Isolation Forest) and drift monitoring (PSI) exposed through a FastAPI REST API with Prometheus/Grafana observability.
- Built operational front-ends: React Command Center, Power BI dashboards (Executive, MLOps, Drift, IoT) and a multi-agent RAG assistant (LangGraph).
- Delivered a full MLOps loop: training, MLflow registry, serving, GitLab CI/CD and a hybrid local/GCP architecture (Cloud Run, Pub/Sub, BigQuery).

**Stack:** Python · PySpark · Delta Lake · Kafka · EMQX · LightGBM · scikit-learn · FastAPI · MLflow · Docker · Grafana · Prometheus · Power BI · React · GCP

---

### Variante ultra-courte (si peu de place sur le CV)

**CAMPUS Ω** — PFE UMI/UM6P : plateforme MLOps de prévision énergétique campus (LightGBM, WAPE 2,1 %) avec pipeline streaming Kafka/Delta Lake, API FastAPI, drift PSI et dashboards Grafana/Power BI.

---

## Version académique complète (mémoire / portfolio)

A publication-ready project description in **English** (GitHub/portfolio) and **French** (academic report), structured in four sections. Content is aligned with the repository ([README.md](../README.md), [docs/rapport-pfe-campus-omega.md](rapport-pfe-campus-omega.md)) and includes the academic honesty statement about the **digital twin** methodology.

---

## English Version

### 1. Executive Summary

**CAMPUS Ω** is a real-time smart campus energy supervision, load forecasting, and anomaly detection platform developed as a Master's Projet de Fin d'Études (PFE) in partnership between the **Université Moulay Ismail (UMI)** and **Université Mohammed VI Polytechnique (UM6P)** at the Benguerir campus. Conceived as an **energy digital twin**, the platform addresses a critical operational gap: university campuses generate highly dynamic electrical loads driven by HVAC demand, academic calendars, and occupancy patterns—yet energy data often remains fragmented across historical archives, weather feeds, and IoT streams, with predictive models confined to offline notebooks.

CAMPUS Ω industrializes the full data-to-decision chain. It ingests sensor telemetry through an MQTT/Kafka streaming backbone, processes data via a **Medallion lakehouse** (Bronze → Silver → Gold), trains and serves machine learning models under a closed **MLOps** loop (MLflow registry, FastAPI inference, drift monitoring), and exposes insights through operational dashboards (Grafana, Power BI) and a unified Command Center. For UM6P, the platform demonstrates how a research-grade Smart Campus initiative can evolve into a production-ready capability: enabling proactive load management, early anomaly detection, and evidence-based energy optimization—while remaining architecturally prepared for integration with physical campus meters when available.

---

### 2. Architecture & Data Flow

CAMPUS Ω follows a **hybrid, cloud-ready architecture** that mirrors a local Docker stack against a Google Cloud Platform (GCP) target plane (Pub/Sub, GCS, Cloud Run in `europe-west1`).

```mermaid
flowchart LR
    subgraph ingestion [Ingestion Layer]
        Sensors[IoT_Simulators]
        EMQX[EMQX_MQTT_Broker]
        Kafka[Apache_Kafka]
    end
    subgraph processing [Lakehouse Processing]
        Bronze[Bronze_Delta]
        Silver[Silver_Delta]
        Gold[Gold_Features]
    end
    subgraph ml [MLOps and Serving]
        Train[Training_Pipeline]
        MLflow[MLflow_Registry]
        API[FastAPI_Serving]
    end
    subgraph viz [Observability and BI]
        Prom[Prometheus]
        Grafana[Grafana]
        PBI[Power_BI]
        CC[Command_Center]
    end
    Sensors --> EMQX
    EMQX --> Kafka
    Kafka --> Bronze
    Bronze --> Silver
    Silver --> Gold
    Gold --> Train
    Train --> MLflow
    MLflow --> API
    API --> Prom
    Prom --> Grafana
    Gold --> PBI
    API --> CC
```

**Ingestion (IoT Edge).** Campus devices and replay simulators publish structured JSON telemetry to **EMQX** (MQTT broker) on topics such as `campus/{building}/{floor}/{room}/sensor`. An MQTT-to-Kafka bridge forwards validated messages to Kafka topics including `campus.sensors.raw`, `campus.occupancy.raw`, `raw_consumption`, and `raw_weather`. A quarantine topic (`campus.sensors.quarantine`) isolates malformed payloads, preserving pipeline integrity.

**Processing (Medallion Lakehouse).** **Apache Kafka** acts as the durable event backbone. **PySpark** streaming jobs materialize a Medallion architecture in **Delta Lake**: Bronze tables capture raw IoT events; Silver layers apply schema enforcement, deduplication, and weather enrichment (Benguerir Open-Meteo data); Gold layers aggregate campus-level hourly features under a versioned contract (`um6p-features-v1`, 23 forecast features, 13,993 operational rows after outage filtering). Pipeline V2 formalizes this path via a Gold Parquet artifact consumed by both training and online inference caches.

**Serving & Observability.** The **FastAPI** service (`:8000`) exposes forecast (`/predict`, `/predict/online`), anomaly (`/anomaly`), drift (`/drift`), and Prometheus metrics (`/metrics`). **Grafana** dashboards visualize prediction latency, anomaly counts, and PSI drift signals; **Power BI** semantic models (and optional BigQuery views) deliver executive, MLOps, drift, and IoT pages for strategic stakeholders.

---

### 3. Advanced Analytics & Machine Learning

**Load Forecasting — LightGBM.** Eight model families were benchmarked under MLflow tracking (Baseline, Ridge, ElasticNet, Random Forest, Extra Trees, HistGBM, LightGBM, XGBoost). The production champion, **`um6p-lightgbm-campus`**, achieves **WAPE 2.066%**, **RMSE 6.529 kW**, **MAE 4.848 kW**, and **R² 0.9603** on a temporally held-out test set. Features combine cyclic calendar encodings (hour, day-of-week, day-of-year), academic break indicators, causal load lags (1h / 24h / 168h), rolling statistics, and Benguerir weather derivatives (temperature, humidity, HDD/CDD). Training applies rigorous data hygiene: operational start at **2024-05-15**, removal of a January–May sensor outage window (3,383 hours, ~19.3% of raw data), and strict separation from legacy ASHRAE schemas to prevent feature leakage.

**Anomaly Detection — Isolation Forest.** A separate **`um6p-anomaly-if`** pipeline (RobustScaler → Isolation Forest, 300 estimators, ~1% contamination) operates on 16 compact features including load residuals, z-scores, pole-level shares, and calendar context. It flagged **140 anomalous events** in the evaluation window—surfacing operational incidents, replay artifacts, or regime shifts without requiring labeled fault data.

**MLOps Integration.** Models are registered in **MLflow**, served via FastAPI with hot-reload support, and monitored through **Population Stability Index (PSI)** drift checks on a 500-observation sliding window. ONNX export enables edge inference in the IoT stack. CI/CD gates (contract validation, WAPE thresholds, PSI alerts) ensure that only promoted artifacts reach Production.

> **Methodological note:** Results are based on a **digital twin** (ASHRAE-derived load profiles re-timestamped onto a 2024–2025 timeline with real Benguerir weather), not certified physical UM6P meters. The feature contracts, serving APIs, and Medallion schemas are designed for seamless transition to live meter data.

---

### 4. Key Features & Business Impact

- **End-to-end streaming pipeline** — MQTT → Kafka → Spark/Delta Medallion with sub-minute telemetry replay for live demonstration and jury-ready observability.
- **Production-grade MLOps** — MLflow experiment tracking, model registry with Production staging, FastAPI serving, automated drift monitoring, and GitLab CI/CD with scheduled health checks.
- **High-accuracy load forecasting** — LightGBM campus model at **~2.1% WAPE**, enabling day-ahead and hour-ahead planning for HVAC scheduling and demand-response strategies.
- **Unsupervised anomaly detection** — Real-time Isolation Forest scoring via `/anomaly`, integrated into Grafana counters and Command Center health views.
- **Multi-stakeholder dashboards** — Grafana for SRE/ML engineers (latency, PSI, anomaly rates); Power BI for executives (campus load trends, model comparison, MLOps KPIs).
- **Scalable hybrid architecture** — Local Docker stack for development and jury demos; GCP mirror (Pub/Sub, GCS Delta, Cloud Run) for cloud-scale deployment at UM6P.
- **Digital twin honesty & auditability** — Versioned feature contracts (`um6p-features-v1`), PDF audit reports, and a multi-agent RAG assistant (PFE Brain) for transparent project explanation.
- **Energy optimization potential** — Accurate forecasts and early anomaly alerts support peak shaving, preventive maintenance, and data-driven sustainability reporting aligned with UM6P's Smart Campus and energy-transition objectives.

---

## French Version (Version française)

### 1. Résumé exécutif

**CAMPUS Ω** est une plateforme de supervision énergétique en temps réel, de prévision de charge et de détection d'anomalies, développée dans le cadre d'un Projet de Fin d'Études (PFE) de Master en partenariat entre l'**Université Moulay Ismail (UMI)** et l'**Université Mohammed VI Polytechnique (UM6P)** sur le campus de Benguerir. Conçue comme un **jumeau numérique énergétique**, la plateforme répond à un enjeu opérationnel majeur : les campus universitaires génèrent des charges électriques fortement dynamiques, sensibles à la climatisation, au calendrier académique et aux régimes d'occupation—tandis que les données restent souvent fragmentées et les modèles prédictifs confinés à des notebooks isolés.

CAMPUS Ω industrialise la chaîne complète « données → décision ». Elle ingère la télémétrie capteurs via une backbone de streaming MQTT/Kafka, traite les données selon une architecture **Medallion** lakehouse (Bronze → Silver → Gold), entraîne et sert des modèles d'apprentissage automatique dans une boucle **MLOps** fermée (registry MLflow, inférence FastAPI, surveillance du drift), et expose les insights via des tableaux de bord opérationnels (Grafana, Power BI) et un Command Center unifié. Pour l'UM6P, la plateforme démontre comment une initiative Smart Campus de niveau recherche peut évoluer vers une capacité industrialisable : pilotage proactif de la charge, détection précoce d'anomalies et optimisation énergétique fondée sur les données—tout en restant architecturalement prête pour le branchement ultérieur de compteurs physiques.

---

### 2. Architecture et flux de données

CAMPUS Ω repose sur une **architecture hybride prête pour le cloud**, miroir d'une stack Docker locale vers un plan GCP cible (Pub/Sub, GCS, Cloud Run en `europe-west1`).

**Couche d'ingestion (IoT Edge).** Les capteurs et simulateurs de replay publient des télémétries JSON structurées vers **EMQX** (broker MQTT) sur des topics tels que `campus/{bâtiment}/{étage}/{salle}/sensor`. Un pont MQTT→Kafka achemine les messages validés vers les topics Kafka (`campus.sensors.raw`, `campus.occupancy.raw`, `raw_consumption`, `raw_weather`). Un topic de quarantaine (`campus.sensors.quarantine`) isole les payloads malformés.

**Traitement (Lakehouse Medallion).** **Apache Kafka** constitue le backbone événementiel. Des jobs **PySpark** en streaming matérialisent l'architecture Medallion en **Delta Lake** : Bronze (événements bruts), Silver (schéma, déduplication, enrichissement météo Benguerir), Gold (features horaires campus sous contrat versionné `um6p-features-v1`, 23 variables de prévision, 13 993 lignes opérationnelles après filtrage d'outage). Le Pipeline V2 formalise ce chemin via un artefact Gold Parquet consommé par l'entraînement et le cache d'inférence online.

**Serving et observabilité.** Le service **FastAPI** (`:8000`) expose la prévision (`/predict`, `/predict/online`), l'anomalie (`/anomaly`), le drift (`/drift`) et les métriques Prometheus (`/metrics`). **Grafana** visualise latence, compteurs d'anomalies et signaux PSI ; **Power BI** (et vues BigQuery optionnelles) adresse les pages Executive, MLOps, Drift et IoT pour les décideurs.

---

### 3. Analytique avancée et Machine Learning

**Prévision de charge — LightGBM.** Huit familles de modèles ont été comparées sous suivi MLflow. Le champion de production, **`um6p-lightgbm-campus`**, atteint un **WAPE de 2,066 %**, un **RMSE de 6,529 kW**, un **MAE de 4,848 kW** et un **R² de 0,9603** sur un jeu de test temporel. Les features combinent encodages cycliques du calendrier, indicateurs de vacances académiques, lags causaux (1h / 24h / 168h), statistiques glissantes et dérivées météo de Benguerir. L'entraînement applique une hygiène rigoureuse : début opérationnel au **15 mai 2024**, exclusion de la fenêtre d'outage janvier–mai (3 383 heures, ≈ 19,3 % des données brutes).

**Détection d'anomalies — Isolation Forest.** Un pipeline distinct **`um6p-anomaly-if`** (RobustScaler → Isolation Forest, 300 estimateurs, contamination ≈ 1 %) opère sur 16 features compactes (résidus, z-scores, parts par pôle, contexte calendaire). Il a signalé **140 événements anormaux** sans données de panne étiquetées.

**Intégration MLOps.** Modèles enregistrés dans **MLflow**, servis via FastAPI avec rechargement à chaud, surveillés par **PSI** (Population Stability Index) sur fenêtre glissante de 500 observations. Export ONNX pour l'inférence edge. Des gates CI/CD (contrat de features, seuils WAPE, alertes PSI) garantissent la promotion contrôlée vers Production.

> **Note méthodologique :** Les résultats portent sur un **jumeau numérique** (profils ASHRAE re-datés + météo réelle Benguerir), et non sur des compteurs physiques certifiés UM6P. Les contrats de features, APIs de serving et schémas Medallion sont conçus pour une transition fluide vers des données réelles.

---

### 4. Fonctionnalités clés et impact métier

- **Pipeline de streaming bout-en-bout** — MQTT → Kafka → Spark/Delta Medallion avec replay télémétrique en temps quasi réel pour démonstration et observabilité jury.
- **MLOps de niveau production** — Suivi MLflow, registry avec staging Production, serving FastAPI, monitoring du drift automatisé, CI/CD GitLab avec contrôles planifiés.
- **Prévision de charge haute précision** — Modèle LightGBM campus à **~2,1 % WAPE**, permettant la planification HVAC et les stratégies de demand-response.
- **Détection d'anomalies non supervisée** — Scoring Isolation Forest en temps réel via `/anomaly`, intégré aux compteurs Grafana et au Command Center.
- **Tableaux de bord multi-publics** — Grafana pour les ingénieurs (latence, PSI, taux d'anomalies) ; Power BI pour les décideurs (tendances de charge, comparaison de modèles, KPIs MLOps).
- **Architecture hybride scalable** — Stack Docker locale pour le développement ; miroir GCP (Pub/Sub, GCS Delta, Cloud Run) pour le déploiement à l'échelle campus.
- **Transparence et auditabilité du jumeau** — Contrats de features versionnés, rapports d'audit PDF, assistant RAG multi-agent (PFE Brain) pour l'explication transparente du projet.
- **Potentiel d'optimisation énergétique** — Prévisions fiables et alertes précoces pour l'écrêtement des pics, la maintenance préventive et le reporting RSE, alignés sur les objectifs Smart Campus et transition énergétique de l'UM6P.
