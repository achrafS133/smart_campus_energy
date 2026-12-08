# Guide d'exécution — démonstration jury CAMPUS Ω

Ce guide décrit comment lancer la stack, quelles URLs capturer pour le mémoire et la soutenance, et les critères d'honnêteté méthodologique à respecter devant le jury.

---

## 1. Prérequis

- **OS** : Windows 10/11 (PowerShell)
- **Docker Desktop** : démarré et fonctionnel
- **Répertoire de travail** : `apps/ml-api/` pour les commandes Make
- **Monorepo** : racine `PFE_IDEA/` pour les scripts d'export BI

Variables d'environnement : copier `.env.exemple` vers `.env` (ne jamais committer).

---

## 2. Démarrage rapide (démo complète)

### Option A — Script jury (recommandé)

```powershell
# Depuis la racine du monorepo
powershell -File scripts/start_demo.ps1
```

### Option B — Stack ML-API seule

```powershell
cd apps/ml-api
make stack-up
# ou
./start_local_stack.ps1
```

### Option C — Vérification avant soutenance

```powershell
cd apps/ml-api
make dev-check    # lint + tests
make test-um6p    # gate WAPE < 3 %
```

---

## 3. URLs à ouvrir et captures recommandées

| Service | URL locale | Capture mémoire | Rôle jury |
|---------|------------|-----------------|-----------|
| **FastAPI Swagger** | http://localhost:8000/docs | `06-ml-api-swagger.png` | Prévision + anomalies + drift |
| **MLflow** | http://localhost:5000 | `01-mlflow-experiments.png` | Registre Production |
| **Grafana** | http://localhost:3000 | `02-grafana-login.png`, `11-grafana-campus-dashboard.png` | Observabilité ops |
| **Prometheus** | http://localhost:9090/targets | `03-prometheus-targets.png` | Scraping API |
| **Kafka UI** | http://localhost:8080 | `04-kafka-ui.png` | Bus streaming |
| **MinIO** | http://localhost:9001 | `05-minio-console.png` | Lakehouse local |
| **EMQX** | http://localhost:18083 | `10-emqx-dashboard.png` | Broker MQTT |
| **HorizonX** | http://localhost:8888/dashboard.html | `08-horizonx-dashboard.png` | Télémétrie live SSE · basculer **Dark / Light** (header, préférence sauvegardée) |
| **Command Center** | http://localhost:5173/command-center | `09-command-center.png` | Portail opérationnel |
| **PFE Brain** | http://localhost:8091 | `07-brain-dashboard.png` | Graph-RAG |
| **Power BI Desktop** | `campus_energy_CLEAN.pbix` | `12`–`15-powerbi-*.png` | BI décideur |

**Cloud Run (optionnel)** : https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs

---

## 4. Parcours oral 5–8 minutes

1. **Contexte** (30 s) — Jumeau UM6P, honnêteté méthodologique, WAPE 2,07 %.
2. **Données** (1 min) — Outage Jan–Mai filtré, cutoff `2024-05-15`, Gold 13 993 lignes.
3. **Modèle** (1 min) — LightGBM Production, 8 modèles comparés, IF 140 anomalies.
4. **Stack live** (2 min) — Swagger `/predict`, MLflow registry, Grafana ou HorizonX.
5. **BI + Brain** (1 min) — Power BI Executive + question ouverte au Campus Energy Advisor.
6. **Drift** (30 s) — PSI max ≈ 6,97 = replay IoT ≠ baseline (moniteur OK).
7. **Conclusion** (30 s) — Perspectives branchement compteurs UM6P réels.

---

## 5. Critères d'honnêteté méthodologique (obligatoires)

| Sujet | Ce qu'il faut dire | Ce qu'il ne faut pas dire |
|-------|-------------------|---------------------------|
| **Jumeau numérique** | ASHRAE + météo Benguerir re-datés ; pipeline prêt pour meters | « Données certifiées ONEE / compteurs UM6P » |
| **WAPE 2,07 %** | Test temporel post-outage, gate CI 3 %, 23 features | « Erreur sur compteurs réels certifiés » |
| **Outage filter** | 3 383 h (~19,3 %) écartées avant feature engineering | Ignorer la flatline Jan–Mai 2024 |
| **Isolation Forest** | 140 événements ≈ 1 %, non supervisé, pas de F1 terrain | « Détection validée sur labels campus » |
| **PSI ≈ 6,97** | Signal attendu du replay IoT ; re-baselining avant prod | « Modèle dégradé / bug plateforme » |

