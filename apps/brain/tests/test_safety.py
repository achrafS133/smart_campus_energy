from pfe_brain.config import Settings
from pfe_brain.llm.safety import REFUSAL_FR, safety_configured


def test_safety_not_configured_with_placeholder():
    settings = Settings(nvidia_safety_api_key="nvapi-your-key-here")
    assert safety_configured(settings) is False


def test_refusal_message_french():
    assert "modération" in REFUSAL_FR.lower()
