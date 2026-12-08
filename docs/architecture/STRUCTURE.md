# Arborescence du monorepo — CAMPUS Ω

Carte **réelle** du dépôt après restructuration professionnelle (`apps/`, `infra/`, `platform/`).

---

## Vue d'ensemble

| Dossier | Rôle | Stack / techno |
|---------|------|----------------|
| [`apps/ml-api/`](../../apps/ml-api/) | Pipeline Data + AI cloud/batch | Kafka, Spark, LightGBM, MLflow, FastAPI, drift |
| [`apps/iot-edge/`](../../apps/iot-edge/) | Pipeline IoT temps réel | MQTT, EMQX, ONNX, Feast, HorizonX |
| [`apps/command-center/`](../../apps/command-center/) | Command Center & portail Vite/React | Vite, React, Cytoscape, SSE |
| [`apps/brain/`](../../apps/brain/) | Chatbot multi-agent Graph-RAG | FastAPI, LangGraph, FlashRank |
| [`infra/gcp/`](../../infra/gcp/) | Déploiement GCP / Azure, Terraform | Cloud Run, scripts deploy |
| [`platform/`](../../platform/) | Mémoire, présentation, EDA (ex-Smart-Eng parent) | LaTeX, figures ML |
| [`backend/`](../../backend/) | Services transverses (drift, audit) | Python |
| [`docs/`](../../docs/) | Documentation source de vérité | Markdown |
| [`deliverables/`](../../deliverables/) | Livrables jury (PPT, rapport, docs) | PPTX, LaTeX, PDF |
| [`data/`](../../data/) | Jumeau numérique UM6P, ASHRAE, météo | CSV, feather (gitignore si volumineux) |
| [`assets/`](../../assets/) | Figures, logos, captures | PNG, SVG |
| [`scripts/`](../../scripts/) | Orchestration monorepo, démo jury | Python, PowerShell |
| [`notebooks/`](../../notebooks/) | EDA & exploration uniquement | Jupyter |
| [`_archive/`](../../_archive/) | Artefacts hors flux actif | Voir `_archive/README.md` |

Navigation jury en une page : [`docs/operations/MONOREPO_MAP.md`](../operations/MONOREPO_MAP.md).

---

## Arbre (niveau 2)

```
PFE_IDEA/
|
+-- README.md
+-- CONTRIBUTING.md
+-- .env.example
+-- pfe_paths.py
|
+-- apps/
|   +-- ml-api/              # ex Smart-Eng/project
|   +-- iot-edge/            # ex vibe_agent/smart-campus-iot
|   +-- brain/               # ex pfe_brain
|   +-- command-center/      # ex pfe-frontend
|
+-- infra/
|   +-- gcp/                 # ex Smart-Eng/cloud
|
+-- platform/
|   +-- memoire/
|   +-- presentation/
|   +-- eda/
|
+-- docs/
+-- data/
+-- assets/
+-- scripts/                 # start_demo.ps1
+-- deliverables/
+-- backend/
+-- _archive/
```

---

## Où mettre quoi ?

| Je crée… | Emplacement |
|----------|-------------|
| Nouveau graphique ML | `assets/figures/` (+ script dans `scripts/`) |
| Notebook exploration | `notebooks/` |
| Script one-shot soutenance | `scripts/` |
| Doc technique | `docs/` ou `deliverables/docs/` |
| Probe / dump temporaire | `_archive/` |

---

## Anti-patterns

- Fichiers `.ipynb` ou `.pdf` orphelins à la racine
- Présentation dupliquée hors `deliverables/presentation/`
- Caches ML (`mlflow_local/`, `.flashrank_cache/`) versionnés
- Chemins hardcodés vers d'anciens dossiers (`Smart-Eng/project`, `pfe_brain`, etc.)

---

## Historique des renommages

| Ancien | Nouveau |
|--------|---------|
| `Smart-Eng/project` | `apps/ml-api` |
| `vibe_agent/smart-campus-iot` | `apps/iot-edge` |
| `pfe_brain` | `apps/brain` |
| `pfe-frontend` | `apps/command-center` |
| `Smart-Eng/cloud` | `infra/gcp` |
| `Smart-Eng/{memoire,presentation,eda_artifacts}` | `platform/{memoire,presentation,eda}` |
