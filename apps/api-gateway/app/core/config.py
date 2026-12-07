from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[4]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(ROOT / ".env", ROOT / ".env.local"), extra="ignore")

    app_name: str = "GitPulse API"
    database_url: str = "sqlite:///./gitpulse_metadata.db"
    cors_origins: str = "http://localhost:3000"

    # GitHub works without a token for public repositories, but the rate limit is lower.
    github_token: str | None = None

    # Local mode is the default. It requires no Redis, Celery, Qdrant, Docker, or WSL.
    task_backend: str = "local"          # local | celery
    vector_backend: str = "local"        # local | qdrant

    # Optional external-infrastructure settings. Only used when the corresponding
    # backend above is explicitly selected.
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None

    # LLM provider. A provider/key is only required for Code Chat answers,
    # AI Deep Review and AI Repository Summary. Structural analysis works without it.
    llm_provider: str | None = None
    llm_model: str | None = None
    openai_api_key: str | None = None
    groq_api_key: str | None = None
    openrouter_api_key: str | None = None
    deepseek_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"

    # Local hashing is deterministic, private and key-free. sentence_transformers
    # and OpenAI embeddings remain available as opt-in alternatives.
    embedding_provider: str = "local_hashing"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    max_repo_files: int = 700
    max_file_bytes: int = 400_000
    max_index_files: int = 260
    max_total_source_bytes: int = 14_000_000

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def llm_key_name(self) -> str | None:
        p = (self.llm_provider or "").lower()
        return {
            "openai": "OPENAI_API_KEY",
            "groq": "GROQ_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
            "deepseek": "DEEPSEEK_API_KEY",
            "ollama": None,
        }.get(p)

    @property
    def llm_configured(self) -> bool:
        p = (self.llm_provider or "").lower()
        if not p:
            return False
        if p == "ollama":
            return True
        value = {
            "openai": self.openai_api_key,
            "groq": self.groq_api_key,
            "openrouter": self.openrouter_api_key,
            "deepseek": self.deepseek_api_key,
        }.get(p)
        return bool(value)

@lru_cache
def get_settings() -> Settings:
    return Settings()
