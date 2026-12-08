from __future__ import annotations

from pfe_brain.config import Settings, get_settings
from pfe_brain.knowledge.embeddings import EmbeddingService
from pfe_brain.knowledge.store import KnowledgeChunk, KnowledgeStore
from pfe_brain.schemas import Citation


class HybridRetriever:
    def __init__(
        self,
        store: KnowledgeStore,
        embeddings: EmbeddingService,
        settings: Settings | None = None,
    ) -> None:
        self.store = store
        self.embeddings = embeddings
        self.settings = settings or get_settings()

    def retrieve(self, query: str, top_k: int | None = None) -> list[Citation]:
        k = top_k or self.settings.retrieval_top_k
        vector = self.embeddings.embed_query(query)
        hits = self.store.search(vector, top_k=k)
        citations: list[Citation] = []
        for chunk, score in hits:
            citations.append(
                Citation(
                    source=chunk.uri,
                    title=chunk.title,
                    excerpt=chunk.text[:500],
                    score=round(score, 4),
                )
            )
        return citations

    def build_context(self, citations: list[Citation], budget_chars: int = 12000) -> str:
        parts: list[str] = []
        used = 0
        for i, cite in enumerate(citations, 1):
            block = f"[{i}] {cite.title} ({cite.source})\n{cite.excerpt}\n"
            if used + len(block) > budget_chars:
                break
            parts.append(block)
            used += len(block)
        return "\n".join(parts)
