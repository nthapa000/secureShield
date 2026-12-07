"""App settings, read from environment variables (names listed in .env.example)."""

from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration in one place; business numbers live in data/seed, not here."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    cors_origins: str = "http://localhost:5173"
    database_url: str = "postgresql+psycopg://secureshield:secureshield@db:5432/secureshield"
    # Demo "today" (MAIN_PLAN 8.2); empty means use the real date.
    demo_today: date | None = date(2026, 11, 25)

    jwt_secret: str = "dev-only-jwt-secret-change-me-0123456789"
    jwt_ttl_minutes: int = 60
    pan_encryption_secret: str = "dev-only-pan-encryption"
    pan_hash_secret: str = "dev-only-pan-hash"
    upload_dir: str = "data/uploads"
    # Folder holding dataset, knowledge and seed: ./data in Docker, ../data when run from backend/.
    data_dir: str = "data" if Path("data/dataset").is_dir() else "../data"

    # LLM settings (AGENTS.md 3c): provider is fake, anthropic or down.
    llm_provider: str = "fake"
    llm_api_key: str = ""
    llm_model: str = "claude-opus-5-5"
    llm_model_small: str = "claude-haiku-5-5"
    llm_max_tokens: int = 400
    llm_timeout_seconds: float = 8.0
    # Model prices in USD per million tokens (set from the provider's price list).
    llm_price_in_small_per_mtok: float = 1.0
    llm_price_out_small_per_mtok: float = 5.0
    llm_price_in_mid_per_mtok: float = 5.0
    llm_price_out_mid_per_mtok: float = 25.0
    llm_daily_budget_usd: float = 2.0
    ai_rate_limit_per_min: int = 10
    ai_daily_tokens_per_user: int = 20000

    # Retrieval thresholds (MAIN_PLAN 12a.6).
    knowledge_min_threshold: float = 0.65
    knowledge_high_threshold: float = 0.80


# One cached Settings object per process.
@lru_cache
def get_settings() -> Settings:
    """Return the cached settings."""
    return Settings()
