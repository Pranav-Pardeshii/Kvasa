from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    project_name: str = "Kvasa"
    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    database_url: str | None = None
    test_database_url: str | None = None
    cors_origins: list[str] = ["http://localhost:5173"]
    supabase_url: str | None = None
    supabase_jwt_audience: str = "authenticated"
    groq_api_key: str | None = None
    groq_llm_model: str = "llama-3.3-70b-versatile"
    groq_director_model: str = "llama-3.1-8b-instant"
    groq_stt_model: str = "whisper-large-v3-turbo"
    jina_reader_base_url: str = "https://r.jina.ai"
    ai_rate_limit_requests: int = 20
    ai_rate_limit_window_seconds: int = 60

    @field_validator("groq_api_key")
    @classmethod
    def validate_groq_api_key(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().strip("'\"").strip()
        return cleaned if cleaned else None

    @model_validator(mode="after")
    def validate_production_configuration(self) -> "Settings":
        if self.environment == "production":
            if not self.database_url or not self.database_url.strip():
                raise ValueError("database_url is required when environment is 'production'.")
            if not self.supabase_url or not self.supabase_url.strip():
                raise ValueError("supabase_url is required when environment is 'production'.")
            if not self.groq_api_key or not self.groq_api_key.strip():
                raise ValueError("groq_api_key is required when environment is 'production'.")
            if any("*" in origin for origin in self.cors_origins):
                raise ValueError(
                    "cors_origins may not contain '*' when environment is 'production'."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
