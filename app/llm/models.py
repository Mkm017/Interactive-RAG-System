from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    text: str
    relevance_score: float = 0.0


class LLMRequest(BaseModel):
    query: str
    context_chunks: list[dict[str, Any]] = Field(default_factory=list)
    system_prompt: str | None = None
    max_tokens: int = 2048
    temperature: float = 0.3
    top_p: float = 0.95
    include_citations: bool = True


class LLMResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    model: str
    usage: dict[str, int] = Field(default_factory=dict)
    finish_reason: str | None = None


class PromptTemplate(BaseModel):
    system: str
    user: str