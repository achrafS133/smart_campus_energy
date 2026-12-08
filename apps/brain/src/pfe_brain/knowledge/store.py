from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

import numpy as np


@dataclass
class KnowledgeChunk:
    chunk_id: str
    uri: str
    title: str
    text: str
    embedding: list[float]


@dataclass
class KnowledgeStore:
    chunks: list[KnowledgeChunk] = field(default_factory=list)
    _by_uri: dict[str, list[str]] = field(default_factory=dict)

    def upsert(self, uri: str, title: str, text: str, embedding: list[float]) -> str:
        chunk_id = f"{uri}#{uuid4().hex[:8]}"
        self.chunks.append(
            KnowledgeChunk(
                chunk_id=chunk_id,
                uri=uri,
                title=title,
                text=text,
                embedding=embedding,
            )
        )
        self._by_uri.setdefault(uri, []).append(chunk_id)
        return chunk_id

    def clear(self) -> None:
        self.chunks.clear()
        self._by_uri.clear()

    @property
    def source_count(self) -> int:
        return len(self._by_uri)

    def search(self, query_vector: list[float], top_k: int = 6) -> list[tuple[KnowledgeChunk, float]]:
        if not self.chunks:
            return []
        q = np.array(query_vector, dtype=np.float32)
        scores: list[tuple[KnowledgeChunk, float]] = []
        for chunk in self.chunks:
            v = np.array(chunk.embedding, dtype=np.float32)
            score = float(np.dot(q, v))
            scores.append((chunk, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
