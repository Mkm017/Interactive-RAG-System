from __future__ import annotations

from typing import Optional
from uuid import uuid4

import tiktoken

from app.ingestion.chunking.models import (
    ChildChunk,
    ChildChunkMetadata,
    ParentChunk,
)


class ChildChunkSplitter:
    """
    Creates overlapping child chunks from parent chunks.

    Child chunks are what get embedded and stored in Qdrant.
    Each child chunk maintains a reference to its parent chunk
    for later retrieval.

    Overlapping Strategy:
    - Each child chunk overlaps with the previous and next child
      by `overlap_tokens` tokens.
    - This ensures that relevant context near chunk boundaries
      is not lost during retrieval.
    """

    def __init__(
        self,
        child_chunk_size: int = 300,
        overlap_tokens: int = 50,
    ) -> None:
        """
        Args:
            child_chunk_size: Maximum tokens per child chunk.
            overlap_tokens: Number of tokens to overlap between
                consecutive child chunks.
        """
        if overlap_tokens >= child_chunk_size:
            raise ValueError(
                "overlap_tokens must be less than child_chunk_size"
            )

        self.child_chunk_size = child_chunk_size
        self.overlap_tokens = overlap_tokens
        self.encoding = tiktoken.get_encoding("cl100k_base")

    def split(
        self,
        parent_chunk: ParentChunk,
    ) -> list[ChildChunk]:
        """
        Split a parent chunk into overlapping child chunks.

        Args:
            parent_chunk: The parent chunk to split.

        Returns:
            List of overlapping child chunks.
        """
        parent_text = parent_chunk.text
        parent_id = parent_chunk.parent_chunk_id
        parent_metadata = parent_chunk.metadata

        if not parent_text.strip():
            return []

        # Tokenize the full parent text
        tokens = self.encoding.encode(parent_text)

        if len(tokens) <= self.child_chunk_size:
            # Parent fits in a single child chunk
            return [
                self._create_child_chunk(
                    parent_chunk=parent_chunk,
                    child_text=parent_text,
                    child_index=0,
                    total_children=1,
                    start_token=0,
                    end_token=len(tokens),
                    overlap_previous=False,
                    overlap_next=False,
                )
            ]

        # Calculate stride (how far we advance each step)
        stride = self.child_chunk_size - self.overlap_tokens

        child_chunks: list[ChildChunk] = []
        num_chunks = self._calculate_num_chunks(
            total_tokens=len(tokens),
            chunk_size=self.child_chunk_size,
            overlap=self.overlap_tokens,
        )

        for i in range(num_chunks):
            start_token = i * stride
            end_token = min(start_token + self.child_chunk_size, len(tokens))

            child_tokens = tokens[start_token:end_token]
            child_text = self.encoding.decode(child_tokens)

            overlap_previous = i > 0
            overlap_next = i < num_chunks - 1

            child_chunk = self._create_child_chunk(
                parent_chunk=parent_chunk,
                child_text=child_text,
                child_index=i,
                total_children=num_chunks,
                start_token=start_token,
                end_token=end_token,
                overlap_previous=overlap_previous,
                overlap_next=overlap_next,
            )

            child_chunks.append(child_chunk)

        return child_chunks

    def split_many(
        self,
        parent_chunks: list[ParentChunk],
    ) -> list[ChildChunk]:
        """
        Split multiple parent chunks into child chunks.

        Args:
            parent_chunks: List of parent chunks.

        Returns:
            Flat list of all child chunks.
        """
        all_child_chunks: list[ChildChunk] = []

        for parent_chunk in parent_chunks:
            child_chunks = self.split(parent_chunk)
            all_child_chunks.extend(child_chunks)

        return all_child_chunks

    def _create_child_chunk(
        self,
        parent_chunk: ParentChunk,
        child_text: str,
        child_index: int,
        total_children: int,
        start_token: int,
        end_token: int,
        overlap_previous: bool,
        overlap_next: bool,
    ) -> ChildChunk:
        """
        Create a ChildChunk with proper metadata.

        Character positions are mapped from token positions
        to the original parent text for accurate citation support.
        """
        parent_text = parent_chunk.text
        parent_metadata = parent_chunk.metadata
        token_count = end_token - start_token

        # Map token positions to character positions
        # for accurate citation boundaries
        decoded_before = self.encoding.decode(
            self.encoding.encode(parent_text)[:start_token]
        )
        decoded_current = self.encoding.decode(
            self.encoding.encode(parent_text)[start_token:end_token]
        )

        start_char = len(decoded_before)
        end_char = start_char + len(decoded_current)

        # Offset by parent's position in the document
        absolute_start_char = parent_metadata.start_char + start_char
        absolute_end_char = parent_metadata.start_char + end_char

        metadata = ChildChunkMetadata(
            document_id=parent_metadata.document_id,
            parent_chunk_id=parent_chunk.parent_chunk_id,
            filename=parent_metadata.filename,
            file_type=parent_metadata.file_type,
            child_chunk_index=child_index,
            start_char=absolute_start_char,
            end_char=absolute_end_char,
            token_count=token_count,
            overlap_previous=overlap_previous,
            overlap_next=overlap_next,
            page_start=parent_metadata.page_start,
            page_end=parent_metadata.page_end,
            section=parent_metadata.section,
            additional_metadata={
                "total_children": total_children,
            },
        )

        return ChildChunk(
            chunk_id=str(uuid4()),
            text=child_text,
            metadata=metadata,
        )

    @staticmethod
    def _calculate_num_chunks(
        total_tokens: int,
        chunk_size: int,
        overlap: int,
    ) -> int:
        """
        Calculate the number of chunks needed for a given token count.

        Args:
            total_tokens: Total number of tokens.
            chunk_size: Maximum tokens per chunk.
            overlap: Number of overlapping tokens.

        Returns:
            Number of chunks required.
        """
        if total_tokens <= chunk_size:
            return 1

        stride = chunk_size - overlap
        return (total_tokens - overlap + stride - 1) // stride