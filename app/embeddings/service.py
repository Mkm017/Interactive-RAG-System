from __future__ import annotations

import time

import google.generativeai as genai
from loguru import logger

from app.config.settings import get_settings
from app.embeddings.models import (
    EmbeddingMetadata,
    EmbeddingResponse,
    EmbeddedChunk,
)
from app.ingestion.chunking.models import ChildChunk


class EmbeddingService:
    def __init__(
        self,
        batch_size: int = 100,
        max_retries: int = 3,
        backoff_seconds: float = 1.0,
    ) -> None:
        self.settings = get_settings()
        self.model = self.settings.embedding_model
        self.batch_size = batch_size
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        genai.configure(api_key=self.settings.gemini_api_key)
        logger.info(f"Initialized EmbeddingService with model: {self.model}")

    def embed_texts(
        self,
        texts: list[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> EmbeddingResponse:
        if not texts:
            raise ValueError("texts list cannot be empty")
        all_embeddings: list[list[float]] = []
        total_tokens = 0
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            batch_embeddings, batch_tokens = self._embed_batch(batch=batch, task_type=task_type)
            all_embeddings.extend(batch_embeddings)
            total_tokens += batch_tokens
        metadata = EmbeddingMetadata(
            model=self.model,
            dimensions=len(all_embeddings[0]) if all_embeddings else 0,
            embedding_timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            token_count=total_tokens,
        )
        return EmbeddingResponse(embeddings=all_embeddings, metadata=metadata)

    def embed_child_chunks(self, child_chunks: list[ChildChunk]) -> list[EmbeddedChunk]:
        if not child_chunks:
            return []
        texts = [chunk.text for chunk in child_chunks]
        response = self.embed_texts(texts)
        embedded_chunks: list[EmbeddedChunk] = []
        for child_chunk, embedding in zip(child_chunks, response.embeddings):
            embedded = EmbeddedChunk(
                chunk_id=child_chunk.chunk_id,
                text=child_chunk.text,
                embedding=embedding,
                parent_chunk_id=child_chunk.metadata.parent_chunk_id,
                document_id=child_chunk.metadata.document_id,
                metadata={
                    "filename": child_chunk.metadata.filename,
                    "file_type": child_chunk.metadata.file_type,
                    "child_chunk_index": child_chunk.metadata.child_chunk_index,
                    "start_char": child_chunk.metadata.start_char,
                    "end_char": child_chunk.metadata.end_char,
                    "token_count": child_chunk.metadata.token_count,
                    "overlap_previous": child_chunk.metadata.overlap_previous,
                    "overlap_next": child_chunk.metadata.overlap_next,
                },
            )
            embedded_chunks.append(embedded)
        return embedded_chunks

    def _embed_batch(self, batch: list[str], task_type: str) -> tuple[list[list[float]], int]:
        last_exception = None
        for attempt in range(self.max_retries):
            try:
                result = genai.embed_content(
                    model=self.model,
                    content=batch,
                    task_type=task_type,
                    output_dimensionality=768,
                )
                embeddings = [list(e) for e in result["embedding"]]
                total_tokens = sum(max(1, len(t) // 4) for t in batch)
                return embeddings, total_tokens
            except Exception as e:
                last_exception = e
                wait_time = self.backoff_seconds * (2**attempt)
                logger.warning(f"Embedding attempt {attempt + 1} failed: {e}. Retrying in {wait_time:.1f}s...")
                time.sleep(wait_time)
        raise RuntimeError(f"Embedding failed after {self.max_retries} attempts: {last_exception}")