from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.knowledge_graph.router import router as knowledge_graph_router
from app.modules.sessions.router import router as sessions_router
from app.modules.sources.router import router as sources_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(sources_router)
api_router.include_router(sessions_router)
api_router.include_router(knowledge_graph_router)
