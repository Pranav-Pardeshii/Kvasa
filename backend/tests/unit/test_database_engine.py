"""Unit tests for database engine pool defaults and transaction pooler compatibility."""

from typing import Any
from unittest.mock import patch

from app.infrastructure.database.session import create_database_engine


def test_create_database_engine_sets_pool_defaults_for_direct_postgres() -> None:
    with patch("app.infrastructure.database.session.create_async_engine") as mock_create:
        create_database_engine(
            "postgresql+asyncpg://user:pass@db.example.com:5432/kvasa?ssl=require"
        )

    mock_create.assert_called_once()
    args, kwargs = mock_create.call_args
    assert args[0].render_as_string(hide_password=False) == (
        "postgresql+asyncpg://user:pass@db.example.com:5432/kvasa?ssl=require"
    )
    assert kwargs["pool_size"] == 5
    assert kwargs["max_overflow"] == 10
    assert kwargs["pool_recycle"] == 300
    assert kwargs["pool_pre_ping"] is True
    assert kwargs["connect_args"] == {}


def test_create_database_engine_disables_statement_cache_on_port_6543() -> None:
    with patch("app.infrastructure.database.session.create_async_engine") as mock_create:
        create_database_engine(
            "postgresql+asyncpg://user:pass@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
        )

    _args, kwargs = mock_create.call_args
    assert kwargs["connect_args"] == {"statement_cache_size": 0}


def test_create_database_engine_strips_pgbouncer_param_and_disables_statement_cache() -> None:
    captured: dict[str, Any] = {}

    def capture_engine(url: Any, **kwargs: Any) -> str:
        captured["url"] = url
        captured["kwargs"] = kwargs
        return "engine"

    with patch(
        "app.infrastructure.database.session.create_async_engine", side_effect=capture_engine
    ):
        create_database_engine(
            "postgresql+asyncpg://user:pass@ep-pooler.neon.tech/neondb?ssl=require&pgbouncer=true"
        )

    assert "pgbouncer" not in captured["url"].query
    assert captured["url"].query.get("ssl") == "require"
    assert captured["kwargs"]["connect_args"] == {"statement_cache_size": 0}
