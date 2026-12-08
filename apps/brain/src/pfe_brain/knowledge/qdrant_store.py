"""Optional Qdrant vector backend (REST). Falls back to in-memory via factory."""

from __future__ import annotations

import logging
from uuid import uuid4

import httpx
import numpy as np

from pfe_brain.knowledge.store import KnowledgeChunk, KnowledgeStore

logger = logging.getLogger(__name__)


class QdrantKnowledgeStore(KnowledgeStore):
    """KnowledgeStore that persists vectors in Qdrant when reachable."""

    def __init__(
        self,
        url: str,
        *,
        collection: str = "pfe_brain",
        dimension: int = 384,
        timeout_s: float = 3.0,
    ) -> None:
        super().__init__()
        self.base_url = url.rstrip("/")
        self.collection = collection
        self.dimension = dimension
        self.timeout_s = timeout_s

    @classmethod
    def try_connect(
        cls,
        url: str,
        *,
        collection: str = "pfe_brain",
        dimension: int = 384,
    ) -> QdrantKnowledgeStore | None:
        store = cls(url, collection=collection, dimension=dimension)
        if store.ping():
            store.ensure_collection()
            return store
        return None

    def ping(self) -> bool:
        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                resp = client.get(f"{self.base_url}/collections")
                resp.raise_for_status()
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Qdrant ping failed (%s): %s", self.base_url, exc)
            return False

    def ensure_collection(self) -> None:
        payload = {
            "vectors": {
                "size": self.dimension,
                "distance": "Cosine",
            }
        }
        with httpx.Client(timeout=self.timeout_s) as client:
            resp = client.put(f"{self.base_url}/collections/{self.collection}", json=payload)
            if resp.status_code not in (200, 201):
                # Collection may already exist
                if resp.status_code != 409:
                    resp.raise_for_status()

    def upsert(self, uri: str, title: str, text: str, embedding: list[float]) -> str:
        chunk_id = super().upsert(uri, title, text, embedding)
        point_id = chunk_id.replace("/", "_").replace("#", "_")
        body = {
            "points": [
                {
                    "id": point_id,
                    "vector": embedding,
                    "payload": {
                        "chunk_id": chunk_id,
                        "uri": uri,
                        "title": title,
                        "text": text,
                    },
                }
            ]
        }
        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                resp = client.put(
                    f"{self.base_url}/collections/{self.collection}/points",
                    params={"wait": "true"},
                    json=body,
                )
                resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Qdrant upsert failed for %s: %s", chunk_id, exc)
        return chunk_id

    def search(self, query_vector: list[float], top_k: int = 6) -> list[tuple[KnowledgeChunk, float]]:
        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                resp = client.post(
                    f"{self.base_url}/collections/{self.collection}/points/search",
                    json={"vector": query_vector, "limit": top_k, "with_payload": True},
                )
                resp.raise_for_status()
                hits = resp.json().get("result", [])
            results: list[tuple[KnowledgeChunk, float]] = []
            for hit in hits:
                payload = hit.get("payload") or {}
                chunk = KnowledgeChunk(
                    chunk_id=str(payload.get("chunk_id", uuid4().hex)),
                    uri=str(payload.get("uri", "")),
                    title=str(payload.get("title", "")),
                    text=str(payload.get("text", "")),
                    embedding=query_vector,
                )
                results.append((chunk, float(hit.get("score", 0.0))))
            if results:
                return results
        except Exception as exc:  # noqa: BLE001
            logger.warning("Qdrant search failed, using in-memory order: %s", exc)
        return super().search(query_vector, top_k=top_k)

    def clear(self) -> None:
        super().clear()
        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                client.post(
                    f"{self.base_url}/collections/{self.collection}/points/delete",
                    json={"filter": {"must": []}},
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Qdrant clear skipped: %s", exc)
