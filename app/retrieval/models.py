from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RetrievedChunk(BaseModel):
    chunk_id: str
    parent_chunk_id: str
    text: str
    score: float
    source: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalRequest(BaseModel):
    query: str
    top_k: int = 20
    vector_weight: float = 0.7
    bm25_weight: float = 0.3
    rerank: bool = True
    final_k: int = 5
    filter_document_id: str | None = None
    filter_filename: str | None = None


class RetrievalResponse(BaseModel):
    query: str
    chunks: list[RetrievedChunk]
    total_found: int
    retrieval_time_ms: float = 0.0
    vector_results: list[dict[str, Any]] = Field(default_factory=list)
    bm25_results: list[dict[str, Any]] = Field(default_factory=list)