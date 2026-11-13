"""Alembic model registry.

Import each feature model module here so Alembic can inspect shared metadata.
This module must never be imported by application runtime code.
"""

from app.modules.knowledge_graph import models as knowledge_graph_models  # noqa: F401
from app.modules.sessions import models as sessions_models  # noqa: F401
from app.modules.sessions.models import UserProfile  # noqa: F401
from app.modules.sources import models as sources_models  # noqa: F401

__all__ = ["sources_models", "sessions_models", "UserProfile", "knowledge_graph_models"]
