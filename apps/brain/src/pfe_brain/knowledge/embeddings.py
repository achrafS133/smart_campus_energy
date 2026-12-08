from __future__ import annotations

import logging

import numpy as np

from pfe_brain.config import Settings, get_settings, secret_is_real

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._model = None
        self._nvidia_client = None
        self._use_nvidia = self._nvidia_configured()

    def _nvidia_configured(self) -> bool:
        return secret_is_real(self._settings.nvidia_embed_api_key, prefix="nvapi-")

    @property
    def backend(self) -> str:
        if self._use_nvidia:
            return self._settings.nvidia_embed_model
        return self._settings.embedding_model

    @property
    def dimension(self) -> int:
        if self._use_nvidia:
            return self._settings.nvidia_embed_dimension
        return self._settings.embedding_dimension

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self._settings.embedding_model)
                logger.info("Loaded embedding model: %s", self._settings.embedding_model)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Embedding fallback (hash): %s", exc)
                self._model = "fallback"
        return self._model

    def _get_nvidia_client(self):
        if self._nvidia_client is None:
            from openai import OpenAI

            self._nvidia_client = OpenAI(
                api_key=self._settings.nvidia_embed_api_key,
                base_url=self._settings.nvidia_base_url,
            )
        return self._nvidia_client

    def _embed_nvidia(self, texts: list[str], *, input_type: str) -> list[list[float]] | None:
        try:
            client = self._get_nvidia_client()
            response = client.embeddings.create(
                model=self._settings.nvidia_embed_model,
                input=texts,
                extra_body={"input_type": input_type},
            )
            return [item.embedding for item in response.data]
        except Exception as exc:  # noqa: BLE001
            logger.warning("NVIDIA embed failed, falling back to MiniLM: %s", exc)
            self._use_nvidia = False
            return None

    def embed(self, texts: list[str], *, input_type: str = "passage") -> list[list[float]]:
        if self._use_nvidia:
            vectors = self._embed_nvidia(texts, input_type=input_type)
            if vectors is not None:
                return vectors

        model = self._load_model()
        if model == "fallback":
            return [self._hash_embed(t) for t in texts]
        vectors = model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def embed_query(self, query: str) -> list[float]:
        return self.embed([query], input_type="query")[0]

    def embed_passage(self, text: str) -> list[float]:
        return self.embed([text], input_type="passage")[0]

    def _hash_embed(self, text: str) -> list[float]:
        dim = self.dimension
        rng = np.random.default_rng(abs(hash(text)) % (2**32))
        vec = rng.normal(size=dim)
        return (vec / np.linalg.norm(vec)).tolist()
