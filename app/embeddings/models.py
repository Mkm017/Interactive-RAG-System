from __future__ import annotations

from pydantic import BaseModel, Field


class EmbeddingMetadata(BaseModel):
    """
    Metadata associated with an embedded chunk.
    """

    model: str
    dimensions: int
    embedding_timestamp: str | None = None
    token_count: int = 0


class EmbeddingRequest(BaseModel):
    """
    Request for generating embeddings.
    """

    texts: list[str]
    model: str = "models/gemini-embedding-001"
    task_type: str = "RETRIEVAL_DOCUMENT"


class EmbeddingResponse(BaseModel):
    """
    Response from the embedding service.
    """

    embeddings: list[list[float]]
    metadata: EmbeddingMetadata


class EmbeddedChunk(BaseModel):
    """
    A child chunk with its embedding vector attached.

    This is what gets upserted into Qdrant.
    """

    chunk_id: str
    text: str
    embedding: list[float]
    parent_chunk_id: str
    document_id: str
    metadata: dict[str, object] = Field(default_factory=dict)