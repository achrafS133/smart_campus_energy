# -*- coding: utf-8 -*-
"""Build upgraded CAMPUS Ω PFE mémoire + DOCX/PDF exports."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT_MD = DOCS / "rapport-pfe-campus-omega.md"
OUT_DOCX = DOCS / "rapport-pfe-campus-omega-PRO.docx"
OUT_PDF = DOCS / "rapport-pfe-campus-omega-PRO.pdf"
OUT_PDF_ALT = ROOT / "rapport-achraf" / "ER-RAHOUTI_CAMPUS_OMEGA_rapport.pdf"
FIG_MD = DOCS / "rapport-pfe-figures.md"


def md() -> str:
    return r'''<div align="center">

**ROYAUME DU MAROC**  
**Université Moulay Ismail — Meknès**  
**Master Data Science & Artificial Intelligence**

<br/>

**En partenariat avec**  
**Université Mohammed VI Polytechnique (UM6P) — Benguerir**

<br/><br/>

# MÉMOIRE DE PROJET DE FIN D'ÉTUDES

<br/>

## Real-Time Smart Campus Energy Supervision & Optimization Platform

### CAMPUS Ω  
#### Jumeau numérique énergétique · Pipeline Medallion · MLOps · Business Intelligence

<br/><br/>

**Présenté et soutenu par**  
**ER-RAHOUTI Achraf**

<br/>

| | |
|:--|:--|
| **Filière** | Master Data Science & Artificial Intelligence |
| **Année universitaire** | 2025–2026 |
| **Terrain / partenaire** | UM6P Benguerir — Smart Campus énergétique |
| **Encadrant académique** | *[À compléter]* |
| **Encadrant / tuteur terrain** | *[À compléter]* |
| **Membres du jury** | *[À compléter]* |

<br/>

**Mots-clés :** Smart Campus · prévision de charge électrique · MLOps · architecture Medallion · Isolation Forest · LightGBM · data drift (PSI) · Power BI · jumeau numérique énergétique · Google Cloud Platform

</div>

---

## Dédicace

Je dédie ce travail à mes chers parents, pour leur amour, leurs sacrifices et leur soutien constant tout au long de mes études. Leur confiance et leurs encouragements ont toujours été une source de motivation.

À ma famille, pour son soutien et sa présence à chaque étape de mon parcours.

À mes amis, pour leur amitié, leurs encouragements et les moments de partage qui ont rendu cette expérience plus enrichissante.

Enfin, à tous mes enseignants et professeurs, qui ont contribué à ma formation et à l'acquisition de mes connaissances, je témoigne ma profonde gratitude.

---

## Remerciements

Avant tout, je remercie Dieu le Tout-Puissant de m'avoir donné la force, la patience et la persévérance nécessaires pour mener à bien ce travail.

Je tiens à exprimer ma profonde gratitude envers l'encadrement académique de l'**Université Moulay Ismail (UMI)** de Meknès, qui a accompagné la conception, la formalisation scientifique et la rédaction de ce Projet de Fin d'Études. Leur exigence méthodologique a guidé le passage d'une preuve de concept notebook vers une plateforme MLOps reproductible.

Mes remerciements s'adressent également aux équipes techniques et scientifiques de l'**Université Mohammed VI Polytechnique (UM6P)** à Benguerir, qui ont rendu possible l'ancrage de ce travail dans un contexte de *Smart Campus* réel — même lorsque les compteurs physiques n'étaient pas encore branchés, le cadre institutionnel et les enjeux énergétiques du site ont structuré chaque choix d'architecture.

Je remercie les contributeurs et mainteneurs des briques open source mobilisées — **MLflow**, **FastAPI**, **Apache Kafka**, **EMQX**, **Prometheus**, **Grafana**, **LightGBM**, **scikit-learn**, **MinIO**, **LangGraph** — sans lesquelles la construction d'une plateforme bout-en-bout n'aurait pas été envisageable dans le délai d'un PFE.

Je remercie enfin les membres du jury pour l'intérêt qu'ils portent à ce travail, ainsi que ma famille et mes amis pour leur soutien et leurs encouragements. À toutes les personnes ayant contribué, de près ou de loin, à la réalisation de ce projet, j'adresse ma sincère reconnaissance. Toute erreur ou approximation restante m'est entièrement imputable.

---

## Résumé

Dans un contexte où les campus universitaires s'imposent comme laboratoires grandeur nature de la transition énergétique, la capacité à collecter, structurer, prédire et superviser la charge électrique devient un levier opérationnel et scientifique déterminant. À l'**UM6P Benguerir**, densification des usages, climatisation saisonnière et régimes d'occupation hétérogènes génèrent une charge fortement dynamique, sensible à la météorologie et au calendrier académique.

Cependant, les approches « notebook seuls » se heurtent à trois freins : fragmentation des données (historique, météo, IoT), absence de boucle **MLOps** fermée (serving, drift, promotion), et faible lisibilité pour le décideur. Sans industrialisation, chaque modèle performant offline reste difficile à maintenir, à auditer et à démontrer.

Afin de répondre à ces enjeux, le présent Projet de Fin d'Études propose **CAMPUS Ω**, une plateforme hybride de supervision et d'optimisation énergétique articulée autour de quatre piliers : (i) un *jumeau numérique* de charge horaire, (ii) une pipeline **Medallion** (Bronze / Silver / Gold), (iii) une couche **MLOps** complète (entraînement, registry, serving, drift), (iv) des interfaces de pilotage (API FastAPI, Grafana / Prometheus, Command Center, HorizonX, Power BI, assistant PFE Brain).

Sur le plan prédictif, **huit** familles de modèles ont été entraînées et comparées sous suivi MLflow. Le modèle **LightGBM campus** (`um6p-lightgbm-campus`, stage *Production*) atteint un **WAPE de 2,066 %**, un **RMSE de 6,529 kW**, un **MAE de 4,848 kW** et un **R² de 0,9603**, sur une fenêtre opérationnelle débutant le **15 mai 2024** après filtrage de l'outage janvier–mai (**3 383** heures écartées, ≈ **19,3 %** des lignes brutes). La détection d'anomalies repose sur un **Isolation Forest** (`um6p-anomaly-if`) signalant **140** événements (taux ≈ **1 %**). Le monitoring de dérive (PSI) sur une fenêtre glissante de **500** observations révèle un statut global **significant** (PSI max ≈ **6,97**), cohérent avec un *replay* IoT de démonstration distinct de la baseline d'entraînement — signal attendu du moniteur, non défaut de plateforme.

L'architecture déployée est **hybride** : stack Docker locale (Kafka, EMQX, MinIO, MLflow, FastAPI `:8000`, Grafana / Prometheus) miroir d'un plan GCP (`europe-west1`) fondé sur Pub/Sub, GCS et Cloud Run. Les résultats portent explicitement sur un **jumeau numérique** (profils ASHRAE re-datés + météo Benguerir Open-Meteo), et non sur des compteurs physiques UM6P certifiés ; la méthode, les contrats de features et le serving sont conçus pour un branchement ultérieur.

**Classification thématique :** Data Science appliquée · Ingénierie MLOps · Smart Campus / IoT énergétique.

**Mots-clés :** Analyse de données, prévision de charge, MLOps, architecture Medallion, LightGBM, Isolation Forest, data drift (PSI), Power BI, jumeau numérique énergétique, Smart Campus, UM6P Benguerir, Google Cloud Platform.

---

## Abstract

In a context where university campuses act as living laboratories for the energy transition, the ability to collect, structure, forecast and supervise electrical load has become both an operational and a scientific lever. At **UM6P Benguerir**, densifying digital uses, seasonal HVAC demand and heterogeneous occupancy regimes produce a highly dynamic load, sensitive to weather and the academic calendar.

Standalone notebook approaches face three recurring limitations: fragmented data (history, weather, IoT), the absence of a closed **MLOps** loop (serving, drift, promotion), and poor readability for decision-makers. Without industrialization, even a strong offline model remains hard to maintain, audit and demonstrate.

This Master's thesis introduces **CAMPUS Ω**, a hybrid energy supervision and optimization platform built on four pillars: (i) an hourly campus-load digital twin, (ii) a **Medallion** lakehouse pipeline (Bronze / Silver / Gold), (iii) a full **MLOps** stack (training, registry, serving, drift monitoring), and (iv) operational front-ends (FastAPI, Grafana / Prometheus, Command Center, HorizonX, Power BI and the PFE Brain assistant).

Eight forecasting families were trained under MLflow tracking. The production **LightGBM campus** model (`um6p-lightgbm-campus`) achieves **WAPE 2.066%**, **RMSE 6.529 kW**, **MAE 4.848 kW** and **R² 0.9603**, after an operational start cut at **2024-05-15** and removal of a January–May outage window (**3,383** dropped hours, ~**19.3%** of raw rows). Anomalies are detected by an **Isolation Forest** (`um6p-anomaly-if`) yielding **140** flagged events (~**1%** rate). Population Stability Index (PSI) monitoring on a 500-sample sliding window reports an overall **significant** status (max PSI ≈ **6.97**), consistent with a live IoT *replay* distribution distinct from the training baseline — an expected monitor signal, not a platform failure.

The architecture is **hybrid**: a local Docker stack mirroring a GCP plane (`europe-west1`) with Pub/Sub, GCS and Cloud Run. Results are explicitly based on a **digital twin** (ASHRAE-derived load profiles + Benguerir Open-Meteo weather), not certified physical UM6P meters; schemas, gates and serving are designed for a later meter hookup.

**Keywords:** Data analysis, load forecasting, MLOps, Medallion architecture, LightGBM, Isolation Forest, data drift (PSI), Power BI, energy digital twin, Smart Campus, UM6P Benguerir, Google Cloud Platform.

---

## Table des matières

| N° | Titre |
|----|-------|
| — | Dédicace |
| — | Remerciements |
| — | Résumé / Abstract |
| — | Table des matières |
| — | Liste des figures |
| — | Liste des tableaux |
| — | Liste des acronymes |
| — | Introduction générale |
| **1** | Contexte général du projet |
| **2** | État de l'art |
| **3** | Architecture système et ingénierie des données |
| **4** | MLOps et modélisation prédictive |
| **5** | Business Intelligence et supervision opérationnelle |
| — | Conclusion générale et perspectives |
| — | Bibliographie / Webographie |
| — | Annexes |

> *Les numéros de page seront mis à jour après export Word / LaTeX et pagination finale.*

### Liste des figures

| N° | Légende | Chapitre |
|----|---------|----------|
| **Figure 1.1** | Positionnement institutionnel UMI ↔ UM6P Benguerir | Ch. 1 |
| **Figure 1.2** | Organisation temporelle du PFE (vue Gantt synthétique) | Ch. 1 |
| **Figure 2.1** | Architecture Medallion — flux Bronze → Silver → Gold | Ch. 2 |
| **Figure 2.2** | Miroir Local ↔ GCP (même logique métier) | Ch. 2 |
| **Figure 3.1** | Architecture exécutive CAMPUS Ω (blueprint Eraser) | Ch. 3 |
| **Figure 3.2** | Stockage objet MinIO | Ch. 3 |
| **Figure 3.3** | Broker MQTT EMQX | Ch. 3 |
| **Figure 3.4** | Supervision des topics Kafka | Ch. 3 |
| **Figure 3.5** | Interface HorizonX (télémétrie live) | Ch. 3 |
| **Figure 4.1** | Suivi d'expériences MLflow | Ch. 4 |
| **Figure 4.2** | API de serving ML (Swagger) | Ch. 4 |
| **Figure 4.3** | Tableau de bord Brain | Ch. 4 |
| **Figure 5.1** | *[PLACEHOLDER]* Power BI — page Executive | Ch. 5 |
| **Figure 5.2** | *[PLACEHOLDER]* Power BI — page MLOps | Ch. 5 |
| **Figure 5.3** | *[PLACEHOLDER]* Power BI — page Drift | Ch. 5 |
| **Figure 5.4** | *[PLACEHOLDER]* Power BI — page IoT | Ch. 5 |
| **Figure 5.5** | Interface Grafana | Ch. 5 |
| **Figure 5.6** | Cibles Prometheus | Ch. 5 |
| **Figure 5.7** | Dashboard Grafana campus énergie | Ch. 5 |
| **Figure 5.8** | Command Center — vue opérationnelle | Ch. 5 |

*Inventaire détaillé :* `docs/rapport-pfe-figures.md`.

### Liste des tableaux

| N° | Titre | Chapitre |
|----|-------|----------|
| **Tableau 1.1** | Objectifs mesurables de CAMPUS Ω | Ch. 1 |
| **Tableau 1.2** | Contraintes du projet | Ch. 1 |
| **Tableau 1.3** | Phases de réalisation (Agile / sprints) | Ch. 1 |
| **Tableau 1.4** | Traçabilité des affirmations quantitatives | Ch. 1 |
| **Tableau 2.1** | Positionnement face aux approches concurrentes | Ch. 2 |
| **Tableau 2.2** | Comparaison Medallion / Lambda / Kappa | Ch. 2 |
| **Tableau 2.3** | Justification de l'architecture hybride Local ↔ GCP | Ch. 2 |
| **Tableau 3.1** | Cartographie des applications du monorepo | Ch. 3 |
| **Tableau 3.2** | Inventaire Docker Compose (services ML) | Ch. 3 |
| **Tableau 3.3** | Familles de features Gold UM6P | Ch. 3 |
| **Tableau 3.4** | Construction du jumeau numérique | Ch. 3 |
| **Tableau 3.5** | Règles de qualité et fenêtre opérationnelle | Ch. 3 |
| **Tableau 3.6** | Split temporel train / test | Ch. 3 |
| **Tableau 3.7** | Contrat `um6p-features-v1` (23 features) | Ch. 3 |
| **Tableau 4.1** | KPI LightGBM Production | Ch. 4 |
| **Tableau 4.2** | Comparaison des huit modèles | Ch. 4 |
| **Tableau 4.3** | Métriques Isolation Forest | Ch. 4 |
| **Tableau 4.4** | Endpoints FastAPI | Ch. 4 |
| **Tableau 4.5** | Snapshot PSI (export 2026-08-04) | Ch. 4 |
| **Tableau 5.1** | Plan des pages Power BI | Ch. 5 |
| **Tableau 5.2** | Tables importées dans le modèle BI | Ch. 5 |
| **Tableau 5.3** | KPIs Executive cibles (après finalisation) | Ch. 5 |
| **Tableau 5.4** | Cartographie des preuves de stack | Ch. 5 |
| **Tableau 5.5** | Grille de lecture orale pour le jury | Ch. 5 |

### Liste des acronymes

| Acronyme | Signification |
|----------|---------------|
| **API** | Application Programming Interface |
| **BI** | Business Intelligence |
| **CDD / HDD** | Cooling / Heating Degree Days |
| **CI/CD** | Continuous Integration / Continuous Deployment |
| **DAX** | Data Analysis Expressions (Power BI) |
| **GCS** | Google Cloud Storage |
| **GCP** | Google Cloud Platform |
| **IF** | Isolation Forest |
| **IoT** | Internet of Things |
| **KPI** | Key Performance Indicator |
| **MAE** | Mean Absolute Error |
| **ML** | Machine Learning |
| **MLOps** | Machine Learning Operations |
| **MQTT** | Message Queuing Telemetry Transport |
| **PSI** | Population Stability Index |
| **RAG** | Retrieval-Augmented Generation |
| **RMSE** | Root Mean Square Error |
| **SSE** | Server-Sent Events |
| **UM6P** | Université Mohammed VI Polytechnique |
| **UMI** | Université Moulay Ismail |
| **WAPE** | Weighted Absolute Percentage Error |

---

# INTRODUCTION GÉNÉRALE

Dans un monde où la transition énergétique et la transformation numérique redéfinissent les pratiques institutionnelles, la capacité à collecter, structurer, prédire et superviser efficacement la charge électrique des campus est devenue un avantage opérationnel déterminant. Les campus polytechniques font face à une complexité croissante : profils d'enseignement diurnes, laboratoires à pics irréguliers, résidences, climatisation saisonnière et densification des usages numériques.

C'est dans ce contexte que s'inscrit ce Projet de Fin d'Études, réalisé en partenariat avec l'**Université Mohammed VI Polytechnique (UM6P)** à Benguerir, dans le cadre du Master **Data Science & Artificial Intelligence** de l'**Université Moulay Ismail (UMI)** de Meknès. Le campus constitue un terrain idéal de *Smart Campus* : conditions climatiques semi-arides (≈ 32,22°N, −7,93°E), croissance des infrastructures, et besoin d'une supervision énergétique à la fois scientifique et démontrable.

Face à la fragmentation des données et à l'absence fréquente de boucle MLOps fermée, notre travail vise à concevoir et déployer **CAMPUS Ω**, une plateforme bout-en-bout — jumeau numérique, lakehouse Medallion, modèles prédictifs et d'anomalies, serving, monitoring de dérive et interfaces de supervision — permettant de surveiller et d'anticiper la charge énergétique de manière reproductible, hybride (local / cloud) et soutenable pour une démonstration jury comme pour une évolution industrielle.

Ce rapport est organisé autour des chapitres suivants :

**Chapitre 1 — Contexte général du projet.** Cadre institutionnel (UMI / UM6P), problématique métier, objectifs mesurables, contraintes et méthodologie de gestion de projet (Agile / sprints).

**Chapitre 2 — État de l'art.** Fondements théoriques : IoT / Smart Campus, architectures Medallion / Lambda / Kappa, MLOps énergétique, supervision et BI ; positionnement de CAMPUS Ω.

**Chapitre 3 — Architecture système et ingénierie des données.** Blueprint Eraser, miroir Local ↔ GCP, Medallion, streaming Kafka / EMQX, jumeau numérique, qualité des données et contrat `um6p-features-v1`.

**Chapitre 4 — MLOps et modélisation prédictive.** Comparaison de huit estimateurs, champion LightGBM (WAPE 2,066 %), Isolation Forest, registry MLflow, FastAPI, moniteur PSI, CI/CD et couche PFE Brain.

**Chapitre 5 — Business Intelligence et supervision opérationnelle.** Conception Power BI (cadre + placeholders pour finalisation), Grafana / Prometheus, Command Center / HorizonX, et grille de lecture orale pour le jury.

La **conclusion générale** synthétise les apports technique, métier et académique, les limites et les perspectives.

---

# CHAPITRE 1 — CONTEXTE GÉNÉRAL DU PROJET

## 1.1 Introduction

Ce premier chapitre pose le cadre dans lequel s'inscrit CAMPUS Ω. Nous y présentons le partenariat institutionnel UMI ↔ UM6P Benguerir, la problématique énergétique, les objectifs, les contraintes, puis la méthodologie de gestion de projet.

## 1.2 Présentation du cadre institutionnel

### 1.2.1 Université Moulay Ismail — ancrage académique

Le mémoire s'inscrit dans le Master **Data Science & Artificial Intelligence** de l'Université Moulay Ismail (Meknès). Les compétences mobilisées — modélisation ML, ingénierie de données, MLOps, valorisation décisionnelle — correspondent aux attendus de la filière et au format d'évaluation par jury (mémoire + démonstration opérationnelle).

### 1.2.2 UM6P Benguerir — terrain Smart Campus

L'**Université Mohammed VI Polytechnique** à Benguerir s'inscrit dans une dynamique de campus intelligent. Le projet y trouve son *terrain* scientifique et démonstratif. Lorsque l'accès aux compteurs physiques n'est pas encore disponible, le choix d'un **jumeau numérique** permet de valider toute la chaîne méthodologique avant branchement meters.

**Figure 1.1 — Positionnement institutionnel UMI ↔ UM6P Benguerir.**  
*Schéma conceptuel : formation académique (UMI) × terrain Smart Campus (UM6P) → plateforme CAMPUS Ω.*

### 1.2.3 Enjeux énergétiques du campus universitaire

Sans prévision horaire fiable, le gestionnaire ne dispose que d'une vision rétrospective. Sans détection d'anomalies, outages et comportements atypiques restent confondus avec la « normale ». Sans industrialisation MLOps, chaque notebook reste une preuve isolée.

## 1.3 Problématique du projet

### 1.3.1 Contexte et formulation

Trois freins récurrents :

1. **Fragmentation des données** — historique, météo, MQTT, sans contrat de features versionné.  
2. **Absence de boucle MLOps fermée** — serving, drift et promotion sous contrôle qualité.  
3. **Faible lisibilité pour le décideur** — besoin d'une couche BI / supervision unifiée.

> *Comment concevoir et déployer une plateforme bout-en-bout — ingestion, lakehouse Medallion, modèles prédictifs et d'anomalies, serving, monitoring de dérive et interfaces de supervision — permettant de surveiller et d'anticiper la charge énergétique d'un campus (UM6P Benguerir) de manière reproductible, hybride (local / cloud) et soutenable pour une démonstration jury et une évolution industrielle ?*

### 1.3.2 Objectifs du projet

**Tableau 1.1 — Objectifs mesurables de CAMPUS Ω.**

| Objectif | Description mesurable | Statut |
|----------|------------------------|--------|
| **O1 — Jumeau & qualité** | Timeline filtrée (`operational_start=2024-05-15`) + Gold `um6p-features-v1` | Atteint |
| **O2 — Prévision** | ≥ 8 modèles ; LightGBM WAPE **2,066 %** | Atteint |
| **O3 — Anomalies** | Isolation Forest servi (`POST /anomaly`) | Atteint |
| **O4 — MLOps** | MLflow, gates WAPE, PSI, CI/CD, Cloud Run | Atteint |
| **O5 — Supervision** | Grafana / CC / HorizonX ; Power BI en finalisation | Partiel (BI) |
| **O6 — Intelligence** | PFE Brain (RAG, SSE `:8091`) | Atteint (aperçu) |

### 1.3.3 Contraintes du projet

**Tableau 1.2 — Contraintes du projet.**

| Type | Contrainte | Impact |
|------|------------|--------|
| **Données** | Compteurs physiques non disponibles | Jumeau ASHRAE + météo Benguerir |
| **Temporelles** | Délai PFE / soutenance | Priorité boucle fermée démontrable |
| **Techniques** | Démo jury offline-capable | Docker locale miroir GCP |
| **Scientifiques** | Pas de labels d'anomalies terrain | IF non supervisé, contamination ≈ 1 % |
| **BI** | Dashboard Power BI en finalisation | Placeholders explicites au Ch. 5 |

### 1.3.4 Périmètre et honnêteté méthodologique

Les résultats portent sur un **jumeau numérique**, **et non sur des compteurs physiques UM6P certifiés**. Schémas, gates, registry et serving sont conçus pour un branchement ultérieur.

## 1.4 Gestion de projet

### 1.4.1 Méthodologie Agile / sprints

Conduite itérative : sprints EDA → Gold → modèles → serving → observabilité → BI ; Definition of Done (`make lint` + `make test`, CI verte, pas de secrets/binaires).

**Tableau 1.3 — Phases de réalisation.**

| Phase | Contenu | Livrables |
|-------|---------|-----------|
| **P1** | Cadrage & EDA | Notebook / Partie 1 |
| **P2** | Données Gold + contrat | `um6p-features-v1` |
| **P3** | 8 estimateurs + IF | Champion LightGBM |
| **P4** | Serving & MLOps | API `:8000`, gates |
| **P5** | Supervision ops | Grafana, CC, HorizonX |
| **P6** | BI Power BI | Cadre + *finalisation en cours* |

**Figure 1.2 — Organisation temporelle du PFE (vue Gantt synthétique).**  
*Phases P1→P6 ; la BI (P6) clôture le parcours technique.*

### 1.4.2 Traçabilité des preuves

**Tableau 1.4 — Traçabilité des affirmations quantitatives.**

| Affirmation | Source de vérité |
|-------------|------------------|
| Métriques Production | `model_metrics_summary.csv` |
| Comparaison modèles | `um6p_model_comparison.csv` + MLflow |
| Drift PSI | `drift_features.csv` / `drift_status.json` |
| Anomalies IF | `mlflow_run_metrics.csv` |
| Architecture | `docs/architecture-gcp.md` + Eraser |
| Preuves UI | `docs/report-screenshots/` |
| Gold | `um6p_gold_sample_manifest.json` (13 993 lignes) |

## 1.5 Conclusion du chapitre

Le cadre institutionnel, la problématique et les objectifs mesurables fixent l'ambition : une plateforme bout-en-bout, honnête sur le jumeau, industrialisable. Les chapitres suivants détaillent l'état de l'art puis l'implémentation.

---

# CHAPITRE 2 — ÉTAT DE L'ART

## 2.1 Introduction

Ce chapitre établit les fondements théoriques et technologiques : cycle de vie data engineering, architectures modernes, MLOps énergétique, et écosystème de supervision / BI. Il justifie le positionnement de CAMPUS Ω.

## 2.2 Data Engineering : cycle de vie et architectures

### 2.2.1 Cycle de vie de l'ingénierie des données

Le cycle classique — génération, ingestion, stockage, transformation, serving — est traversé par sécurité, gouvernance et orchestration. CAMPUS Ω matérialise ce cycle via producteurs Kafka / MQTT, object storage (MinIO / GCS), raffinement Gold, et serving FastAPI.

### 2.2.2 Architectures de données modernes

**Figure 2.1 — Architecture Medallion — flux de raffinage Bronze → Silver → Gold.**  
*Principe : immutabilité relative du Bronze ; corrections en aval.*

**Tableau 2.2 — Comparaison Medallion / Lambda / Kappa.**

| Architecture | Principe | Intérêt | Limite |
|--------------|----------|---------|--------|
| **Medallion** | Bronze / Silver / Gold | Traçabilité, maintenabilité | Nécessite discipline de contrats |
| **Lambda** | Batch + speed layer | Latence mixte | Double logique à maintenir |
| **Kappa** | Streaming unifié | Simplicité conceptuelle | Moins adapté au batch lourd PFE |

CAMPUS Ω retient **Medallion** pour la traçabilité et l'alignement avec un lakehouse (Parquet / Delta), tout en maintenant un bus streaming (Kafka / Pub/Sub) pour le temps réel.

### 2.2.3 ETL vs ELT

L'approche **ELT** (charger le brut, transformer dans le système cible) s'aligne naturellement avec Medallion : le Bronze conserve l'historique ; Silver / Gold raffinent. Sur le chemin UM6P Pipeline V2, `build_um6p_gold.py` concentre la logique critique dans un job auditable (pragmatique Windows sans cluster Spark permanent).

### 2.2.4 Gouvernance et contrats

La gouvernance opérationnelle passe par un **contrat de features versionné** (`um6p-features-v1`, 23 variables), des gates CI (WAPE, baseline PSI) et l'interdiction de mélanger les schémas `MODEL_KIND=um6p` et `MODEL_KIND=ashrae`.

## 2.3 IoT, Smart Campus et MLOps énergétique

### 2.3.1 IoT et télémétrie

MQTT (légèreté edge) et Kafka (rétention, replay) se complètent. CAMPUS Ω utilise **EMQX** (`:1883` / `:18083`) et **Kafka** (`:9092`, UI `:8080`).

### 2.3.2 MLOps pour l'énergie

Le MLOps étend le DevOps au cycle de vie des modèles (Sculley et al. ; Amershi et al.). Dans le domaine énergétique, le **WAPE** est souvent préféré au MAPE ; le **PSI** reste un standard industriel pour la dérive. CAMPUS Ω matérialise ces pratiques via MLflow, FastAPI (`/predict`, `/anomaly`, `/drift`, `/metrics`) et alertes Prometheus.

### 2.3.3 Supervision et Business Intelligence

Observabilité technique (Grafana / Prometheus) ≠ BI décisionnelle (Power BI) ≠ pilotage live (Command Center / HorizonX). Confondre ces registres produit des dashboards illisibles ou des KPI sans preuve d'infrastructure.

## 2.4 Écosystème technique et migration Local → Cloud

### 2.4.1 Vue d'ensemble des outils

| Domaine | Outils CAMPUS Ω |
|---------|-----------------|
| Streaming | Kafka, EMQX, Pub/Sub |
| Stockage | MinIO, GCS, Parquet Gold |
| ML / MLOps | LightGBM, scikit-learn IF, MLflow |
| Serving | FastAPI, Cloud Run |
| Observabilité | Prometheus, Grafana |
| BI / UX | Power BI, Command Center, HorizonX, Brain |

### 2.4.2 Phase 1 — prototype local / Phase 2 — plan GCP

**Figure 2.2 — Miroir Local ↔ GCP (même logique métier, infrastructures distinctes).**  
*Source :* `docs/architecture-gcp.md`.

**Tableau 2.3 — Justification de l'architecture hybride Local ↔ GCP.**

| Dimension | Local | GCP | Justification |
|-----------|-------|-----|---------------|
| Ingestion | Kafka + EMQX | Pub/Sub | Démo offline vs scalabilité |
| Stockage | MinIO | GCS raw + delta | Même rôle logique |
| Serving | Docker `:8000` | Cloud Run | Même image / `MODEL_KIND=um6p` |
| Tracking | MLflow `:5000` | MLflow / Vertex (cible) | Coût PFE maîtrisé |
| CI/CD | `make` / `workflow.py` | GitLab `deploy-cloud-run` | Stages validate → deploy |

## 2.5 Synthèse et positionnement

**Tableau 2.1 — Positionnement de CAMPUS Ω face aux approches concurrentes.**

| Approche | Forces | Limites | CAMPUS Ω |
|----------|--------|---------|----------|
| Notebook isolé | Rapidité scientifique | Pas de serving / drift | Dépassé (EDA conservée) |
| API seule | Inférence utilisable | Pas de lakehouse ni BI | Insuffisant |
| IoT pure | Temps réel | Faible MLOps | Complétée MLflow + gates |
| Cloud managé seul | Scalabilité | Coût / lock-in / démo fragile | Miroir hybride |
| **CAMPUS Ω** | Bout-en-bout + preuves | Jumeau ≠ meters | **Cible du PFE** |

## 2.6 Conclusion du chapitre

L'état de l'art justifie Medallion + MLOps + dualité MQTT/Kafka + séparation BI / ops. Le chapitre suivant décrit l'architecture as-built et la couche données.

---

# CHAPITRE 3 — ARCHITECTURE SYSTÈME ET INGÉNIERIE DES DONNÉES

## 3.1 Introduction

Ce chapitre constitue le premier cœur technique : architecture globale (Eraser + monorepo), Medallion, streaming, construction du jumeau, qualité et contrat de features.

## 3.2 Vue d'ensemble de l'architecture

Le blueprint exécutif est formalisé dans l'espace Eraser  
[Smart Campus Energy — Global Pipeline (CAMPUS Ω)](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy).

Six blocs : (1) Telemetry Ingestion, (2) Medallion Lakehouse, (3) MLOps & Tracking, (4) Agentic Brain, (5) Serving & Frontend, (6) GCP Cloud Plane (`europe-west1`).

**Figure 3.1 — Architecture exécutive CAMPUS Ω (blueprint Eraser).**  
*Source :* https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy · exports `assets/figures/chart_pipeline_v2_eraser*.png`.

**Tableau 3.1 — Cartographie des applications du monorepo.**

| Composant | Emplacement | Port | Rôle |
|-----------|-------------|------|------|
| ML API | `apps/ml-api/` | `:8000/docs` | Prévision, anomalies, drift |
| IoT Edge | `apps/iot-edge/` | EMQX, HorizonX `:8888` | MQTT, ENTSO-E, SSE |
| Command Center | `apps/command-center/` | `:5173` | Portail 3D + health |
| PFE Brain | `apps/brain/` | `:8091` | Assistant Graph-RAG |
| Power BI | `campus_energy_CLEAN.pbix` | Desktop | BI jury (*finalisation*) |
| Orchestration | `workflow.py`, `Makefile` | CLI | um6p, pipeline-v2, stack-up |

**Tableau 3.2 — Inventaire Docker Compose (services ML).**

| Service | Port | Rôle |
|---------|------|------|
| Kafka | 9092 | Bus streaming |
| Kafka UI | 8080 | Console topics |
| MLflow | 5000 | Tracking + registre |
| smart-eng-api | 8000 | FastAPI LightGBM + IF + drift |
| Prometheus | 9090 | Scraping `/metrics` |
| Grafana | 3000 | Dashboards campus |

## 3.3 Architecture Medallion Bronze / Silver / Gold

### 3.3.1 Bronze — données brutes

Append-only : CSV campus / météo, objets MinIO ; en GCP, `GCS_RAW_BUCKET` via `upload_to_gcs.py`.

### 3.3.2 Silver — nettoyage

Jobs Spark (`bronze_ingest.py`, `silver_transform.py`, `dq_checks.py`) ; sur Pipeline V2, logique concentrée dans `build_um6p_gold.py`.

### 3.3.3 Gold — features métier

Manifeste : **13 993** lignes Gold ; export BI de **500** dernières lignes.

**Tableau 3.3 — Familles de features Gold UM6P.**

| Famille | Colonnes | Rôle |
|---------|----------|------|
| Cible | `campus_load_kw` | Charge horaire (kW) |
| Cycliques | `hour_sin/cos`, `dow_*`, `month_*`, `doy_*` | Saisonnalité |
| Calendrier | `is_weekend`, `is_break` | Régimes académiques |
| Lags / rolling | `load_lag_*`, `rolling_mean_*`, `rolling_std_24h` | Autocorrélation |
| Météo & interactions | `temperature_c`, humidité, vent, `HDD`, `CDD`, `temp_x_*` | Climat Benguerir |

**Figure 3.2 — Stockage objet MinIO.**  
*Fichier :* `docs/report-screenshots/05-minio-console.png`

| Couche | MinIO (local) | GCS (cloud) |
|--------|---------------|-------------|
| Bronze | volumes / buckets IoT | `gs://smart-eng-raw-*/` |
| Gold | `pipeline_2_ai/artifacts/um6p/gold/…parquet` | `gs://smart-eng-delta-*/gold/…` |

## 3.4 Streaming : Kafka, MQTT EMQX et télémétrie

**Figure 3.3 — Broker MQTT EMQX.**  
*Fichier :* `docs/report-screenshots/10-emqx-dashboard.png`

**Figure 3.4 — Supervision des topics Kafka.**  
*Fichier :* `docs/report-screenshots/04-kafka-ui.png`

La boucle `TELEMETRY_LOOP_ENABLED=1` rejoue les features vers MQTT/Kafka puis `/predict/online` et `/anomaly` — source principale du PSI élevé en démo (Ch. 4).

**Figure 3.5 — Interface HorizonX (télémétrie live).**  
*Fichier :* `docs/report-screenshots/08-horizonx-dashboard.png`

## 3.5 Jumeau numérique et sources

**Tableau 3.4 — Construction du jumeau numérique.**

| Couche | Source | Rôle |
|--------|--------|------|
| Profils de charge | ASHRAE Great Energy Predictor III | Courbes réalistes |
| Calendrier | Re-datage 2024-01-01 → 2025-12-31 | Deux années civiles |
| Météo | Open-Meteo — Benguerir | Température, humidité, vent |
| Pôles | Agrégats GU / Science / Engineering | Structure spatiale logique |

Série brute : **17 544** heures (`um6p_hourly_timeline.csv`). Enrichissement ENTSO-E (indicateurs réseau) via le plan IoT.

## 3.6 Qualité des données et fenêtre opérationnelle

**Tableau 3.5 — Règles de qualité et fenêtre opérationnelle.**

| Règle | Paramètre | Effet |
|-------|-----------|-------|
| Coupure calendaire | `operational_start = "2024-05-15"` | Supprime heures antérieures |
| Seuil de charge | `min_load_kw ≈ 1.0` | Élimine lectures ~0 |
| Diagnostic outage | runs consécutifs à 0 kW | Flag QC |

| KPI | Valeur |
|-----|--------|
| Lignes RAW | 17 544 h |
| `dropped_outage_rows` | **3 383** (~19,3 %) |
| Charge moyenne post-filtre | ~223 kW |

**Tableau 3.6 — Split temporel train / test.**

| Ensemble | Période | Lignes |
|----------|---------|--------|
| Train | 2024-05-27 → 2025-09-06 | ≈ 11 194 |
| Test | 2025-09-06 → 2025-12-31 | ≈ 2 799 |

Gate CI : **WAPE test < 3 %**.

**Tableau 3.7 — Contrat `um6p-features-v1` (familles).**

| Famille | Exemples |
|---------|----------|
| Cycliques | `hour_sin/cos`, `dow_*`, `month_*`, `doy_*` |
| Calendrier | `is_weekend`, `is_break` |
| Lags / rolling | `load_lag_1h/24h/168h`, `rolling_mean_*` |
| Météo | `temperature_c`, `relative_humidity_pct`, `wind_speed` |
| Interactions | `temp_x_hour`, `temp_x_humidity`, `HDD`, `CDD` |

`MODEL_KIND=ashrae` conserve un schéma distinct — **interdiction de mélanger** avec UM6P.

## 3.7 Conclusion du chapitre

Medallion hybride, bus Kafka + EMQX, Gold contractée (≈ 14 k lignes) et garde-fous temporels conditionnent la qualité du WAPE et la pertinence du PSI du chapitre suivant.

---

# CHAPITRE 4 — MLOPS ET MODÉLISATION PRÉDICTIVE

## 4.1 Introduction et cadre expérimental

Expérience MLflow `UM6P-Campus-Energy` ; scripts `train_um6p_forecast.py`, `train_um6p_anomaly.py` ; gates `pipeline_v2/gates.py`.

Principes : même Gold / mêmes features ; split temporel unique ; métriques multiples (WAPE décide la promotion) ; artefacts versionnés.

**Figure 4.1 — Suivi d'expériences MLflow.**  
*Fichier :* `docs/report-screenshots/01-mlflow-experiments.png`

## 4.2 Prévision de charge — LightGBM champion

### 4.2.1 Protocole

Cible `campus_load_kw` ; 23 features `Um6pFeatures` ; métriques WAPE, RMSE, MAE, R².

### 4.2.2 Résultats de production

**Tableau 4.1 — KPI du modèle LightGBM campus en Production.**  
*Source :* `data/powerbi_exports/model_metrics_summary.csv` (export 2026-08-04).

| Indicateur | Valeur |
|------------|--------|
| Modèle | `um6p-lightgbm-campus` |
| Stage | Production (bundled) |
| Features | 23 |
| **WAPE** | **2,066 %** |
| **RMSE** | **6,529 kW** |
| **MAE** | **4,848 kW** |
| **R²** | **0,9603** |

### 4.2.3 Comparaison des huit modèles

**Tableau 4.2 — Comparaison des huit modèles (test temporel).**

| Rang | Modèle | WAPE (%) | RMSE | MAE | R² |
|------|--------|----------|------|-----|-----|
| 1 | **LightGBM** | **2,066** | **6,529** | **4,848** | **0,9603** |
| 2 | ExtraTrees | 2,077 | 6,623 | 4,875 | 0,9591 |
| 3 | HistGBM | 2,077 | 6,555 | 4,875 | 0,9600 |
| 4 | XGBoost | 2,130 | 6,754 | 4,999 | 0,9575 |
| 5 | RandomForest | 2,206 | 7,153 | 5,178 | 0,9523 |
| 6 | Ridge | 2,629 | 8,096 | 6,171 | 0,9390 |
| 7 | ElasticNet | 2,668 | 8,264 | 6,262 | 0,9364 |
| 8 | Baseline (lag_1h) | 3,185 | 10,653 | 7,475 | 0,8943 |

Gain LightGBM vs baseline ≈ **1,12 pt** WAPE (réduction relative ≈ **35 %**). RMSE réduit d'≈ **39 %** vs baseline.

### 4.2.4 Métrique WAPE

\[
\mathrm{WAPE} = \frac{\sum_t |y_t - \hat{y}_t|}{\sum_t |y_t|} \times 100
\]

Le dénominateur agrège la charge totale : les heures de faible charge ne gonflent pas l'erreur relative. Gate CI à **3 %** ; baseline naïve à **3,185 %**.

## 4.3 Détection d'anomalies — Isolation Forest

**Tableau 4.3 — Métriques Isolation Forest.**

| Métrique | Valeur |
|----------|--------|
| `dropped_outage_rows` | 3 383 |
| `n_anomalies` | **140** |
| `anomaly_rate` | ≈ **1,00 %** |
| `mean_load_normal` | ≈ 222,97 kW |
| `mean_load_anomaly` | ≈ 229,51 kW |

**Limite :** IF non supervisé ; contamination ≈ 1 % = hypothèse de conception, non F1 terrain. Artefacts `um6p_if_campus.pkl` / `.onnx`.

## 4.4 Registre MLflow et serving FastAPI

| Nom registre | Rôle |
|--------------|------|
| `um6p-lightgbm-campus` | Prévision Production |
| `um6p-anomaly-if` | Anomalies Production |

**Tableau 4.4 — Endpoints FastAPI.**

| Endpoint | Rôle |
|----------|------|
| `GET /health?validate=true` | Santé + prédiction témoin |
| `GET /model-info` | Modèle actif |
| `POST /predict` · `/predict/batch` | Prévision |
| `POST /predict/online` | Chemin Pipeline V2 |
| `POST /anomaly` | Isolation Forest |
| `GET /drift` | PSI vs baseline |
| `GET /metrics` | Prometheus |
| `POST /reload-model` | Rechargement à chaud |

**Figure 4.2 — API de serving ML (Swagger).**  
*Fichier :* `docs/report-screenshots/06-ml-api-swagger.png`

## 4.5 Monitoring de dérive (PSI)

| PSI | Interprétation |
|-----|----------------|
| < 0,10 | Pas de dérive significative |
| 0,10 – 0,25 | Dérive modérée |
| > 0,25 | Dérive significative |

Features : `temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h`. Fenêtre : **500** samples.

**Tableau 4.5 — Snapshot PSI (export 2026-08-04).**

| Feature / agrégat | PSI | Statut |
|-------------------|-----|--------|
| **Global `max_psi`** | **6,9696** | **significant** |
| `rolling_mean_24h` | 6,9696 | significant |
| `load_lag_1h` | 2,8583 | significant |
| `temperature_c` | 1,7219 | significant |
| `relative_humidity_pct` | 0,2626 | significant |

**Interprétation :** PSI max ≈ 7 en démo = le replay IoT diverge de la baseline — le moniteur fonctionne. Avant meters réels, re-baseliner.

Pipeline V2 : Gold → train → IF → baseline PSI → gates.

## 4.6 CI/CD et PFE Brain

```
validate (lint) → test (pytest) → train (manuel) → build → deploy (Cloud Run)
```

**Figure 4.3 — Tableau de bord Brain.**  
*Fichier :* `docs/report-screenshots/07-brain-dashboard.png`

## 4.7 Conclusion du chapitre

Chaîne complète : 8 modèles → LightGBM (WAPE **2,066 %**) → IF (**140** anomalies) → MLflow → FastAPI → PSI actionnable. La boucle fermée est architecturée ; l'automatisation calendaire reste une perspective.

---

# CHAPITRE 5 — BUSINESS INTELLIGENCE ET SUPERVISION OPÉRATIONNELLE

> **Positionnement pédagogique.** La BI et la supervision constituent le **dernier chapitre technique** : elles consomment les artefacts des chapitres 1 à 4.  
> **Statut Power BI.** Le dashboard n'est **pas encore finalisé**. Ce chapitre pose le **cadre** (objectifs, modèle de données, KPIs, plan de pages) et réserve explicitement de l'espace pour les captures — *nkhliw liha blassa*.

## 5.1 Objectifs de la couche supervision

En **5 à 8 minutes** de démonstration jury :

1. lire les KPI de production (WAPE, RMSE, R², charge, anomalies, PSI) ;  
2. situer le champion parmi les huit modèles ;  
3. expliquer un statut de drift ;  
4. prouver que la stack IoT / API / observabilité est *vivante*.

Power BI → récit décideur ; Grafana / Command Center → ops. La coexistence n'est pas redondante.

## 5.2 Dashboard Power BI — cadre de conception

### 5.2.1 Plan des pages

**Tableau 5.1 — Plan des pages Power BI (cible).**  
*Sources :* `docs/powerbi-dashboard-plan.md`, `campus_energy_CLEAN.pbix`.

| Page | Contenu cible | Statut |
|------|---------------|--------|
| **Executive** | Bandeau KPI + courbe de charge Gold | *À finaliser / capturer* |
| **MLOps** | Comparaison modèles, runs MLflow | *À finaliser / capturer* |
| **Drift** | PSI global et par feature | *À finaliser / capturer* |
| **IoT** | Métriques Prometheus / télémétrie | *À finaliser / capturer* |

Exports : `python scripts/export_powerbi_data.py` → `data/powerbi_exports/`.

### 5.2.2 Tables importées

**Tableau 5.2 — Tables importées dans le modèle Power BI.**

| Fichier | Rôle |
|---------|------|
| `model_metrics_summary.csv` | KPI production |
| `um6p_model_comparison.csv` | 8 modèles |
| `mlflow_experiments.csv` / `mlflow_runs.csv` / `mlflow_run_metrics.csv` | Tracking |
| `drift_features.csv` | PSI |
| `um6p_gold_sample.csv` | Série charge (500 points) |
| `api_prometheus_metrics.csv` | Observabilité API |

### 5.2.3 Mesures DAX (cadre)

Mesures cibles (`docs/powerbi-kpi-measures.dax`) : `WAPE Production`, `RMSE Production`, `R2 Production`, `Charge Actuelle kW`, `Anomalies Count`, `PSI Max Global`.

Guide SAFE : ouvrir **`campus_energy_CLEAN.pbix`** ; éviter les `.pbix` reconditionnés qui cassent la signature Desktop.

### 5.2.4 KPIs cibles (après finalisation)

**Tableau 5.3 — KPIs Executive cibles (valeurs de référence exports / captures).**

| KPI | Valeur de référence |
|-----|---------------------|
| WAPE | ≈ 2,07 % |
| RMSE | ≈ 6,53 |
| R² | ≈ 0,96 |
| Charge | ≈ 211 kW |
| Anomalies | 140 |
| PSI max | ≈ 6,97 |

### 5.2.5 Espace réservé — figures Power BI

> **Note rédacteur.** Les blocs ci-dessous sont des **placeholders** volontaires. Après finalisation du dashboard, remplacer chaque bloc par la capture PNG correspondante et retirer la mention « À compléter ».

---

**Figure 5.1 — Dashboard Power BI — vue Executive (KPIs campus UM6P Benguerir).**

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│   [PLACEHOLDER FIGURE — Power BI Executive —                            │
│    docs/report-screenshots/12-powerbi-executive.png]                    │
│                                                                         │
│   À compléter après finalisation du dashboard Power BI                  │
│   (page Executive : bandeau KPI WAPE / RMSE / R² / Charge /             │
│    Anomalies / PSI + courbe campus_load_kw).                            │
│                                                                         │
│   Espace réservé ~ demi-page portrait.                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

**Figure 5.2 — Dashboard Power BI — onglet MLOps.**

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│   [PLACEHOLDER FIGURE — Power BI MLOps —                                │
│    docs/report-screenshots/13-powerbi-mlops.png]                        │
│                                                                         │
│   À compléter après finalisation du dashboard Power BI                  │
│   (page MLOps : comparaison des 8 modèles, runs MLflow).                │
│                                                                         │
│   Espace réservé ~ demi-page portrait.                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

**Figure 5.3 — Dashboard Power BI — onglet Drift.**

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│   [PLACEHOLDER FIGURE — Power BI Drift —                                │
│    docs/report-screenshots/14-powerbi-drift.png]                        │
│                                                                         │
│   À compléter après finalisation du dashboard Power BI                  │
│   (page Drift : PSI global et par feature, statut significant).         │
│                                                                         │
│   Espace réservé ~ demi-page portrait.                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

**Figure 5.4 — Dashboard Power BI — onglet IoT.**

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                         │
│   [PLACEHOLDER FIGURE — Power BI IoT —                                  │
│    docs/report-screenshots/15-powerbi-iot.png]                          │
│                                                                         │
│   À compléter après finalisation du dashboard Power BI                  │
│   (page IoT : métriques Prometheus / télémétrie API).                   │
│                                                                         │
│   Espace réservé ~ demi-page portrait.                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

### 5.2.6 Workflow de refresh (après finalisation)

1. `make stack-up` ou `scripts/start_demo.ps1`  
2. `python scripts/export_powerbi_data.py`  
3. Vérifier `export_manifest.json`  
4. Ouvrir `campus_energy_CLEAN.pbix` → **Actualiser**  
5. Capturer Executive / MLOps / Drift / IoT → remplacer les placeholders ci-dessus  

## 5.3 Observabilité Grafana / Prometheus

**Figure 5.5 — Interface Grafana.**  
*Fichier :* `docs/report-screenshots/02-grafana-login.png`

**Figure 5.6 — État des cibles Prometheus.**  
*Fichier :* `docs/report-screenshots/03-prometheus-targets.png`

**Figure 5.7 — Dashboard Grafana campus énergie.**  
*Fichier :* `docs/report-screenshots/11-grafana-campus-dashboard.png`

## 5.4 Command Center et HorizonX

**Figure 5.8 — Command Center — vue opérationnelle campus.**  
*Fichier :* `docs/report-screenshots/09-command-center.png`

HorizonX (Fig. 3.5) alimente le portail en SSE live.

## 5.5 Cartographie des preuves et grille jury

**Tableau 5.4 — Cartographie des preuves de stack.**

| Service | URL locale | Preuve |
|---------|------------|--------|
| FastAPI Swagger | http://localhost:8000/docs | Fig. 4.2 |
| MLflow | http://localhost:5000 | Fig. 4.1 |
| Grafana | http://localhost:3000 | Fig. 5.5, 5.7 |
| Prometheus | http://localhost:9090 | Fig. 5.6 |
| Kafka UI | http://localhost:8080 | Fig. 3.4 |
| MinIO | http://localhost:9001 | Fig. 3.2 |
| EMQX | http://localhost:18083 | Fig. 3.3 |
| HorizonX | http://localhost:8888/dashboard.html | Fig. 3.5 |
| Command Center | http://localhost:5173/command-center | Fig. 5.8 |
| Brain | http://localhost:8091 | Fig. 4.3 |
| Power BI Desktop | `campus_energy_CLEAN.pbix` | Fig. 5.1–5.4 *(placeholders)* |

**Tableau 5.5 — Grille de lecture orale pour le jury.**

| Question | Réponse ancrée |
|----------|----------------|
| Le modèle est-il bon ? | WAPE 2,066 % < gate 3 % ; R² 0,96 |
| Pourquoi LightGBM ? | Meilleur WAPE parmi 8 ; packaging prod |
| Anomalies fiables ? | IF unsupervised, 140 ≈ 1 % ; pas de F1 terrain |
| Pourquoi PSI ≈ 7 ? | Replay IoT ≠ baseline ; moniteur OK |
| Où est le cloud ? | Même image → Cloud Run `europe-west1` |
| Où est la BI ? | Cadre Ch. 5 ; captures à finaliser |

## 5.6 Conclusion du chapitre

La couche BI / supervision transforme les artefacts MLOps en récit décisionnel. Power BI porte le storytelling jury (**espace réservé** tant que le dashboard n'est pas finalisé) ; Grafana / Prometheus et Command Center prouvent l'ops live.

---

# CONCLUSION GÉNÉRALE ET PERSPECTIVES

## Bilan

Ce PFE a conçu et démontré **CAMPUS Ω**, plateforme hybride de supervision énergétique Smart Campus pour l'UM6P Benguerir. Contributions :

1. **Architecture bout-en-bout documentée** (Eraser + `architecture-gcp.md`).  
2. **Champion de prévision reproductible** — LightGBM, WAPE **2,066 %**, R² **0,9603**.  
3. **Détection d'anomalies opérationnelle** — Isolation Forest, **140** événements.  
4. **Moniteur PSI** instrumenté, avec interprétation honnête des PSI élevés en replay.  
5. **Supervision multi-facettes** — Grafana, Command Center, HorizonX ; **cadre Power BI** prêt à accueillir les captures finales.

## Apports

| Niveau | Apport |
|--------|--------|
| **Technique** | Boucle Medallion → ML → serving → drift → supervision |
| **Métier** | Socle de jumeau numérique prêt pour meters UM6P |
| **Académique** | Articulation DS / MLOps / BI dans un mémoire démontrable |

## Perspectives

| Horizon | Piste |
|---------|-------|
| Court terme | Finaliser canvases Power BI (Executive / MLOps / Drift / IoT) ; ré-entraînement planifié GitLab |
| Moyen terme | Branchement meters UM6P ; Feast / Gold Spark ; calibration IF sur labels |
| Long terme | **Optimisation RL** HVAC / délestage ; estimation économies (MAD / kWh) ; jumeau 3D enrichi |

## Limites consolidées

1. **Jumeau ≠ audit** sur compteurs UM6P / ONEE.  
2. **IF non supervisé** : pas de F1 terrain.  
3. **Feast / Spark continu** : vision Eraser ; Production lit Gold parquet locale.  
4. **Power BI** : cadre complet, **visualisations à finaliser** (placeholders Ch. 5).  
5. **PSI élevé en démo** : signal attendu du replay.

## Ouverture

CAMPUS Ω montre qu'un PFE Data Science & AI doit dépasser le score offline : la valeur se joue dans la **fermeture de la boucle** données → modèles → serving → monitoring → décision.

---

# BIBLIOGRAPHIE / WEBOGRAPHIE

[1] Zaharia, M., et al. (2010). Spark: Cluster Computing with Working Sets. *HotCloud*.  

[2] Kreps, J., Narkhede, N., & Rao, J. (2011). Kafka: A Distributed Messaging System for Log Processing. *NetDB*.  

[3] Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD*.  

[4] Ke, G., et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *NeurIPS*.  

[5] Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation Forest. *ICDM*.  

[6] Sculley, D., et al. (2015). Hidden Technical Debt in Machine Learning Systems. *NeurIPS*.  

[7] Amershi, S., et al. (2019). Software Engineering for Machine Learning: A Case Study. *ICSE-SEIP*.  

[8] Databricks. (n.d.). *Medallion Architecture*. Documentation Delta Lake / Lakehouse.  

[9] MLflow Project. (n.d.). *MLflow Tracking & Model Registry*. https://mlflow.org/  

[10] FastAPI. (n.d.). Documentation officielle. https://fastapi.tiangolo.com/  

[11] Prometheus Authors. (n.d.). *Prometheus Monitoring System*. https://prometheus.io/  

[12] Grafana Labs. (n.d.). Documentation Grafana. https://grafana.com/docs/  

[13] EMQX. (n.d.). MQTT Broker Documentation. https://www.emqx.io/  

[14] Google Cloud. (n.d.). Cloud Run / Pub/Sub / Cloud Storage. https://cloud.google.com/  

[15] ENTSO-E. (n.d.). Transparency Platform / API. https://transparency.entsoe.eu/  

[16] Microsoft. (n.d.). Power BI Desktop documentation. https://learn.microsoft.com/power-bi/  

[17] ER-RAHOUTI, A. (2025–2026). *CAMPUS Ω — artefacts projet* : `docs/architecture-gcp.md`, `docs/powerbi-dashboard-plan.md`, `docs/PARTIE_1_DATASCIENCE.md`, `docs/PARTIE_2_MLOPS_ENGINEERING.md`, `apps/ml-api/CONTRIBUTING.md`, exports `data/powerbi_exports/`.  

[18] ER-RAHOUTI, A. (2026). Blueprint Eraser : *Smart Campus Energy — Global Pipeline (CAMPUS Ω)*. https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy  

[19] Université Mohammed VI Polytechnique. (n.d.). Présentation institutionnelle du campus de Benguerir.  

[20] ASHRAE / Kaggle. (2019). *ASHRAE Great Energy Predictor III*.  

[21] Open-Meteo. (n.d.). Historical Weather API. https://open-meteo.com/  

[22] LangChain / LangGraph. (n.d.). Documentation agents.  

[23] Qdrant. (n.d.). Vector database documentation. https://qdrant.tech/  

[24] NVIDIA. (n.d.). NIM — serving LLM.  

[25] Scikit-learn developers. (n.d.). IsolationForest API reference.  

[26] Pratiques industrielles sur le Population Stability Index (PSI) en monitoring de modèles.  

[27] Google. (n.d.). *Site Reliability Engineering* — principes d'observabilité.

---

# ANNEXES

## Annexe A — Inventaire des figures

Voir `docs/rapport-pfe-figures.md`.

## Annexe B — Variables d'environnement clés

| Variable | Usage |
|----------|--------|
| `MODEL_KIND=um6p` | Schéma campus LightGBM + IF + PSI |
| `MLFLOW_TRACKING_URI` | Tracking (local `:5000`) |
| `GCS_RAW_BUCKET` / `GCS_DELTA_BUCKET` | Medallion GCP |
| `GCP_PROJECT_ID` / `GCP_REGION` | `pfe-smart-eng-achraf`, `europe-west1` |
| `TELEMETRY_LOOP_ENABLED` | Replay démo → `/predict/online` |
| `CLOUD_PROVIDER=gcp` | Scripts cloud |
| `UM6P_DRIFT_BASELINE_PATH` | Baseline PSI |

## Annexe C — Commandes de reproduction

```bash
cd apps/ml-api
make train-um6p
make test-um6p
make register-um6p
make stack-up
python workflow.py --step pipeline-v2
```

```powershell
python scripts/export_powerbi_data.py
powershell -File scripts/start_demo.ps1
```

## Annexe D — Phrase d'honnêteté (soutenance)

> Les résultats portent sur un **jumeau numérique** (timeline campus + météo Benguerir), **pas sur des compteurs réels UM6P**. La méthode et le pipeline MLOps sont prêts pour un branchement ultérieur aux meters campus.

## Annexe E — Glossaire

| Terme | Définition courte |
|-------|-------------------|
| **WAPE** | Erreur absolue pondérée (%) — métrique de promotion |
| **PSI** | Population Stability Index — dérive de distribution |
| **Medallion** | Architecture Bronze / Silver / Gold |
| **Gold** | Couche features métier prêtes pour le ML |
| **Jumeau numérique** | Timeline synthétique réaliste (ASHRAE + météo) |
| **IF** | Isolation Forest — anomalies non supervisées |
| **Pipeline V2** | Gold → train → IF → baseline PSI → gates |

## Annexe F — Export Word / PDF

1. Source canonique : `docs/rapport-pfe-campus-omega.md`  
2. Exports générés : `docs/rapport-pfe-campus-omega-PRO.docx` et `.pdf`  
3. Après finalisation Power BI : remplacer les placeholders Fig. 5.1–5.4 par les PNG, puis régénérer.

---

*Fin du mémoire — CAMPUS Ω · ER-RAHOUTI Achraf · Master Data Science & AI · UMI / UM6P Benguerir · 2025–2026*
'''


FIG_CONTENT = r'''# Liste des figures et tableaux — Rapport PFE CAMPUS Ω

Companion de [`rapport-pfe-campus-omega.md`](./rapport-pfe-campus-omega.md) (version mémoire PRO, structure type jury).  
Captures stack : `docs/report-screenshots/` sauf mention contraire.

## Figures

| N° | Légende (FR) | Fichier / source | Chapitre | Statut |
|----|--------------|------------------|----------|--------|
| **1.1** | Positionnement institutionnel UMI ↔ UM6P | Schéma conceptuel (à dessiner / Eraser) | Ch. 1 | Optionnel |
| **1.2** | Organisation temporelle du PFE (Gantt) | Schéma phases P1–P6 | Ch. 1 | Optionnel |
| **2.1** | Architecture Medallion Bronze → Gold | Schéma / Eraser | Ch. 2 | OK (schéma) |
| **2.2** | Miroir Local ↔ GCP | `docs/architecture-gcp.md` + Mermaid | Ch. 2 | OK |
| **3.1** | Architecture exécutive CAMPUS Ω | [Eraser](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy) · `assets/figures/chart_pipeline_v2_eraser*.png` | Ch. 3 | OK |
| **3.2** | Stockage objet MinIO | `05-minio-console.png` | Ch. 3 | OK |
| **3.3** | Broker MQTT EMQX | `10-emqx-dashboard.png` | Ch. 3 | OK |
| **3.4** | Topics Kafka | `04-kafka-ui.png` | Ch. 3 | OK |
| **3.5** | HorizonX télémétrie live | `08-horizonx-dashboard.png` | Ch. 3 | OK |
| **4.1** | Expériences MLflow | `01-mlflow-experiments.png` | Ch. 4 | OK |
| **4.2** | API Swagger | `06-ml-api-swagger.png` | Ch. 4 | OK |
| **4.3** | Brain dashboard | `07-brain-dashboard.png` | Ch. 4 | OK |
| **5.1** | Power BI — Executive | `12-powerbi-executive.png` | Ch. 5 | **PLACEHOLDER** |
| **5.2** | Power BI — MLOps | `13-powerbi-mlops.png` | Ch. 5 | **PLACEHOLDER** |
| **5.3** | Power BI — Drift | `14-powerbi-drift.png` | Ch. 5 | **PLACEHOLDER** |
| **5.4** | Power BI — IoT | `15-powerbi-iot.png` | Ch. 5 | **PLACEHOLDER** |
| **5.5** | Grafana login | `02-grafana-login.png` | Ch. 5 | OK |
| **5.6** | Prometheus targets | `03-prometheus-targets.png` | Ch. 5 | OK |
| **5.7** | Grafana campus | `11-grafana-campus-dashboard.png` | Ch. 5 | OK |
| **5.8** | Command Center | `09-command-center.png` | Ch. 5 | OK |

## Placeholders Power BI (à compléter)

Le dashboard Power BI n'est **pas encore finalisé**. Dans le mémoire, les figures 5.1–5.4 sont marquées ainsi :

```
[PLACEHOLDER FIGURE — Power BI Executive — docs/report-screenshots/12-powerbi-executive.png]
[PLACEHOLDER FIGURE — Power BI MLOps — docs/report-screenshots/13-powerbi-mlops.png]
[PLACEHOLDER FIGURE — Power BI Drift — docs/report-screenshots/14-powerbi-drift.png]
[PLACEHOLDER FIGURE — Power BI IoT — docs/report-screenshots/15-powerbi-iot.png]
```

Chaque placeholder réserve ~demi-page pour la capture finale. Ne pas présenter les PNG actuels comme dashboard « terminé » si le canevas est encore partiel.

### Checklist après finalisation Desktop

1. Ouvrir **uniquement** `campus_energy_CLEAN.pbix` (layout Desktop, pas Mobile).  
2. Actualiser les données (`scripts/export_powerbi_data.py` puis Refresh).  
3. Capturer Executive / MLOps / Drift / IoT → écraser `12`–`15`.  
4. Retirer les blocs PLACEHOLDER du `.md` et régénérer DOCX/PDF.  

## Tableaux numérotés

Voir la liste dans `rapport-pfe-campus-omega.md` (Tableaux 1.1–5.5).

## KPIs de référence (exports 2026-08-04 / captures 2026-08-05)

WAPE ≈ 2,07 % · RMSE ≈ 6,53 · R² ≈ 0,96 · Charge ≈ 211 kW · Anomalies = 140 · PSI max ≈ 6,97.

## Note

Sur `campus_energy_CLEAN.pbix`, la page Executive porte les visuals KPI lorsque le canevas est peuplé ; les onglets MLOps / Drift / IoT structurent le rapport (modèle chargé) et peuvent avoir un canevas encore partiel — d'où les **placeholders** du chapitre 5.
'''


def write_md() -> None:
    OUT_MD.write_text(md(), encoding="utf-8")
    FIG_MD.write_text(FIG_CONTENT, encoding="utf-8")
    words = len(md().split())
    print(f"Wrote {OUT_MD} ({OUT_MD.stat().st_size} bytes, ~{words} words)")
    print(f"Wrote {FIG_MD}")


def export_docx() -> None:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)

    lines = md().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        raw = line.rstrip()

        # Skip HTML centering wrappers
        if raw.startswith("<div") or raw.startswith("</div>") or raw == "<br/>":
            i += 1
            continue

        if raw.startswith("# "):
            p = doc.add_heading(raw[2:].strip(), level=0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif raw.startswith("## "):
            doc.add_heading(raw[3:].strip(), level=1)
        elif raw.startswith("### "):
            doc.add_heading(raw[4:].strip(), level=2)
        elif raw.startswith("#### "):
            doc.add_heading(raw[5:].strip(), level=3)
        elif raw.startswith("```"):
            # code / placeholder block
            i += 1
            buf = []
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            p = doc.add_paragraph("\n".join(buf))
            for run in p.runs:
                run.font.name = "Consolas"
                run.font.size = Pt(9)
            if "PLACEHOLDER" in "\n".join(buf):
                # visual spacer
                for _ in range(3):
                    doc.add_paragraph("")
        elif raw.startswith("|") and "|" in raw[1:]:
            # collect table
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                # skip separator
                if not all(set(c) <= set("-: ") for c in row):
                    rows.append(row)
                i += 1
            i -= 1
            if rows:
                table = doc.add_table(rows=len(rows), cols=len(rows[0]))
                table.style = "Table Grid"
                for r_idx, row in enumerate(rows):
                    for c_idx, cell in enumerate(row):
                        if c_idx < len(table.rows[r_idx].cells):
                            table.rows[r_idx].cells[c_idx].text = cell.replace("**", "")
                doc.add_paragraph("")
        elif raw.startswith("> "):
            p = doc.add_paragraph(raw[2:].replace("**", ""))
            p.runs[0].italic = True if p.runs else None
        elif raw.startswith("---"):
            doc.add_paragraph("—" * 20)
        elif raw.strip() == "":
            pass
        else:
            # strip markdown bold/italic lightly
            text = raw.replace("**", "").replace("*", "").replace("`", "")
            if text.startswith("**Figure") or text.startswith("Figure"):
                p = doc.add_paragraph(text)
                for run in p.runs:
                    run.italic = True
                    run.font.size = Pt(10)
            else:
                doc.add_paragraph(text)
        i += 1

    doc.save(OUT_DOCX)
    print(f"Wrote {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


def export_pdf() -> None:
    """Generate a readable PDF via fpdf2 with Arial Unicode."""
    try:
        from fpdf import FPDF
    except ImportError:
        print("fpdf not available — skip PDF")
        return

    class PDF(FPDF):
        def footer(self):
            self.set_y(-15)
            self.set_font("Body", "I", 8)
            self.set_x(self.l_margin)
            self.cell(
                self.epw,
                10,
                f"CAMPUS Omega | ER-RAHOUTI Achraf | {self.page_no()}",
                align="C",
            )

    pdf = PDF(format="A4")
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    arial = Path(r"C:\Windows\Fonts\arial.ttf")
    arialbd = Path(r"C:\Windows\Fonts\arialbd.ttf")
    ariali = Path(r"C:\Windows\Fonts\ariali.ttf")
    if not arial.exists():
        print("Arial not found — skip PDF")
        return
    pdf.add_font("Body", "", str(arial))
    pdf.add_font("Body", "B", str(arialbd if arialbd.exists() else arial))
    pdf.add_font("Body", "I", str(ariali if ariali.exists() else arial))

    def set_font(style="", size=11):
        pdf.set_font("Body", style, size)

    def safe(t: str) -> str:
        repl = {
            "\u2019": "'",
            "\u2018": "'",
            "\u201c": '"',
            "\u201d": '"',
            "\u2013": "-",
            "\u2014": "-",
            "\u2026": "...",
            "\u00a0": " ",
            "Ω": "Omega",
            "≈": "~",
            "→": "->",
            "×": "x",
            "·": " - ",
            "≥": ">=",
            "≪": "<<",
            "≠": "!=",
        }
        for a, b in repl.items():
            t = t.replace(a, b)
        return t

    def write_line(text: str, size=10, style="", h=5):
        set_font(style, size)
        # Reset X to left margin — prevents epw=0 after custom set_xy
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, h, safe(text))

    write_line("MEMOIRE DE PFE — CAMPUS Omega", size=16, style="B", h=8)
    write_line("ER-RAHOUTI Achraf | UMI / UM6P Benguerir | 2025-2026", size=11, h=6)
    pdf.ln(4)

    in_code = False
    for line in md().splitlines():
        raw = line.rstrip()
        if raw.startswith("```"):
            in_code = not in_code
            if in_code:
                pdf.ln(2)
            else:
                pdf.ln(2)
            continue
        if in_code:
            if "PLACEHOLDER FIGURE" in raw or raw.strip().startswith("[PLACEHOLDER"):
                y = pdf.get_y()
                if y > 230:
                    pdf.add_page()
                    y = pdf.get_y()
                pdf.set_draw_color(100, 100, 100)
                pdf.set_fill_color(245, 245, 245)
                pdf.rect(pdf.l_margin, y, pdf.epw, 40, style="DF")
                pdf.set_xy(pdf.l_margin + 3, y + 10)
                set_font("I", 9)
                pdf.multi_cell(pdf.epw - 6, 5, safe(raw.strip("[]| ")), align="C")
                pdf.set_y(y + 42)
            else:
                write_line(raw, size=8, h=4)
            continue
        if raw.startswith("<") or raw == "---":
            continue
        text = raw.replace("**", "").replace("`", "")
        # keep single * for italics lightly stripped
        if text.startswith("*") and text.endswith("*") and not text.startswith("**"):
            text = text.strip("*")
        text = text.replace("*", "")
        if not text.strip():
            pdf.ln(2)
            continue
        if text.startswith("# "):
            pdf.add_page()
            write_line(text[2:], size=14, style="B", h=8)
        elif text.startswith("## "):
            pdf.ln(2)
            write_line(text[3:], size=12, style="B", h=7)
        elif text.startswith("### "):
            write_line(text[4:], size=11, style="B", h=6)
        elif text.startswith("#### "):
            write_line(text[5:], size=10, style="B", h=5)
        elif text.startswith("|"):
            cells = [c.strip() for c in text.strip("|").split("|")]
            if cells and not all(set(c) <= set("-: ") for c in cells):
                write_line(" | ".join(cells), size=7, h=3.5)
        elif text.startswith("> "):
            write_line(text[2:], size=9, style="I", h=5)
        else:
            write_line(text, size=10, h=5)

    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT_PDF))
    OUT_PDF_ALT.parent.mkdir(parents=True, exist_ok=True)
    # re-save copy
    import shutil

    shutil.copy2(OUT_PDF, OUT_PDF_ALT)
    print(f"Wrote {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")
    print(f"Wrote {OUT_PDF_ALT} ({OUT_PDF_ALT.stat().st_size} bytes)")


if __name__ == "__main__":
    write_md()
    export_docx()
    export_pdf()
    words = len(md().split())
    print("WORD_COUNT", words)
