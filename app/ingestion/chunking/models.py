from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ParentChunkMetadata(BaseModel):
    """
    Metadata associated with a parent chunk.
    """

    document_id: str

    filename: str

    file_type: str

    parent_chunk_index: int

    start_char: int

    end_char: int

    token_count: int

    page_start: int | None = None

    page_end: int | None = None

    section: str | None = None

    additional_metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class ParentChunk(BaseModel):
    """
    Represents the complete semantic context.

    Parent chunks are NOT embedded.

    They are retrieved after vector search using
    parent_chunk_id.
    """

    parent_chunk_id: str

    text: str

    metadata: ParentChunkMetadata


class ChildChunkMetadata(BaseModel):
    """
    Metadata associated with a child chunk.
    """

    document_id: str

    parent_chunk_id: str

    filename: str

    file_type: str

    child_chunk_index: int

    start_char: int

    end_char: int

    token_count: int

    overlap_previous: bool = False

    overlap_next: bool = False

    page_start: int | None = None

    page_end: int | None = None

    section: str | None = None

    additional_metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class ChildChunk(BaseModel):
    """
    Child chunks are embedded and stored inside Qdrant.

    Multiple child chunks may reference the same parent chunk.
    """

    chunk_id: str

    text: str

    metadata: ChildChunkMetadata