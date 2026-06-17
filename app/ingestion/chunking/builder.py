from __future__ import annotations

import re
from uuid import uuid4

import tiktoken

from app.ingestion.chunking.models import (
    ParentChunk,
    ParentChunkMetadata,
)
from app.ingestion.models import ExtractedDocument


class ParentChunkBuilder:
    """
    Builds semantic parent chunks from an extracted document.

    Parent chunks preserve paragraph boundaries and act as the
    complete context that will later be supplied to the LLM.
    """

    def __init__(
        self,
        max_tokens: int = 1200,
    ) -> None:

        self.max_tokens = max_tokens
        self.encoding = tiktoken.get_encoding("cl100k_base")

    def build(
        self,
        document: ExtractedDocument,
    ) -> list[ParentChunk]:
        """
        Build parent chunks from an extracted document.
        """

        paragraphs = self._split_paragraphs(document.text)

        parent_chunks: list[ParentChunk] = []

        current_text: list[str] = []

        current_tokens = 0

        parent_index = 0

        current_start = 0

        current_end = 0

        for paragraph in paragraphs:

            paragraph_tokens = self._token_count(paragraph)

            if (
                current_tokens + paragraph_tokens
                <= self.max_tokens
            ):

                current_text.append(paragraph)

                current_tokens += paragraph_tokens

                current_end += len(paragraph) + 2

            else:

                parent_chunks.append(
                    self._create_parent_chunk(
                        document=document,
                        parent_index=parent_index,
                        text="\n\n".join(current_text),
                        start=current_start,
                        end=current_end,
                        token_count=current_tokens,
                    )
                )

                parent_index += 1

                current_start = current_end

                current_text = [paragraph]

                current_tokens = paragraph_tokens

                current_end += len(paragraph) + 2

        if current_text:

            parent_chunks.append(
                self._create_parent_chunk(
                    document=document,
                    parent_index=parent_index,
                    text="\n\n".join(current_text),
                    start=current_start,
                    end=current_end,
                    token_count=current_tokens,
                )
            )

        return parent_chunks

    def _create_parent_chunk(
        self,
        document: ExtractedDocument,
        parent_index: int,
        text: str,
        start: int,
        end: int,
        token_count: int,
    ) -> ParentChunk:

        metadata = ParentChunkMetadata(
            document_id=document.document_id,
            filename=document.metadata.filename,
            file_type=document.metadata.file_type,
            parent_chunk_index=parent_index,
            start_char=start,
            end_char=end,
            token_count=token_count,
        )

        return ParentChunk(
            parent_chunk_id=str(uuid4()),
            text=text,
            metadata=metadata,
        )

    @staticmethod
    def _split_paragraphs(
        text: str,
    ) -> list[str]:

        return [
            paragraph.strip()
            for paragraph in re.split(
                r"\n\s*\n",
                text,
            )
            if paragraph.strip()
        ]

    def _token_count(
        self,
        text: str,
    ) -> int:

        return len(
            self.encoding.encode(text)
        )