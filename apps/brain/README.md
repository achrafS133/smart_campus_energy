# PFE Brain — chatbot d'analyse (Second Brain)

Assistant **multi-agent Graph-RAG** inspiré de Second Brain pour décrire et expliquer le PFE.

## Agents (LangGraph)

```
Orchestrator → [Tool Executor if action] → Memory Manager → Graph Navigator → Planner → Critic
                     ↓                              ↓
              Vector RAG (MiniLM + FlashRank)   Knowledge Graph (28 entités)
```

| Agent | Rôle | LLM ? |
|-------|------|-------|
| **Orchestrator** | Classifie : description / architecture / ML / graphe / action | Non (regex) |
| **Tool Executor** | Actions MLOps HTTP (health, retrain, audit, Slack) | Non |
| **Memory Manager** | Retrieval hybride docs + métriques | Non |
| **Graph Navigator** | Expansion graphe (PART_OF, USES, TRAINS…) + Mermaid | Non |
| **Planner** | Synthèse LLM spécialisée par type de tâche | **Oui** (NVIDIA NIM / Ollama / OpenAI) |
| **Critic** | Vérifie ancrage documentaire, boucle revise | Non (heuristique) |

### As-built vs blueprint Eraser

Le diagramme `docs/architecture/campus_omega_architecture.eraser` décrit une **vision cible** (Notion Graph-RAG, Qdrant, Nemotron Safety, Nemotron Embed, failover Ollama RTX). **Code livré** :

| Composant Eraser | Réalité `apps/brain/` |
|------------------|------------------------|
| Guardrail · Nemotron content-safety | Optionnel — `NVIDIA_SAFETY_API_KEY` + modération avant Planner |
| Retrieval · Nemotron embed | Optionnel — `NVIDIA_EMBED_API_KEY` ; sinon MiniLM local (fallback auto) |
| Notion Graph-RAG | Non — Notion = export audit ML API seulement |
| Qdrant Vector DB | Scaffold non branché au boot |
| Orchestrator · Nemotron | Orchestrator = classification sans LLM |
| Ollama RTX 2070S failover auto | Preset manuel ; `failover.py` non câblé |

## Graphe de connaissances

28 entités pré-chargées : stacks, pipelines, modèles ML, technologies, livrables.
## Diagrammes Mermaid (4 vues)

| ID | Titre | Usage |
|----|-------|-------|
| `architecture` | Architecture complète PFE | Sources → Smart-Eng → IoT → Livrables |
| `ml` | Comparaison 10 modèles ML | Baselines → Boosting → XGBoost prod |
| `agents` | Pipeline multi-agent | Orchestrator → Critic loop |
| `mindmap` | Carte mentale projet | Stacks, données, MLOps |
| `energy-flow` | Flux énergie campus | Requêtes *devi* / analyse créative |

```powershell
# Voir un diagramme
curl "http://localhost:8091/graph?diagram=architecture"
curl http://localhost:8091/graph/ml
```

Dashboard : sélecteur de diagrammes + **plein écran** + légende couleurs par type d'entité.

## Capacités

| Fonction | Description |
|----------|-------------|
| **RAG documentaire** | Indexe README, DESCRIPTION_PROJET, architecture, métriques ML |
| **Réponses citées** | Chaque réponse s'appuie sur des extraits `[1], [2]…` |
| **Session mémoire** | Contexte conversationnel (M₁ court-terme) |
| **Streaming SSE** | Trace live comme Second Brain `/query/stream` |
| **Multi-LLM** | OpenRouter, NVIDIA NIM, OpenAI, Ollama |

## Configuration LLM (API des modèles)

Tout se configure dans **`apps/brain/.env`**. Redémarrer l'API après modification.

```powershell
.\scripts\stop.ps1
.\scripts\start.ps1
curl http://localhost:8091/health   # vérifie llm_provider + llm_model
```

Le dashboard affiche aussi l'onglet **Modele** et un **selecteur cliquable** en haut a droite (changement instantane, sans redemarrer).

### Changer de modele dans l'interface

1. Cliquez sur le bouton **`provider / modele`** en haut a droite du dashboard
2. Ou ouvrez l'onglet **Modele** dans le panneau de droite
3. Cliquez **Selectionner** sur le modele souhaite

Le choix est sauvegarde dans `apps/brain/.model_selection.json` et restaure au prochain demarrage.

| Modele | ID preset |
|--------|-----------|
| NVIDIA Nemotron 3 Ultra | `nvidia-nemotron-ultra` |
| Ollama Llama 3.2 | `ollama-llama32` |

API : `GET /models` · `POST /models/select` avec `{"preset_id":"..."}`

### Preset A — OpenRouter (Tencent Hy3 free)

