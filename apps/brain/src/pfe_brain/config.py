from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _detect_pfe_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "README.md").exists() and (parent / "deliverables").exists():
            return parent
    return here.parents[4]


_PLACEHOLDER_SECRET_MARKERS = ("your-key", "changeme", "placeholder", "not-set", "xxx")


def secret_is_real(value: str, *, prefix: str | None = None, min_length: int = 24) -> bool:
    """Reject empty, too-short, or template API keys from .env examples."""
    key = (value or "").strip()
    if len(key) < min_length:
        return False
    lower = key.lower()
    if any(marker in lower for marker in _PLACEHOLDER_SECRET_MARKERS):
        return False
    if prefix and not key.startswith(prefix):
        return False
    return True


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "pfe-brain"
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8091

    pfe_root: str = ""

    llm_provider: str = "nvidia"
    llm_model: str = "nvidia/nemotron-3-ultra-550b-a55b"
    llm_temperature: float = 0.3
    llm_top_p: float | None = None
    llm_max_tokens: int = 8192

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "http://localhost:8091"
    openrouter_app_name: str = "Campus Energy Advisor"

    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_embed_api_key: str = ""
    nvidia_safety_api_key: str = ""
    nvidia_embed_model: str = "nvidia/nemotron-3-embed-1b"
    nvidia_safety_model: str = "nvidia/nemotron-3.5-content-safety"
    nvidia_embed_dimension: int = 2048

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_api_key: str = "ollama"
    ollama_model: str = "llama3.2"

    retrieval_top_k: int = 6
    retrieval_rerank: bool = True
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    context_token_budget: int = 6000

    # Tool / closed-loop integrations (also readable via os.environ in tools.actions)
    ml_api_url: str = "http://localhost:8000"
    slack_webhook_url: str = ""
    gitlab_url: str = "https://gitlab.com"
    gitlab_project_id: str = ""
    gitlab_trigger_token: str = ""
    notion_api_key: str = ""
    notion_parent_page_id: str = ""

    energy_tariff_mad_per_kwh: float = 1.10
    optimization_savings_pct: float = 8.0

    @property
    def repo_root(self) -> Path:
        if self.pfe_root:
            return Path(self.pfe_root).resolve()
        return _detect_pfe_root()

    def llm_request_options(self) -> dict[str, float | int]:
        opts: dict[str, float | int] = {
            "temperature": self.llm_temperature,
            "max_tokens": self.llm_max_tokens,
        }
        if self.llm_top_p is not None:
            opts["top_p"] = self.llm_top_p
        return opts

    @property
    def active_llm_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        if self.llm_provider.lower() == "ollama":
            return self.ollama_model
        return "gpt-4o-mini"

    @property
    def nvidia_embed_configured(self) -> bool:
        return secret_is_real(self.nvidia_embed_api_key, prefix="nvapi-")

    @property
    def nvidia_safety_configured(self) -> bool:
        return secret_is_real(self.nvidia_safety_api_key, prefix="nvapi-")

    @property
    def effective_embedding_dimension(self) -> int:
        if self.nvidia_embed_configured:
            return self.nvidia_embed_dimension
        return self.embedding_dimension

    @property
    def llm_configured(self) -> bool:
        provider = self.llm_provider.lower()
        if provider == "nvidia":
            return secret_is_real(self.nvidia_api_key, prefix="nvapi-")
        if provider == "openrouter":
            return secret_is_real(self.openrouter_api_key, prefix="sk-or-v1-")
        if provider == "ollama":
            return True
        return secret_is_real(self.openai_api_key, prefix="sk-", min_length=20)


@lru_cache
def get_settings() -> Settings:
    return Settings()
