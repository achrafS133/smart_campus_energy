"""Shared LLM failover: cloud provider → Ollama local on retriable errors."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI

from pfe_brain.config import Settings

logger = logging.getLogger(__name__)

_FAILOVER_SUFFIX = "\n\n_(Réponse via Ollama — failover automatique)_"


def is_retriable_llm_error(exc: Exception) -> bool:
    """True for auth, network, or rate-limit failures worth retrying on Ollama."""
    msg = str(exc).lower()
    type_name = type(exc).__name__.lower()
    if any(
        token in msg
        for token in (
            "401",
            "403",
            "unauthorized",
            "authentication",
            "api key",
            "invalid_api_key",
            "forbidden",
        )
    ):
        return True
    if any(token in msg for token in ("connection", "timeout", "connect", "network", "unreachable")):
        return True
    if "rate" in msg and "limit" in msg:
        return True
    return "apiconnectionerror" in type_name or "authenticationerror" in type_name


def should_failover_to_ollama(settings: Settings) -> bool:
    if not settings.llm_failover_to_ollama:
        return False
    return settings.llm_provider.lower() in ("nvidia", "openrouter", "openai")


def build_ollama_openai_client(settings: Settings) -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.ollama_api_key,
        base_url=settings.ollama_base_url,
    )


def build_ollama_langchain(settings: Settings) -> ChatOpenAI:
    opts = settings.llm_request_options()
    return ChatOpenAI(
        model=settings.ollama_model,
        api_key=settings.ollama_api_key or "ollama",
        base_url=settings.ollama_base_url,
        **opts,
    )


async def complete_openai_with_ollama_failover(
    settings: Settings,
    *,
    client: AsyncOpenAI,
    model: str,
    messages: list[dict[str, str]],
    request_options: dict[str, float | int],
) -> str:
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            **request_options,
        )
        return (response.choices[0].message.content or "").strip()
    except Exception as exc:  # noqa: BLE001
        if not (should_failover_to_ollama(settings) and is_retriable_llm_error(exc)):
            raise
        logger.warning("Primary LLM failed (%s), failing over to Ollama", exc)
        ollama = build_ollama_openai_client(settings)
        response = await ollama.chat.completions.create(
            model=settings.ollama_model,
            messages=messages,
            **request_options,
        )
        text = (response.choices[0].message.content or "").strip()
        return text + _FAILOVER_SUFFIX


async def stream_openai_with_ollama_failover(
    settings: Settings,
    *,
    client: AsyncOpenAI,
    model: str,
    messages: list[dict[str, str]],
    request_options: dict[str, float | int],
) -> AsyncIterator[str]:
    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True,
            **request_options,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
        return
    except Exception as exc:  # noqa: BLE001
        if not (should_failover_to_ollama(settings) and is_retriable_llm_error(exc)):
            raise
        logger.warning("Primary LLM stream failed (%s), failing over to Ollama", exc)
        ollama = build_ollama_openai_client(settings)
        stream = await ollama.chat.completions.create(
            model=settings.ollama_model,
            messages=messages,
            stream=True,
            **request_options,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
        yield _FAILOVER_SUFFIX


async def invoke_langchain_with_ollama_failover(
    settings: Settings,
    *,
    build_primary: Callable[[], ChatOpenAI],
    messages: list[BaseMessage],
) -> str:
    try:
        llm = build_primary()
        response = await llm.ainvoke(messages)
        return str(response.content).strip()
    except Exception as exc:  # noqa: BLE001
        if not (should_failover_to_ollama(settings) and is_retriable_llm_error(exc)):
            raise
        logger.warning("Planner LLM failed (%s), failing over to Ollama", exc)
        ollama = build_ollama_langchain(settings)
        response = await ollama.ainvoke(messages)
        return str(response.content).strip() + _FAILOVER_SUFFIX