---

## 6. Export Power BI (refresh données)

```powershell
# Stack up + export CSV
cd apps/ml-api && make stack-up
cd ../..
python scripts/export_powerbi_data.py --output-dir data/powerbi_exports
```

Fichiers générés : `model_metrics_summary.csv`, `um6p_model_comparison.csv`, `drift_features.csv`, `um6p_gold_sample.csv`, etc.

Dans Power BI Desktop :
1. Ouvrir **uniquement** `campus_energy_CLEAN.pbix` (éviter les `.pbix` reconditionnés).
2. **Actualiser** les sources.
3. Capturer les 4 pages : Executive, MLOps, Drift, IoT.
4. Copier vers `docs/report-screenshots/` et `latex_report/figures/`.

---

## 7. Métriques de référence (à citer)

| Métrique | Valeur |
|----------|--------|
| Cutoff opérationnel | 2024-05-15 |
| Outage filtré | 3 383 h (~19,3 %) |
| Gold | 13 993 enregistrements |
| WAPE LightGBM | **2,066 %** |
| RMSE / MAE | 6,529 / 4,848 kW |
| R² | 0,9603 |
| Features | 23 |
| Anomalies IF | 140 (~1 %) |
| PSI max | ~6,97 |

---

## 8. Design visuel (présentation / mémoire)

- **Couleurs institutionnelles** : bleu UM6P `#005293`, vert UMI `#006E46`, accent `#1E5A8C`.
- **Typographie** : Latin Modern (LaTeX), Segoe UI (slides Marp).
- **Figures** : captures pleine largeur, légendes explicites (service + port + date).
- **Cohérence** : même ordre de démonstration que le sommaire PPT (Contexte → P1 DS → P2 MLOps → Dashboards → Démo).

---

## 9. GCP Cloud (optionnel — pas requis pour la soutenance)

**Objectif dans le PFE :** prouver une architecture **hybride** — même API FastAPI UM6P (`MODEL_KIND=um6p`, LightGBM + IF + drift) en local (`:8000`) et sur **Cloud Run** (`europe-west1`). Le cloud sert la **crédibilité MLOps** (CI/CD, HTTPS, lakehouse GCS/Pub/Sub), **pas** le campus live (Brain, Command Center, Grafana, IoT, Power BI restent locaux).

| Composant | Cloud | Local (démo jury) |
|-----------|-------|-------------------|
| API `/predict`, `/anomaly`, `/drift` | Cloud Run `smart-eng-api` | Docker `:8000` |
| Brain, HorizonX, Command Center | — | `:8091`, `:8888`, `:5173` |

**Tester l’API déjà déployée :**

```powershell
gcloud config set project pfe-smart-eng-achraf
Start-Process "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs"
Invoke-RestMethod "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/health?validate=true"
```

**Démo Command Center → Cloud Run :** `powershell -File scripts/start_demo.ps1` (sans `-LocalApi`).

**Redéployer l’API :** `infra/gcp/gcp/deploy_api.ps1` ou job GitLab manuel `deploy-cloud-run` (vars `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_SA_KEY`).

Détails : `docs/architecture-gcp.md`, `infra/gcp/README.md`.

**Phrase jury :** « La stack locale est la référence de démo ; Cloud Run montre que le même artefact ML est déployable en production cloud sans changer le contrat d’API. »

---

## 10. Compilation mémoire LaTeX

```powershell
cd latex_report
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
copy main.pdf ..\deliverables\reports\RAPPORT_PFE_CAMPUS_OMEGA.pdf
```

---

## 11. Dépannage rapide

| Problème | Action |
|----------|--------|
| Port 8000 occupé | `make restart` ou `docker compose down && make stack-up` |
| WAPE gate fail | Vérifier cutoff 2024-05-15 et Gold à jour |
| PSI toujours élevé | Normal en replay ; expliquer au jury |
| Power BI refresh fail | Relancer export CSV + vérifier chemins |
| Brain ne répond pas | Vérifier `http://localhost:8091/health` · modèle **Ollama Llama 3.2** si pas de clé NVIDIA · `ollama serve` · requêtes *devi* nécessitent `ENERGY_FLOW_DIAGRAM` (patch `mermaid.py`) |
| Erreur NVIDIA AIDA | Remplacer `NVIDIA_API_KEY=nvapi-your-key-here` dans `apps/brain/.env` puis restart Brain |

---

*Achraf ER-RAHOUTI — Master DS & IA (UMI) × UM6P Benguerir — Année 2025–2026*
