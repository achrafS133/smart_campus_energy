# CAMPUS Ω — Outline des slides jury

**Fichier principal :** `Presentation_PFE_Energie_ACHRAF_ERRAHOUTI.pptx`  
**Fichier simple :** `Presentation_PFE_Energie_ACHRAF_ERRAHOUTI_SIMPLE.pptx`  
**Slides :** 32 (ultra-minimal v8 — style Ayoub + Brain RAG + Perspectives) · **Thème :** UMI/Canva (navy `#003366`, blanc, footer barre, serif titres)  
**Réf. style :** `présentation_pfe.pptx.pdf` (Ayoub BAKKOURI — pills navy, titres `1-1-`, `4-1-`, figures pleine page)  
**Durée cible :** 15 min exposé + 5 min démo + 10 min Q&R  
**Rebuild :** `python deliverables/presentation/build_jury_minimal.py`  
**Alias :** `python deliverables/presentation/build_jury_simple.py`

---

## ULTRA-MINIMAL (v7 — style Ayoub BAKKOURI)

> **Principe :** zéro bullet, zéro paragraphe sur slide. Titres + **une** figure hero pleine page.  
> L'étudiant parle à l'oral ; les **notes orateur** (PowerPoint → Notes) contiennent les hints.

| Règle | Détail |
|-------|--------|
| Contenu visible | Titre (+ sous-titre `1-1-` / `4-1-` optionnel) + 1 figure OU hero WAPE |
| Interdits | KPI boxes, bullet lists, légendes texte, paragraphes |
| Séparateurs | Pill navy centré (style Canva Ayoub) |
| Tools grid | **4×4 cartes** bordure grise · logos dimensionnés · pas de chevauchement |
| Dashboards | `latex_report/dashboards.pdf` → 4 pages PNG pro |
| Pipelines | Global ch.3 + Phase 1 local + Phase 2 GCP (comme Ayoub 4-1 / 4-2) |

### Plan des 32 slides (MINIMAL v8)

| # | Type | Titre visible | Figure | Notes |
|---|------|---------------|--------|-------|
| 1 | Titre | Achraf ER-RAHOUTI · jury | — | — |
| 2 | Plan | 6 pills | — | — |
| 3 | Section | Contexte général | — | — |
| 4 | Contenu | 1-1- UM6P | Cadre organisationnel UM6P | — |
| 5 | Contenu | 1-2- Campus départements | Departemets_um6p_benguerir.png | 3 pôles |
| 6 | Section | Problématique & Solution | — | — |
| 7 | Contenu | Problématique | ? géant | — |
| 8 | Contenu | 1-3- Architecture globale | smart_campus_global_pipeline.png | mémoire ch.3 |
| 9 | Contenu | Outage Jan–Mai | 05_outage_monthly.png | cutoff 15/05/2024 |
| 10 | Section | Technologies utilisées | — | — |
| 11 | Contenu | 3- Téchnologies utilisées | **Grille 4×4 cartes** (16 outils) | dimensions fixes |
| 12 | Contenu | Comparaison — 8 modèles | chart_um6p_model_comparison | hold-out · gate CI |
| 13 | Contenu | **Modèle champion — LightGBM** | podium pro · KPIs · badge CHAMPION | après comparaison |
| 14 | Contenu | Isolation Forest | 13_isolation_forest.png | — |
| 15 | Contenu | MLOps MLflow | um6p_mlflow.png · WAPE | demo Registry live |
| 16 | Contenu | FastAPI | 06-ml-api-swagger.png | — |
| 17 | Section | Implémentation & Démonstration | — | — |
| 18 | Contenu | **4-1- Solution locale Phase 1** | phase1-prototype-local.png | stack Docker |
| 19 | Contenu | **4-2- Solution Cloud GCP Phase 2** | phase2-gcp-cloud.png | hybride GCP |
| 20 | Contenu | 4-3- Executive Overview | dashboards_page_1.png | dashboards.pdf |
| 21 | Contenu | 4-4- Load Trends | dashboards_page_2.png | dashboards.pdf |
| 22 | Contenu | 4-5- Weather & Features | dashboards_page_3.png | dashboards.pdf |
| 23 | Contenu | 4-6- MLOps & Drift | dashboards_page_4.png | dashboards.pdf |
| 24 | Contenu | **4-7- Brain · Pipeline RAG** | `schemas/22_rag_pipeline.png` | index · retrieval · gen |
| 25 | Contenu | **4-8- Brain · LangGraph 6 agents** | `schemas/21_agent_brain.png` | Orchestrator → Critic |
| 26 | Contenu | **4-9- Brain · Démo chat** | `30_brain_chat_sse.png` | demo :8091 |
| 27 | Contenu | Grafana | 11-grafana-campus-dashboard.png | — |
| 28 | Contenu | **5 : Défis & Limitations** | boîtes rouges (style Ayoub) | 4 points honnêtes |
| 29 | Contenu | Jumeau numérique | ashrae datset for um6p.png | figure |
| 30 | Contenu | **6 : Perspectives d'évolution** | boîtes bleu navy (style Ayoub) | roadmap post-PFE |
| 31 | Contenu | **7 : Conclusion** | boîtes vertes (style Ayoub) | 4 synthèses |
| 32 | Merci | Questions | — | — |

### Notes orateur (résumé)

| Slide | Hint oral |
|-------|-----------|
| 8 | Medallion → MLflow → FastAPI · pipelines Phase 1/2 slides 18–19 |
| 11 | Stack 4×4 · EMQX → Kafka · MinIO · Parquet · Notion audit only |
| 15 | Experiments static · demo Models v21 live |
| 18–19 | Pipelines comme Ayoub · local vs cloud |
| 20–23 | Dashboards Power BI pro (dashboards.pdf) · PSI = moniteur |
| 24–26 | Brain RAG pipeline · LangGraph · demo chat · Notion ≠ RAG |
| 30 | Perspectives : meters · retrain auto · cloud · HVAC · aligné mémoire |

---

## Versions

| Version | Slides | Script | Style |
|---------|--------|--------|-------|
| **MINIMAL v8** | **32** | **`build_jury_minimal.py`** | **Ayoub · pipelines 4-1/4-2 · dashboards.pdf · perspectives** |
| MINIMAL v6 | 28 | idem | MLflow 1 slide · PBI screenshots individuels |
