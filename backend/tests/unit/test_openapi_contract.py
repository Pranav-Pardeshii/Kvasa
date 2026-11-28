import json
from pathlib import Path

from app.core.config import Settings
from app.main import create_app

EXPECTED_PATHS = [
    "/api/v1/health/live",
    "/api/v1/health/ready",
    "/api/v1/sources/curated",
    "/api/v1/sources",
    "/api/v1/sources/{source_id}",
    "/api/v1/sessions",
    "/api/v1/sessions/profile",
    "/api/v1/sessions/{session_id}",
    "/api/v1/sessions/{session_id}/nudge",
    "/api/v1/sessions/{session_id}/turns",
    "/api/v1/sessions/{session_id}/voice-turns",
    "/api/v1/sessions/{session_id}/evaluate",
    "/api/v1/graph",
    "/api/v1/graph/nodes/{node_id}",
]


def test_openapi_schema_drift() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    schema_file = repo_root / "frontend" / "openapi" / "openapi.json"

    assert schema_file.exists(), (
        f"Committed OpenAPI schema not found at {schema_file}. "
        "Run `uv run --locked python scripts/export_openapi.py` from backend/ to generate it."
    )

    committed_schema = json.loads(schema_file.read_text(encoding="utf-8"))

    deterministic_settings = Settings(
        project_name="Kvasa",
        environment="development",
        database_url=None,
        test_database_url=None,
        cors_origins=["http://localhost:5173"],
        supabase_url=None,
        groq_api_key=None,
    )
    live_schema = create_app(deterministic_settings).openapi()

    assert committed_schema == live_schema, (
        "Committed frontend/openapi/openapi.json has drifted from live OpenAPI schema. "
        "Run `uv run --locked python scripts/export_openapi.py` from backend/ to regenerate."
    )


def test_openapi_expected_paths_and_components() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    schema_file = repo_root / "frontend" / "openapi" / "openapi.json"
    assert schema_file.exists()

    schema = json.loads(schema_file.read_text(encoding="utf-8"))
    paths = schema.get("paths", {})

    for expected_path in EXPECTED_PATHS:
        assert expected_path in paths, (
            f"Expected route path '{expected_path}' missing from OpenAPI schema."
        )

    components = schema.get("components", {})
    schemas = components.get("schemas", {})
    assert "ProblemDetails" in schemas, (
        "ProblemDetails schema missing from components.schemas in OpenAPI."
    )
