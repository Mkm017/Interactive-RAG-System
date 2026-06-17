from __future__ import annotations

from pydantic import BaseModel


class IngestionResponse(BaseModel):
    document_id: str
    filename: str
    parent_chunks: int
    child_chunks: int
    total_tokens: int
    status: str


class IngestionError(BaseModel):
    filename: str
    error: str
    status: str = "error"