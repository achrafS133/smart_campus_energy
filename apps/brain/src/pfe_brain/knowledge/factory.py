"""Create the best available vector store backend."""

from __future__ import annotations

import logging

from pfe_brain.config import Settings
from pfe_brain.knowledge.qdrant_store import QdrantKnowledgeStore
from pfe_brain.knowledge.store import KnowledgeStore

logger = logging.getLogger(__name__)


def create_knowledge_store(settings: Settings) -> tuple[KnowledgeStore, str]:
    """Return (store, backend_label). Uses Qdrant when QDRANT_URL is set and reachable."""
    if settings.qdrant_url:
        store = QdrantKnowledgeStore.try_connect(
            settings.qdrant_url,
            collection=settings.qdrant_collection,
            dimension=settings.embedding_dimension,
        )
        if store is not None:
            logger.info("Vector backend: qdrant (%s)", settings.qdrant_url)
            return store, "qdrant"
        logger.warning("QDRANT_URL set but unreachable — falling back to in-memory store")
    return KnowledgeStore(), "in-memory"
