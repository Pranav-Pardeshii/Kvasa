from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_env_variable_mapping_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    # Proof: APP_ENV does not map to Settings.environment because the field name is 'environment'
    # with prefix 'APP_', expecting APP_ENVIRONMENT.
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("APP_ENVIRONMENT", raising=False)
    settings = Settings(_env_file=None, database_url=None)
    assert settings.environment == "development"

    # Proof: APP_ENVIRONMENT correctly maps to Settings.environment and triggers production validation
    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    with pytest.raises(ValidationError, match="database_url is required"):
        Settings(_env_file=None, database_url=None)


def test_env_example_keys_match_settings() -> None:
    env_example_path = Path(__file__).resolve().parents[2] / ".env.example"
    assert env_example_path.exists(), f"{env_example_path} does not exist"

    lines = env_example_path.read_text(encoding="utf-8").splitlines()
    app_keys: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key.startswith("APP_"):
                app_keys.append(key)

    assert len(app_keys) > 0, "No APP_ keys found in .env.example"
    settings_fields = set(Settings.model_fields.keys())

    for key in app_keys:
        field_name = key[len("APP_") :].lower()
        assert field_name in settings_fields, (
            f"Key {key} from .env.example does not map to any Settings field (expected field: {field_name!r})"
        )


def test_env_example_contains_canonical_groq_keys() -> None:
    env_example_path = Path(__file__).resolve().parents[2] / ".env.example"
    content = env_example_path.read_text(encoding="utf-8")
    assert "APP_GROQ_API_KEY=" in content
    assert "APP_GROQ_LLM_MODEL=" in content
    assert "APP_GROQ_STT_MODEL=" in content
    assert "\nGROQ_API_KEY=" not in content
