from __future__ import annotations

import logging
import time

from pfe_brain.graph.mermaid import render_subgraph
from pfe_brain.graph.schema import GraphSubgraph
from pfe_brain.graph.store import ProjectGraph
from pfe_brain.knowledge.embeddings import EmbeddingService
from pfe_brain.knowledge.reranker import rerank_passages
from pfe_brain.knowledge.store import KnowledgeStore
from pfe_brain.schemas import Citation

logger = logging.getLogger(__name__)


class GraphRAGRetriever:
    """Hybrid retrieval: vector chunks → FlashRank rerank → graph expansion."""

    def __init__(
        self,
        store: KnowledgeStore,
        graph: ProjectGraph,
        embeddings: EmbeddingService,
        top_k: int = 6,
        graph_hops: int = 2,
        retrieve_k: int | None = None,
        rerank_enabled: bool = True,
    ) -> None:
        self.store = store
        self.graph = graph
        self.embeddings = embeddings
        self.top_k = top_k
        self.graph_hops = graph_hops
        # Over-fetch for reranking (default 3× top_k, capped).
        self.retrieve_k = retrieve_k or min(max(top_k * 3, top_k), 24)
        self.rerank_enabled = rerank_enabled
        self.last_timings: dict[str, float] = {}

    def retrieve(self, query: str) -> tuple[list[Citation], GraphSubgraph]:
        t_vec0 = time.perf_counter()
        vector = self.embeddings.embed_query(query)
        hits = self.store.search(vector, top_k=self.retrieve_k if self.rerank_enabled else self.top_k)
        vector_ms = (time.perf_counter() - t_vec0) * 1000

        passages = [
            (chunk.text, float(score), {"uri": chunk.uri, "title": chunk.title, "chunk": chunk})
            for chunk, score in hits
        ]

        if self.rerank_enabled and passages:
            ranked, rerank_timings = rerank_passages(query, passages, top_n=self.top_k)
            rerank_ms = float(rerank_timings.get("rerank_ms", 0.0))
        else:
            ranked = []
            for text, score, meta in passages[: self.top_k]:
                from pfe_brain.knowledge.reranker import RankedPassage

                ranked.append(RankedPassage(text=text, score=score, meta=meta))
            rerank_ms = 0.0

        self.last_timings = {
            "vector_ms": round(vector_ms, 2),
            "rerank_ms": round(rerank_ms, 2),
            "total_ms": round(vector_ms + rerank_ms, 2),
            "candidates": len(hits),
            "kept": len(ranked),
        }
        logger.info(
            "RAG timings — vector=%.1f ms · rerank=%.1f ms · %d→%d chunks",
            vector_ms,
            rerank_ms,
            len(hits),
            len(ranked),
        )

        citations: list[Citation] = []
        for item in ranked:
            meta = item.meta or {}
            citations.append(
                Citation(
                    source=str(meta.get("uri", "")),
                    title=str(meta.get("title", "")),
                    excerpt=item.text[:500],
                    score=round(float(item.score), 4),
                )
            )

        subgraph = self.graph.expand_from_query(query, hops=self.graph_hops)

        # Boost graph with entities mentioned in top chunks
        for item in ranked[:3]:
            chunk = (item.meta or {}).get("chunk")
            text = chunk.text if chunk is not None else item.text
            for entity in self.graph.find_by_name(text[:300], limit=2):
                extra = self.graph.neighbors(entity.id, hops=1)
                for n in extra.nodes:
                    if n.id not in {x.id for x in subgraph.nodes}:
                        subgraph.nodes.append(n)
                for e in extra.edges:
                    key = (e.source, e.target, e.predicate)
                    if key not in {(x.source, x.target, x.predicate) for x in subgraph.edges}:
                        subgraph.edges.append(e)

        if subgraph.nodes:
            subgraph.mermaid = render_subgraph(
                subgraph.nodes, subgraph.edges, title=f"Query: {query[:50]}"
            )
            subgraph.summary = self.graph._summarize_subgraph(subgraph.nodes, subgraph.edges)

        return citations, subgraph

    def build_context(
        self,
        citations: list[Citation],
        subgraph: GraphSubgraph,
        budget_chars: int = 14000,
    ) -> str:
        parts: list[str] = []

        if self.last_timings:
            parts.append(
                "## Retrieval diagnostics\n"
                f"- vector_ms: {self.last_timings.get('vector_ms')}\n"
                f"- rerank_ms: {self.last_timings.get('rerank_ms')}\n"
                f"- candidates→kept: {self.last_timings.get('candidates')}→{self.last_timings.get('kept')}\n"
            )

        if subgraph.summary:
            parts.append("## Graphe de connaissances (relations projet)\n")
            parts.append(subgraph.summary)
            parts.append("")

        parts.append("## Documents indexés\n")
        used = sum(len(p) for p in parts)
        for i, cite in enumerate(citations, 1):
            block = f"[{i}] {cite.title} ({cite.source})\n{cite.excerpt}\n"
            if used + len(block) > budget_chars:
                break
            parts.append(block)
            used += len(block)

        return "\n".join(parts)
