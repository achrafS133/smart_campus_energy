from __future__ import annotations

import json
import logging
from pathlib import Path

from pfe_brain.config import Settings, get_settings
from pfe_brain.knowledge.chunker import chunk_text
from pfe_brain.knowledge.jury_pack import jury_qa_markdown
from pfe_brain.knowledge.embeddings import EmbeddingService
from pfe_brain.knowledge.store import KnowledgeStore

logger = logging.getLogger(__name__)

# Project documents to ingest for RAG
DOC_PATTERNS: list[tuple[str, str]] = [
    ("doc://readme", "README.md"),
    ("doc://description", "deliverables/docs/DESCRIPTION_PROJET.md"),
    ("doc://architecture", "docs/architecture/README.md"),
    ("doc://structure", "docs/architecture/STRUCTURE.md"),
    ("doc://guide-presentation", "deliverables/docs/guide_presentation_projet.txt"),
    ("doc://smart-eng-readme", "apps/ml-api/README.md"),
    ("doc://iot-readme", "apps/iot-edge/README.md"),
    ("doc://iot-architecture", "apps/iot-edge/docs/ARCHITECTURE_BLUEPRINT.md"),
    ("doc://status", "docs/operations/STATUS.md"),
]

METRICS_PATHS = [
    "deliverables/reports/model_comparison_metrics.json",
    "deliverables/reports/model_comparison_metrics.csv",
    "apps/ml-api/pipeline_2_ai/artifacts/feature_importance.csv",
    "assets/figures/charts_manifest.json",
]


def _read_text(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        logger.warning("Cannot read %s: %s", path, exc)
        return None


def _format_metrics_json(path: Path, data: dict) -> str:
    lines = [f"# Métriques ML — {path.name}", ""]
    models = data.get("models", [])
    if models:
        lines.append("## Comparaison des modèles (validation croisée temporelle)")
        lines.append("| Modèle | MAPE (%) | WAPE | RMSE | R² |")
        lines.append("|--------|----------|------|------|-----|")
        for m in models:
            lines.append(
                f"| {m.get('model', '?')} | {m.get('MAPE', '—')} | "
                f"{m.get('WAPE', '—')} | {m.get('RMSE', '—')} | {m.get('R2', '—')} |"
            )
    if data.get("n_samples"):
        lines.append(f"\nÉchantillons: {data['n_samples']}, folds: {data.get('n_splits', '—')}")
    return "\n".join(lines)


def _format_csv_metrics(path: Path, content: str) -> str:
    lines = [f"# Métriques ML (CSV) — {path.name}", "", "```", content.strip()[:8000], "```"]
    return "\n".join(lines)


def load_project_knowledge(
    store: KnowledgeStore,
    embeddings: EmbeddingService,
    settings: Settings | None = None,
) -> dict[str, int]:
    settings = settings or get_settings()
    root = settings.repo_root
    store.clear()
    stats = {"documents": 0, "chunks": 0, "metrics": 0}

    for uri, rel in DOC_PATTERNS:
        path = root / rel
        content = _read_text(path)
        if not content:
            logger.info("Skip missing doc: %s", rel)
            continue
        title = path.stem.replace("_", " ").title()
        chunks = chunk_text(content)
        for i, chunk in enumerate(chunks):
            vec = embeddings.embed_passage(chunk)
            store.upsert(uri, f"{title} (part {i + 1})", chunk, vec)
            stats["chunks"] += 1
        stats["documents"] += 1
        logger.info("Ingested %s (%d chunks)", rel, len(chunks))

    for rel in METRICS_PATHS:
        path = root / rel
        if not path.exists():
            continue
        uri = f"metrics://{path.name}"
        if path.suffix == ".json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    content = f"# Graphiques du projet — {path.name}\n\n" + "\n".join(f"- {item}" for item in data)
                elif isinstance(data, dict):
                    content = _format_metrics_json(path, data)
                else:
                    continue
            except (json.JSONDecodeError, OSError):
                continue
        else:
            raw = _read_text(path)
            if not raw:
                continue
            content = _format_csv_metrics(path, raw)

        for i, chunk in enumerate(chunk_text(content)):
            vec = embeddings.embed_passage(chunk)
            store.upsert(uri, f"ML Metrics — {path.name}", chunk, vec)
            stats["chunks"] += 1
        stats["metrics"] += 1

    # Synthesis document — high-level project summary for better retrieval
    summary = _build_project_summary(root)
    if summary:
        for i, chunk in enumerate(chunk_text(summary)):
            vec = embeddings.embed_passage(chunk)
            store.upsert("doc://synthesis", "Synthèse projet PFE", chunk, vec)
            stats["chunks"] += 1
        stats["documents"] += 1

    # Jury Q&A pack for soutenance preparation
    jury_doc = jury_qa_markdown()
    jury_chunks = chunk_text(jury_doc)
    for i, chunk in enumerate(jury_chunks):
        vec = embeddings.embed_passage(chunk)
        store.upsert("doc://jury-pack", f"Pack Jury Q&A (part {i + 1})", chunk, vec)
        stats["chunks"] += 1
    stats["documents"] += 1
    logger.info("Ingested jury Q&A pack (%d chunks)", len(jury_chunks))

    return stats


def _build_project_summary(root: Path) -> str:
    return """
# Smart Campus Energy — Synthèse PFE (UMI / UM6P)

## Objectif
Plateforme intelligente de prédiction et d'optimisation énergétique pour le campus UM6P Benguerir.
Jumeau numérique (22 salles, 3 bâtiments), sans compteurs réels — profils ASHRAE cyclés + météo Benguerir.

## Architecture — 2 stacks complémentaires
1. **Smart-Eng (Cloud/Batch)** : Medallion Bronze→Silver→Gold, 24 features, 10 modèles ML,
   XGBoost en production (MLflow), FastAPI, GCP Cloud Run, Grafana/Prometheus.
2. **smart-campus-iot (Edge/Stream)** : MQTT/EMQX, Kafka, PySpark, Delta Lake, ONNX anomalies, HorizonX.

## Résultats ML clés
- **Persistence (lag 1h)** : meilleur MAPE CV = 7,5 % (baseline autocorrélation).
- **XGBoost production** : ~8 % WAPE sur 424k échantillons, 50 bâtiments — choisi pour MLOps et généralisation.
- **Random Forest** : meilleur compromis RMSE en CV compacte (80k lignes).
- 10 algorithmes évalués : baselines, linéaires, ensembles, boosting (XGBoost, LightGBM).

## Données
- Période jumeau : 2024-01-01 → 2025-12-31, granularité horaire, 385 968 relevés.
- Gold layer : 24 features (cycliques, lags 1h/24h/168h, rolling, météo, HDD/CDD).

## Livrables
Rapport PDF, présentation soutenance (38 slides), 17+ graphiques ML, dashboards Grafana/HorizonX.

## Questions typiques du jury
- Pourquoi XGBoost et pas Persistence ? → Généralisation multi-bâtiments + pipeline MLOps industrialisé.
- Données réelles ? → Non, jumeau numérique ASHRAE + météo réelle Benguerir.
- Latence ingestion ? → Kafka/MQTT < 5 min.
""".strip()


def seed_cli() -> None:
    from pfe_brain.knowledge.embeddings import EmbeddingService
    from pfe_brain.knowledge.store import KnowledgeStore

    settings = get_settings()
    store = KnowledgeStore()
    embeddings = EmbeddingService(settings)
    stats = load_project_knowledge(store, embeddings, settings)
    print(f"PFE Brain knowledge seeded: {stats}")