Clé sur [openrouter.ai/keys](https://openrouter.ai/keys). Modèle gratuit jusqu'au **21 juillet 2026** : [tencent/hy3:free](https://openrouter.ai/tencent/hy3:free).

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=tencent/hy3:free
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=8192
```

| Modèle | Usage |
|--------|-------|
| `tencent/hy3:free` | Gratuit (expire 21/07/2026), 256K context, agentic |
| `tencent/hy3` | Version payante après promo |

### Preset B — NVIDIA NIM

Même clé que Second Brain. Modèles sur [build.nvidia.com](https://build.nvidia.com/) — copier le **slug** dans `LLM_MODEL`.

```env
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=nvapi-your-key-here
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=8192
```

| Modèle | Usage |
|--------|-------|
| `nvidia/nemotron-3-ultra-550b-a55b` | Meilleur raisonnement multi-agent (sélecteur UI) |

**Optionnel — guardrails & embeddings NVIDIA** (clés séparées sur build.nvidia.com) :

```env
NVIDIA_EMBED_API_KEY=nvapi-your-embed-key-here
NVIDIA_SAFETY_API_KEY=nvapi-your-safety-key-here
NVIDIA_EMBED_MODEL=nvidia/nemotron-3-embed-1b
NVIDIA_SAFETY_MODEL=nvidia/nemotron-3.5-content-safety
```

- **Content safety** : modération Nemotron avant l'appel Planner (refus poli en FR si unsafe ; ignoré si clé absente).
- **Embeddings** : Nemotron embed pour index + requêtes ; repli automatique sur `all-MiniLM-L6-v2` si clé absente ou erreur API.

### Preset C — OpenAI (hors sélecteur)

OpenAI / GPT-4 n'est plus exposé dans le sélecteur UI (`GET /models`). Conservé uniquement comme provider env générique.

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

### Preset D — Ollama (local, gratuit)

```powershell
ollama pull llama3.2
ollama serve
```

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
```

### Preset E — API compatible OpenAI (Groq, Together, Mistral…)

Utiliser `LLM_PROVIDER=openai` avec une `OPENAI_BASE_URL` personnalisée :

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your-groq-key
OPENAI_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
```

### Sans clé API

Le RAG et le graphe fonctionnent ; seule la **synthèse LLM** (Planner / Critic) passe en mode hors-ligne avec extraits documentaires.

| Composant | API requise ? |
|-----------|---------------|
| Recherche documentaire (RAG) | Non — `sentence-transformers` local |
| Graphe de connaissances | Non — in-memory |
| Diagrammes Mermaid | Non — génération locale |
| Agents Planner / Critic | Oui — OpenRouter, NVIDIA, OpenAI ou Ollama |

## Installation

```powershell
cd pfe_brain
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env
# Éditer .env : NVIDIA_API_KEY=nvapi-...
```

## Lancer

**Option 1 — script (recommandé)**

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\scripts\setup.ps1    # une seule fois
.\scripts\start.ps1    # démarre l'API
```

**Option 2 — activer le venv puis la commande**

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\.venv\Scripts\Activate.ps1
pfe-brain-api
```

**Option 3 — sans activer le venv**

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\pfe_brain
.\.venv\Scripts\pfe-brain-api.exe
# ou
.\.venv\Scripts\python.exe -m uvicorn pfe_brain.api.main:create_app --factory --host 0.0.0.0 --port 8091
```

Ouvrir **http://localhost:8091/**

## API

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Statut LLM + nombre de chunks |
| `GET /models` | Liste des modeles disponibles + actif |
| `POST /models/select` | Changer de modele (`{"preset_id":"nvidia-nemotron-ultra"}`) |
| `POST /query` | Question / réponse JSON |
| `POST /query/stream` | Réponse en streaming SSE |
| `POST /knowledge/reload` | Re-indexer les docs du monorepo |

### Exemple

```powershell
curl -X POST http://localhost:8091/query `
  -H "Content-Type: application/json" `
  -d '{"query":"Pourquoi XGBoost en production ?","session_id":"demo"}'
```

## Documents indexés

- `README.md`, `deliverables/docs/DESCRIPTION_PROJET.md`
- `docs/architecture/README.md`, `STRUCTURE.md`
- Métriques : `model_comparison_metrics.json`, feature importance
- Synthèse projet générée automatiquement

## Comparaison Second Brain

| | Second Brain | PFE Brain |
|---|--------------|-----------|
| Mémoire | M₀/M₁/M₂ + Neo4j | RAG in-memory + session |
| Agents | LangGraph multi-agent | Analyste RAG simplifié |
| Domaine | CogOS générique | PFE Smart Campus Energy |
| IoT | MQTT + approval gate | — (focus documentation ML) |
