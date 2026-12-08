"""Lightweight post-retrieval reranker (FlashRank with graceful fallback)."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

logger = logging.getLogger(__name__)

_RANKING_MODEL = "ms-marco-TinyBERT-L-2-v2"
_ranker = None
_ranker_failed = False


@dataclass
class RankedPassage:
    text: str
    score: float
    meta: dict


def _get_ranker():
    """Lazy-load FlashRank; return None if the optional dep is missing."""
    global _ranker, _ranker_failed
    if _ranker_failed:
        return None
    if _ranker is not None:
        return _ranker
    try:
        from flashrank import Ranker  # type: ignore[import-untyped]

        _ranker = Ranker(model_name=_RANKING_MODEL, cache_dir=".flashrank_cache")
        logger.info("FlashRank loaded (%s)", _RANKING_MODEL)
        return _ranker
    except Exception as exc:  # noqa: BLE001
        _ranker_failed = True
        logger.warning("FlashRank unavailable — vector order retained (%s)", exc)
        return None


def rerank_passages(
    query: str,
    passages: list[tuple[str, float, dict]],
    top_n: int | None = None,
) -> tuple[list[RankedPassage], dict[str, float]]:
    """Rerank (text, vector_score, meta) passages.

    Returns ranked passages + timing dict with ``vector_ms`` / ``rerank_ms``.
    If FlashRank is unavailable, keeps the original vector order and scores.
    """
    timings = {"vector_ms": 0.0, "rerank_ms": 0.0}
    if not passages:
        return [], timings

    limit = top_n or len(passages)
    ranker = _get_ranker()
    if ranker is None:
        ranked = [
            RankedPassage(text=text, score=float(score), meta=meta)
            for text, score, meta in passages[:limit]
        ]
        return ranked, timings

    t0 = time.perf_counter()
    try:
        from flashrank import RerankRequest  # type: ignore[import-untyped]

        docs = [{"id": str(i), "text": text[:4000]} for i, (text, _, _) in enumerate(passages)]
        request = RerankRequest(query=query, passages=docs)
        results = ranker.rerank(request)
        timings["rerank_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        by_id = {str(i): (text, score, meta) for i, (text, score, meta) in enumerate(passages)}
        ranked: list[RankedPassage] = []
        for item in results[:limit]:
            key = str(item.get("id", ""))
            text, _vs, meta = by_id.get(key, ("", 0.0, {}))
            if not text:
                text = str(item.get("text", ""))
                meta = {}
            ranked.append(
                RankedPassage(
                    text=text,
                    score=float(item.get("score", 0.0)),
                    meta={**meta, "vector_score": by_id.get(key, ("", 0.0, {}))[1]},
                )
            )
        logger.info(
            "Rerank: %d → %d passages in %.1f ms (query=%r)",
            len(passages),
            len(ranked),
            timings["rerank_ms"],
            query[:60],
        )
        return ranked, timings
    except Exception as exc:  # noqa: BLE001
        timings["rerank_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        logger.warning("FlashRank rerank failed, falling back to vector order: %s", exc)
        ranked = [
            RankedPassage(text=text, score=float(score), meta=meta)
            for text, score, meta in passages[:limit]
        ]
        return ranked, timings
