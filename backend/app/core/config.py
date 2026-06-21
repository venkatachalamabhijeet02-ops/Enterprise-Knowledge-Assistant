"""
Application settings loaded from environment variables.

Uses pydantic-settings (similar to a typed .env reader in Node).
All services read settings via `get_settings()` — never os.environ directly.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Database (Phase 1) ---
    database_url: str = (
        "postgresql://eka_user:eka_pass@localhost:5432/eka_db"
    )

    # --- CORS (Phase 1) ---
    # Comma-separated string in .env, parsed to a list below.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- JWT (Phase 2 — placeholders now) ---
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # --- File uploads (Phase 3) ---
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10

    # --- GenAI (Phase 4 — embeddings + vector store) ---
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"
    chroma_persist_dir: str = "./chroma_data"
    chunk_size: int = 1000
    chunk_overlap: int = 200

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @field_validator("cors_origins", mode="before")
    @classmethod
    def strip_cors(cls, value: str) -> str:
        return value if value else "http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        """Split CORS_ORIGINS into a list for FastAPI middleware."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance (one per process)."""
    return Settings()
