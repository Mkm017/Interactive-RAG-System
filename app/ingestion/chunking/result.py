from pydantic import BaseModel

from app.ingestion.chunking.models import ParentChunk, ChildChunk


class ChunkingStatistics(BaseModel):
    """
    Statistics generated during chunking.
    """

    parent_chunks: int
    child_chunks: int
    total_tokens: int


class ChunkedDocument(BaseModel):
    """
    Output of the chunking pipeline.
    """

    document_id: str

    parent_chunks: list[ParentChunk]

    child_chunks: list[ChildChunk]

    statistics: ChunkingStatistics