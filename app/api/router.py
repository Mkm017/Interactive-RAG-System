from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import health
from app.api.routes import ingestion
from app.api.routes import retrieval

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(ingestion.router)
api_router.include_router(retrieval.router)