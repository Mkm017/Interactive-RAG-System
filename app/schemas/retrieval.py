from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str
    top_k: int = Field(default=20, ge=1, le=100)
    final_k: int = Field(default=5, ge=1, le=20)
    filter_document_id: str | None = None
    filter_filename: str | None = None


class CitationResponse(BaseModel):
    filename: str
    text: str
    relevance_score: float


class QueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[CitationResponse] = Field(default_factory=list)
    model: str
    usage: dict = Field(default_factory=dict)


class StatsResponse(BaseModel):
    collection_name: str
    points_count: int
    vectors_count: int
    vector_size: int
    distance: str