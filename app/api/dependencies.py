from __future__ import annotations

from functools import lru_cache

from app.services.pipeline import RAGPipeline


@lru_cache
def get_pipeline() -> RAGPipeline:
    return RAGPipeline()