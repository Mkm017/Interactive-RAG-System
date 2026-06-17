from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """
    Metadata describing an extracted document.
    """

    filename: str
    file_type: str
    file_size: int

    pages: int | None = None

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    creator: str | None = None
    producer: str | None = None

    language: str | None = None

    created_at: datetime | None = None
    modified_at: datetime |None = None

    additional_metadata: dict[str, Any] = Field(
        default_factory=dict
    )


class ExtractedDocument(BaseModel):
    """
    Standard document produced by every loader.

    This object is the input to the chunking pipeline.
    """

    document_id: str

    source_path: str

    text: str

    metadata: DocumentMetadata