"""Alembic model registry.

Import each feature model module here so Alembic can inspect shared metadata.
This module must never be imported by application runtime code.
"""

from app.modules.projects import models as projects_models  # noqa: F401

__all__ = ["projects_models"]
