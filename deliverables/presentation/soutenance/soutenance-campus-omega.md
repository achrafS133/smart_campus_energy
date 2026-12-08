---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section { background: #F8F9FA; color: #2C3E50; font-family: 'Segoe UI', sans-serif; }
  h1, h2 { color: #1F3A52; }
  h2 { border-left: 5px solid #E04E26; padding-left: 0.4em; }
  strong { color: #D9532F; }
  footer { color: #5a6c7d; font-size: 0.65em; }
header: 'CAMPUS Ω — UMI | UM6P'
footer: 'CAMPUS Ω — Jumeau numérique UM6P · UMI | UM6P'
---

<!-- _class: lead -->
<!-- _paginate: false -->

# SOUTENANCE · PROJET DE FIN D'ÉTUDES

# CAMPUS Ω

Jumeau numérique énergétique du campus UM6P Benguerir

**Focus · Partie 1 / 2**

**Achraf ER-RAHOUTI**  
Encadré par Pr. Ali Oubelkacem (UMI) · Pr. Khalid Baba (UM6P)  
2025–2026

---

## Sommaire

- **01** Contexte & problématique
- **P1** Data Science — EDA, outage, modélisation, Isolation Forest
- **P2** MLOps — Medallion, Kafka, MLflow, FastAPI, observabilité
- **03** Dashboards — Grafana, Power BI, Command Center, Brain RAG
- **04** Démo live & conclusion

---

## Contexte

Les bâtiments ≈ **40 %** de l''énergie mondiale.

Jumeau numérique : campus UM6P + **ASHRAE** + **Open-Meteo**.

| Métrique | Valeur |
|----------|--------|
| Relevés | 385 968 |
| Outage filtré | 3 383 h |
| WAPE champion | 2,07 % |
| Modèles | 8 |

---

## Objectifs

- **Précision** : MAPE / WAPE compétitif
- **Latence** : inférence API rapide
- **Dataset** : fenêtre post-outage (≥ mai 2024)
- **10 algorithmes** · **Docker 7 services**

**Contributions** : features serving, gestion outage, MLflow + CI, dashboards, Brain RAG

---

## Partie 1 — EDA

![w:45%](../../assets/figures/um6p_notebook/01_distributions.png)
![w:45%](../../assets/figures/um6p_notebook/02_profils_temporels.png)

![w:45%](../../assets/figures/um6p_notebook/03_poles_meteo.png)
![w:45%](../../assets/figures/um6p_notebook/04_correlations_zeros.png)

---

## Outage & impact

Jan–Mai 2024 exclu · `operational_start=2024-05-15`

**IF moyenne : 6 → 230 kW** (avant / après correction)

![w:30%](../../assets/figures/um6p_notebook/05_outage_monthly.png)
![w:30%](../../assets/figures/um6p_notebook/06_if_before.png)
![w:30%](../../assets/figures/um6p_notebook/07_if_after.png)

---

## Modélisation

Features : lags, calendrier, météo · **split temporel**

| Modèle | WAPE |
|--------|------|
| **LightGBM** | **2,066 %** |
| ExtraTrees | 2,077 % |
| HistGBM | 2,077 % |
| XGBoost | 2,130 % |
| RandomForest | 2,206 % |
| Ridge | 2,629 % |
| ElasticNet | 2,668 % |
| Baseline | 3,185 % |

---

## Isolation Forest — anomalies

~**140 anomalies** · disclaimer jumeau numérique (validation exploitation UM6P)

![w:70%](../../assets/figures/um6p_notebook/13_isolation_forest.png)

---

## Partie 2 — MLOps

**Bronze** → Kafka · **Silver** → features · **Gold** → MLflow + FastAPI

Stack : Kafka, MLflow, FastAPI, Docker, GCP, Grafana, Prometheus, Redis/Feast

![w:85%](../../assets/figures/chart_pipeline_v2_eraser_hd.png)

---

## Dashboards

Grafana · Power BI · Command Center · Brain RAG

![w:48%](../../assets/screenshots/command_center_executive_dashboard_v2_2026-08-02.png)
![w:48%](../../assets/screenshots/brain_chat_v2_2026-08-02.png)

---

## Démo & conclusion

| Service | URL |
|---------|-----|
| FastAPI | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |
| Grafana | http://localhost:3000 |
| Command Center | http://localhost:5173 |
| Cloud Run | https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs |

**Perspectives** : drift, Feast online, alerting · **MERCI**
