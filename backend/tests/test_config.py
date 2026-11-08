import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_config_requires_database_url() -> None:
    with pytest.raises(ValidationError, match="database_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url=None,
            cors_origins=["https://app.example.com"],
        )

    with pytest.raises(ValidationError, match="database_url is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="   ",
            cors_origins=["https://app.example.com"],
        )


def test_production_config_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError, match="cors_origins may not contain '\\*'"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            cors_origins=["*"],
        )

    with pytest.raises(ValidationError, match="cors_origins may not contain '\\*'"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
            cors_origins=["https://*.example.com"],
        )


def test_production_config_passes_with_valid_settings() -> None:
    settings = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql+asyncpg://user:pass@localhost:5432/app",
        cors_origins=["https://app.example.com"],
    )
    assert settings.environment == "production"
    assert settings.database_url == "postgresql+asyncpg://user:pass@localhost:5432/app"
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
