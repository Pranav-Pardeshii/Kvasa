import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_config_requires_database_url() -> None:
    with pytest.raises(ValidationError, match="database_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url=None,
            supabase_url="https://example.supabase.co",
            groq_api_key="gsk-test-key",
            cors_origins=["https://app.example.com"],
        )

    with pytest.raises(ValidationError, match="database_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="   ",
            supabase_url="https://example.supabase.co",
            groq_api_key="gsk-test-key",
            cors_origins=["https://app.example.com"],
        )


def test_production_config_requires_supabase_url() -> None:
    with pytest.raises(ValidationError, match="supabase_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url=None,
            groq_api_key="gsk-test-key",
            cors_origins=["https://app.example.com"],
        )

    with pytest.raises(ValidationError, match="supabase_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url="   ",
            groq_api_key="gsk-test-key",
            cors_origins=["https://app.example.com"],
        )


def test_production_config_requires_groq_api_key() -> None:
    with pytest.raises(ValidationError, match="groq_api_key is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url="https://example.supabase.co",
            groq_api_key=None,
            cors_origins=["https://app.example.com"],
        )

    with pytest.raises(ValidationError, match="groq_api_key is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url="https://example.supabase.co",
            groq_api_key="   ",
            cors_origins=["https://app.example.com"],
        )


def test_production_config_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError, match="cors_origins may not contain '\\*'"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url="https://example.supabase.co",
            groq_api_key="gsk-test-key",
            cors_origins=["*"],
        )

    with pytest.raises(ValidationError, match="cors_origins may not contain '\\*'"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            supabase_url="https://example.supabase.co",
            groq_api_key="gsk-test-key",
            cors_origins=["https://*.example.com"],
        )


def test_production_config_passes_with_valid_settings() -> None:
    settings = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
        supabase_url="https://example.supabase.co",
        groq_api_key="gsk-test-key",
        cors_origins=["https://app.example.com"],
    )
    assert settings.environment == "production"
    assert settings.database_url == "postgresql+asyncpg://user:pass@localhost:5432/app"
    assert settings.supabase_url == "https://example.supabase.co"
    assert settings.groq_api_key == "gsk-test-key"
    assert settings.cors_origins == ["https://app.example.com"]


def test_non_production_config_allows_empty_database_and_wildcard_cors() -> None:
    dev_settings = Settings(
        _env_file=None,
        environment="development",
        database_url=None,
        cors_origins=["*"],
    )
    assert dev_settings.environment == "development"
    assert dev_settings.database_url is None
    assert dev_settings.cors_origins == ["*"]


def test_groq_api_key_validator_cleans_quotes_and_whitespace() -> None:
    settings = Settings(_env_file=None, groq_api_key='  "gsk-12345"  ')
    assert settings.groq_api_key == "gsk-12345"

    settings_single_quotes = Settings(_env_file=None, groq_api_key="  'gsk-67890'  ")
    assert settings_single_quotes.groq_api_key == "gsk-67890"

    settings_empty = Settings(_env_file=None, groq_api_key="   ")
    assert settings_empty.groq_api_key is None

    settings_quotes_only = Settings(_env_file=None, groq_api_key='""')
    assert settings_quotes_only.groq_api_key is None

    settings_none = Settings(_env_file=None, groq_api_key=None)
    assert settings_none.groq_api_key is None
