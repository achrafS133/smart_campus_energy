from __future__ import annotations

import logging
from typing import AsyncIterator

from openai import AsyncOpenAI

from pfe_brain.config import Settings, get_settings
from pfe_brain.llm.safety import check_prompt_safety

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_FR = """Vous etes l'assistant enterprise **Campus Energy Advisor** pour le projet Smart Campus Energy (PFE, UMI/UM6P 2025-2026).

Mission : fournir des analyses professionnelles, factuelles et citees pour un jury academique, un encadrant ou un comite technique.

Directives :
1. Repondez exclusivement a partir des preuves documentaires fournies.
2. Signalez explicitement toute lacune d'information ; n'inventez aucun chiffre.
3. Structure : Contexte | Analyse | Conclusion.
4. Citez les sources [1], [2] pour chaque affirmation cle.
5. Metriques ML : precision MAPE, baseline Persistence, justification XGBoost production.
6. Precisez que les donnees campus proviennent d'un jumeau numerique ASHRAE.
7. Registre formel, corporate, sans emoji ni langage familier.
8. Langue : francais par defaut."""

SYSTEM_PROMPT_EN = """You are **PFE Brain**, the expert assistant for the Smart Campus Energy thesis project.

Answer only from the provided evidence. Cite sources as [1], [2]. Note the campus data is a digital twin (ASHRAE), not live meters."""


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = self._build_client()

    def _build_client(self) -> AsyncOpenAI:
        provider = self.settings.llm_provider.lower()
        if provider == "nvidia":
            return AsyncOpenAI(
                api_key=self.settings.nvidia_api_key or "not-set",
                base_url=self.settings.nvidia_base_url,
            )
        if provider == "ollama":
            return AsyncOpenAI(
                api_key=self.settings.ollama_api_key,
                base_url=self.settings.ollama_base_url,
            )
        if provider == "openrouter":
            return AsyncOpenAI(
                api_key=self.settings.openrouter_api_key or "not-set",
                base_url=self.settings.openrouter_base_url,
                default_headers={
                    "HTTP-Referer": self.settings.openrouter_site_url,
                    "X-Title": self.settings.openrouter_app_name,
                },
            )
        return AsyncOpenAI(
            api_key=self.settings.openai_api_key or "not-set",
            base_url=self.settings.openai_base_url,
        )

    def _system_prompt(self, language: str) -> str:
        return SYSTEM_PROMPT_EN if language.lower().startswith("en") else SYSTEM_PROMPT_FR

    async def complete(
        self,
        user_message: str,
        context: str,
        history: list[dict[str, str]] | None = None,
        language: str = "fr",
    ) -> str:
        safe, refusal = await check_prompt_safety(user_message, self.settings)
        if not safe and refusal:
            return refusal

        if not self.settings.llm_configured:
            return self._fallback_answer(user_message, context)

        messages: list[dict[str, str]] = [
            {"role": "system", "content": self._system_prompt(language)},
        ]
        if history:
            messages.extend(history[-6:])
        messages.append(
            {
                "role": "user",
                "content": f"## Contexte documentaire\n\n{context}\n\n## Question\n\n{user_message}",
            }
        )

        try:
            response = await self._client.chat.completions.create(
                model=self.settings.active_llm_model,
                messages=messages,
                **self.settings.llm_request_options(),
            )
            return (response.choices[0].message.content or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM error: %s", exc)
            return self._fallback_answer(user_message, context, error=str(exc))

    async def stream(
        self,
        user_message: str,
        context: str,
        history: list[dict[str, str]] | None = None,
        language: str = "fr",
    ) -> AsyncIterator[str]:
        safe, refusal = await check_prompt_safety(user_message, self.settings)
        if not safe and refusal:
            yield refusal
            return

        if not self.settings.llm_configured:
            yield self._fallback_answer(user_message, context)
            return

        messages: list[dict[str, str]] = [
            {"role": "system", "content": self._system_prompt(language)},
        ]
        if history:
            messages.extend(history[-6:])
        messages.append(
            {
                "role": "user",
                "content": f"## Contexte documentaire\n\n{context}\n\n## Question\n\n{user_message}",
            }
        )

        try:
            stream = await self._client.chat.completions.create(
                model=self.settings.active_llm_model,
                messages=messages,
                stream=True,
                **self.settings.llm_request_options(),
            )
            async for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as exc:  # noqa: BLE001
            logger.exception("LLM stream error: %s", exc)
            yield self._fallback_answer(user_message, context, error=str(exc))

    def _fallback_answer(self, query: str, context: str, error: str | None = None) -> str:
        header = (
            "Mode hors-ligne : configurez NVIDIA_API_KEY dans .env pour la synthese LLM.\n\n"
            if not error
            else f"Erreur LLM : {error}\n\n"
        )
        if not context.strip():
            return (
                header
                + "Aucun document indexé. Lancez `pfe-brain-seed` ou redémarrez l'API pour charger la base de connaissances."
            )
        return (
            header
            + f"**Question :** {query}\n\n"
            + "**Extraits pertinents du projet :**\n\n"
            + context[:4000]
        )
