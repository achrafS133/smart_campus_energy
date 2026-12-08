# Ordre du rapport — checklist

Cocher au fur et à mesure. Chaque ✅ = fichier créé + branché dans `preview_rapport.tex` + `main.tex`.

## Front matter

- [x] **Couverture** — `chapters/00_cover.tex`
- [x] **Dédicace** — `chapters/01_dedicace.tex`
- [x] **Remerciements** — `chapters/02_remerciements.tex`
- [x] **Résumé / Abstract** — `chapters/03_resume.tex`
- [x] **Table des matières** — `\tableofcontents`
- [x] **Liste des figures** — `\listoffigures`
- [x] **Liste des tableaux** — `\listoftables`
- [x] **Liste des acronymes** — `chapters/04_acronyms.tex`

## Introduction et corps (squelettes `chapters/skeleton/`)

- [x] **Introduction Générale** — `skeleton/04_introduction_generale.tex` (%TODO)
- [x] **Chapitre 1 — Contexte Général du Projet** — `chapters/chapitre1.tex`
- [x] **Chapitre 2 — État de l'Art** — `chapters/chapitre2.tex` (réécriture complète)
  - [x] 2.1 Introduction
  - [x] 2.2 Ingestion IoT et Streaming (2.2.1 MQTT/EMQX, 2.2.2 Kafka)
  - [x] 2.3 Architectures de Données Modernes (2.3.1 Medallion, 2.3.2 Lambda/Kappa)
  - [x] 2.4 ML prévision + anomalies (2.4.1 GBM, 2.4.2 IF, 2.4.3 MLOps)
  - [x] 2.5 RAG (2.5.1 RAG vs LLM, 2.5.2 LangGraph)
  - [x] 2.6 Visualisation (2.6.1 Power BI, 2.6.2 Grafana, tableau comparatif)
  - [x] 2.7 Synthèse et Positionnement
  - [x] 2.8 Conclusion
  - **Figures Ch.2** : PNG/PDF via `\graphicspath` (`figures/ch2_ch3/`, `figures/schemas/`, `figures/pipelines/`)
- [x] **Chapitre 3 — Architecture** — `chapters/chapitre3.tex` (réécriture complète)
  - [x] 3.1 Introduction
  - [x] 3.2 Vue d'ensemble architecture globale
  - [x] 3.3 Ingestion et Streaming (3.3.1 MQTT/EMQX, 3.3.2 Kafka + paragraphe confidentialité)
  - [x] 3.4 Pipeline Medallion (3.4.1–3.4.3)
  - [x] 3.5 MLOps (3.5.1–3.5.4)
  - [x] 3.6 Serving (FastAPI + SSE)
  - [x] 3.7 Assistant conversationnel (3.7.1–3.7.3)
  - [x] 3.8 Visualisation (3.8.1–3.8.3)
  - [x] 3.9 Conclusion
  - **Figures Ch.3** : PNG uniquement — pas de TikZ `\input{}`

## Fin

- [x] **Conclusion Générale** — `skeleton/conclusion_generale.tex`
- [x] **Bibliographie** — `\printbibliography`
- [ ] **Annexes** — `annexes.tex` (ancien contenu conservé)
- [ ] **Attestation et signatures** — page jury

---

## Preview actuel

**Commande :** `cd latex_report && powershell -File preview_pdf.ps1 -Rapport`
