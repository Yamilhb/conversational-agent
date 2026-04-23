from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Centralised configuration loaded from environment variables or a .env file.

    All external API keys and tunable parameters live here.
    Never hardcode secrets in application or domain code.
    Pydantic-settings validates and type-coerces every value at startup.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Server ────────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000

    # ── Deepgram ──────────────────────────────────────────────────────────────
    deepgram_api_key: str
    # "flux-general-multi" supports EN + ES (and other languages); use "flux-general-en" for English-only
    deepgram_model: str = "flux-general-multi"
    # "multi" enables automatic language detection in Deepgram
    deepgram_language: str = "multi"

    # ── LLM (OpenAI-compatible) ───────────────────────────────────────────────
    openai_api_key: str
    openai_model: str
    # Allows swapping to any OpenAI-compatible provider without code changes
    openai_base_url: str = "https://api.openai.com/v1"

    # ── Prompts ───────────────────────────────────────────────────────────────
    # Path to the directory containing prompt .txt files, relative to project root
    prompts_dir: str = "prompts"

    # ── Development ───────────────────────────────────────────────────────────
    # Set RELOAD=true to enable uvicorn hot-reload (development only)
    reload: bool = False


@lru_cache
def get_settings() -> Settings:
    """
    Return a cached singleton of the application settings.

    The lru_cache ensures the .env file is parsed only once across the process
    lifetime, making repeated calls free.
    """
    return Settings()
