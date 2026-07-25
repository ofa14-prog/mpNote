"""Application configuration, loaded from environment variables / ``.env``."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Default OpenAI-compatible base URLs per provider.
PROVIDER_BASE_URLS: dict[str, str] = {
    "openrouter": "https://openrouter.ai/api/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
    "openai": "https://api.openai.com/v1",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- LLM ---
    llm_provider: str = Field(default="openrouter")
    llm_model: str = Field(default="meta-llama/llama-3.3-70b-instruct")
    llm_base_url: str = Field(default="")
    openrouter_api_key: str = Field(default="")
    nvidia_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")

    # --- Semantic search (optional) ---
    # Blends embedding similarity with keyword search. Uses the same provider
    # credentials/base URL as the LLM unless overridden.
    enable_semantic_search: bool = Field(default=False)
    embedding_model: str = Field(default="openai/text-embedding-3-small")

    # --- Speech-to-text (optional, Milestone 2) ---
    # Requires the 'stt' extra (faster-whisper) and ffmpeg on the host.
    enable_stt: bool = Field(default=False)
    whisper_model: str = Field(default="base")
    whisper_device: str = Field(default="cpu")
    whisper_compute_type: str = Field(default="int8")

    # --- Visual keyframes (optional, Milestone 3) ---
    # Requires the 'visuals' extra (opencv-python-headless) and ffmpeg.
    enable_visuals: bool = Field(default=False)
    visuals_sample_interval: float = Field(default=4.0)
    visuals_max_frames: int = Field(default=8)
    visuals_min_sharpness: float = Field(default=100.0)
    visuals_max_resolution: int = Field(default=480)

    # --- Storage ---
    redis_url: str = Field(default="")

    # --- Server ---
    worker_host: str = Field(default="0.0.0.0")
    worker_port: int = Field(default=8000)
    cors_origins: str = Field(default="http://localhost:3000")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_base_url(self) -> str:
        if self.llm_base_url:
            return self.llm_base_url
        return PROVIDER_BASE_URLS.get(self.llm_provider, PROVIDER_BASE_URLS["openrouter"])

    @property
    def resolved_api_key(self) -> str:
        keys = {
            "openrouter": self.openrouter_api_key,
            "nvidia": self.nvidia_api_key,
            "openai": self.openai_api_key,
        }
        return keys.get(self.llm_provider, "")


@lru_cache
def get_settings() -> Settings:
    return Settings()
