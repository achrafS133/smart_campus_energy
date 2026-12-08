from pfe_brain.config import Settings, secret_is_real
from pfe_brain.llm.registry import MODEL_PRESETS, preset_available, get_preset


def test_placeholder_nvidia_key_not_available():
    settings = Settings(nvidia_api_key="nvapi-your-key-here")
    preset = get_preset("nvidia-nemotron-ultra")
    assert preset is not None
    assert preset_available(settings, preset) is False


def test_real_nvidia_key_shape():
    assert secret_is_real("nvapi-" + "a" * 40, prefix="nvapi-") is True
    assert secret_is_real("nvapi-your-key-here", prefix="nvapi-") is False


def test_public_catalog_is_ollama_and_nemotron_only():
    ids = {p.id for p in MODEL_PRESETS}
    assert ids == {"nvidia-nemotron-ultra", "ollama-llama32"}
    assert get_preset("nvidia-minimax-m3") is None
    assert get_preset("openai-gpt4o-mini") is None
