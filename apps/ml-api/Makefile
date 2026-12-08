# ==============================================================================
# Smart-Eng — cibles de développement (parité locale / CI)
# Usage : make <cible>   (Linux/macOS/WSL). Sous Windows PowerShell, voir README.
# ==============================================================================
PY ?= python
COMPOSE ?= docker compose

.DEFAULT_GOAL := help

.PHONY: help install install-dev lint format test dev-check \
        train-um6p test-um6p register-um6p \
        gold-um6p pipeline-v2 pipeline-v2-check \
        up down restart logs ps build serve clean stack-up

help: ## Affiche cette aide
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	 awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Installe les dépendances de production
	pip install -r requirements.txt

install-dev: ## Installe les dépendances de dev + qualité + tests
	pip install -r requirements-dev.txt

lint: ## Vérifie la qualité de code (ruff + black --check)
	ruff check .
	black --check .

format: ## Formate le code (ruff --fix + black)
	ruff check --fix .
	black .

test: ## Lance les tests unitaires de l'API (ASHRAE + UM6P)
	MODEL_URI=/tmp/nonexistent-model $(PY) -m pytest pipeline_2_ai/serving/tests -v

dev-check: lint test ## Gate pre-MR : lint puis tests

stack-up: ## Démarre toute la stack (équivalent workflow.py --step stack-up)
	$(PY) workflow.py --step stack-up

# ── MLOps : entraînement & validation UM6P ─────────────────────────────────────
train-um6p: ## Entraîne les modèles de prévision UM6P + Isolation Forest
	$(PY) workflow.py --step um6p

test-um6p: ## Smoke test end-to-end du pipeline UM6P (avec gates)
	$(PY) workflow.py --step um6p-test

register-um6p: ## Enregistre le XGBoost UM6P dans le registre MLflow (Production)
	$(PY) pipeline_2_ai/scripts/register_um6p_model.py

# ── Pipeline V2 (Gold + contract + online features + gates) ────────────────────
gold-um6p: ## Construit le Gold local (parquet + manifest contracté)
	$(PY) workflow.py --step gold-um6p

pipeline-v2: ## Boucle V2 : Gold → train-from-Gold → IF → baseline → gates
	$(PY) workflow.py --step pipeline-v2

pipeline-v2-check: ## Gate focalisé V2 (ruff/black scope + tests contract/online)
	$(PY) workflow.py --step pipeline-v2-check

# ── Stack Docker locale ────────────────────────────────────────────────────────
up: ## Démarre la stack (Kafka, MLflow, API, Grafana, Prometheus)
	$(COMPOSE) up -d

down: ## Arrête la stack
	$(COMPOSE) down

restart: ## Recrée le conteneur API (après édition de main.py monté en volume)
	$(COMPOSE) up -d --no-build --force-recreate api

logs: ## Suit les logs de l'API
	$(COMPOSE) logs -f api

ps: ## Liste l'état des services
	$(COMPOSE) ps

build: ## (Re)construit l'image de l'API
	$(COMPOSE) build api

serve: ## Lance l'API en local (hors Docker, hot-reload)
	uvicorn pipeline_2_ai.serving.main:app --host 0.0.0.0 --port 8000 --reload

clean: ## Supprime les caches Python/pytest
	find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache
