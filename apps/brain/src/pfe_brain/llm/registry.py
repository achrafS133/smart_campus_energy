from __future__ import annotations

from dataclasses import dataclass

from pfe_brain.config import Settings, secret_is_real


@dataclass(frozen=True)
class ModelPreset:
    id: str
    title: str
    provider: str
    model: str
    description: str
    temperature: float = 0.3
    top_p: float | None = None
    badge: str = ""


MODEL_PRESETS: tuple[ModelPreset, ...] = (
    ModelPreset(
        id="nvidia-nemotron-ultra",
        title="NVIDIA Nemotron 3 Ultra",
        provider="nvidia",
        model="nvidia/nemotron-3-ultra-550b-a55b",
        description="Meilleur raisonnement multi-agent.",
        badge="Best",
    ),
    ModelPreset(
        id="ollama-llama32",
        title="Ollama Llama 3.2",
        provider="ollama",
        model="llama3.2",
        description="Local gratuit. Requiert ollama serve.",
        badge="Local",
    ),
)

_PRESET_BY_ID = {p.id: p for p in MODEL_PRESETS}


def get_preset(preset_id: str) -> ModelPreset | None:
    return _PRESET_BY_ID.get(preset_id)


def preset_available(settings: Settings, preset: ModelPreset) -> bool:
    provider = preset.provider.lower()
    if provider == "nvidia":
        return secret_is_real(settings.nvidia_api_key, prefix="nvapi-")
    if provider == "openrouter":
        return secret_is_real(settings.openrouter_api_key, prefix="sk-or-v1-")
    if provider == "ollama":
        return True
    return secret_is_real(settings.openai_api_key, prefix="sk-", min_length=20)


def apply_preset(settings: Settings, preset: ModelPreset) -> Settings:
    updates: dict = {
        "llm_provider": preset.provider,
        "llm_model": preset.model,
        "llm_temperature": preset.temperature,
        "llm_top_p": preset.top_p,
    }
    return settings.model_copy(update=updates)


def match_preset_id(settings: Settings) -> str:
    provider = settings.llm_provider.lower()
    model = settings.active_llm_model
    for preset in MODEL_PRESETS:
        if preset.provider == provider and preset.model == model:
            return preset.id
    return MODEL_PRESETS[0].id
