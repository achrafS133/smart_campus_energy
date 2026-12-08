.PHONY: install lint test run-local down clean

PYTHON ?= python
PIP ?= pip

install:
	$(PIP) install -e ".[dev]"

lint:
	ruff check src/ tests/
	mypy src/

format:
	ruff format src/ tests/
	ruff check --fix src/ tests/

test:
	pytest tests/unit -v

test-integration:
	pytest tests/integration -v

test-e2e:
	pytest tests/e2e -v

test-all:
	pytest tests/ -v --cov=src --cov-report=html

run-local:
	docker compose -f infra/docker/docker-compose.yml up -d

down:
	docker compose -f infra/docker/docker-compose.yml down

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage

dvc-repro:
	dvc repro

kafka-topics:
	$(PYTHON) -m src.ingestion.schema_registry --action create-topics

spark-bronze:
	spark-submit --master spark://localhost:7077 src/processing/bronze_writer.py

spark-silver:
	spark-submit --master spark://localhost:7077 src/processing/silver_enricher.py

spark-gold:
	spark-submit --master spark://localhost:7077 src/processing/gold_aggregator.py
