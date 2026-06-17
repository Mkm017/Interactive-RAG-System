from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class QdrantConfig(BaseModel):
    collection_name: str = "rag_platform"
    vector_size: int = 768
    distance_metric: str = "Cosine"
    local_path: str = "data/vectordb"
    batch_size: int = 100


class VectorRecord(BaseModel):
    id: str
    vector: list[float]
    payload: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    id: str
    score: float
    payload: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str | None = None
    total: int = 0