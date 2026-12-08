from __future__ import annotations

import logging

from openai import AsyncOpenAI

from pfe_brain.config import Settings, secret_is_real

logger = logging.getLogger(__name__)

REFUSAL_FR = (
    "Je ne peux pas traiter cette demande, car elle ne respecte pas nos règles "
    "de modération de contenu. Merci de reformuler votre question dans un cadre "
    "professionnel lié au projet Smart Campus Energy."
)


def safety_configured(settings: Settings) -> bool:
    return secret_is_real(settings.nvidia_safety_api_key, prefix="nvapi-")


def _is_safe_label(content: str) -> bool:
    text = (content or "").strip().lower()
    if not text:
        return True
    for line in text.splitlines():
        if line.startswith("user safety:"):
            return "unsafe" not in line
    if "user safety: unsafe" in text:
        return False
    return True


async def check_prompt_safety(query: str, settings: Settings) -> tuple[bool, str | None]:
    """Return (is_safe, refusal_message). Skips gracefully when key missing or API fails."""
    if not safety_configured(settings):
        return True, None

    try:
        client = AsyncOpenAI(
            api_key=settings.nvidia_safety_api_key,
            base_url=settings.nvidia_base_url,
        )
        response = await client.chat.completions.create(
            model=settings.nvidia_safety_model,
            messages=[{"role": "user", "content": query}],
            max_tokens=100,
            temperature=0.01,
            top_p=0.95,
            extra_body={
                "chat_template_kwargs": {"request_categories": "/no_categories"},
            },
        )
        content = (response.choices[0].message.content or "").strip()
        if _is_safe_label(content):
            return True, None
        logger.info("Content safety blocked user prompt")
        return False, REFUSAL_FR
    except Exception as exc:  # noqa: BLE001
        logger.warning("Content safety check skipped: %s", exc)
        return True, None
