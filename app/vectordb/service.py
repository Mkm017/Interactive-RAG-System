from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.config.settings import get_settings
from app.embeddings.models import EmbeddedChunk
from app.vectordb.models import QdrantConfig, SearchResponse, SearchResult


class QdrantService:
    def __init__(self, config: QdrantConfig | None = None) -> None:
        self.settings = get_settings()
        self.config = config or QdrantConfig(
            collection_name=self.settings.collection_name,
            local_path=self.settings.qdrant_path,
        )
        if self.settings.qdrant_url:
            self.client = QdrantClient(url=self.settings.qdrant_url)
            logger.info(f"Qdrant server client at: {self.settings.qdrant_url}")
        else:
            local_path = Path(self.config.local_path)
            local_path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(local_path))
            logger.info(f"Qdrant local client at: {local_path.absolute()}")
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        collections = self.client.get_collections()
        names = [c.name for c in collections.collections]
        if self.config.collection_name not in names:
            self.client.create_collection(
                collection_name=self.config.collection_name,
                vectors_config=VectorParams(
                    size=self.config.vector_size,
                    distance=Distance.COSINE,
                ),
            )
            logger.info(f"Created collection: {self.config.collection_name}")

    def upsert_embedded_chunks(self, embedded_chunks: list[EmbeddedChunk]) -> int:
        points = []
        for chunk in embedded_chunks:
            points.append(PointStruct(
                id=chunk.chunk_id,
                vector=chunk.embedding,
                payload={
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "parent_chunk_id": chunk.parent_chunk_id,
                    "document_id": chunk.document_id,
                    **chunk.metadata,
                },
            ))
        total = 0
        for i in range(0, len(points), self.config.batch_size):
            batch = points[i : i + self.config.batch_size]
            self.client.upsert(collection_name=self.config.collection_name, points=batch)
            total += len(batch)
        logger.info(f"Upserted {total} points")
        return total

    def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        score_threshold: float | None = None,
        filter_document_id: str | None = None,
        filter_filename: str | None = None,
    ) -> SearchResponse:
        must_conditions = []
        if filter_document_id:
            must_conditions.append(FieldCondition(key="document_id", match=MatchValue(value=filter_document_id)))
        if filter_filename:
            must_conditions.append(FieldCondition(key="filename", match=MatchValue(value=filter_filename)))
        qf = Filter(must=must_conditions) if must_conditions else None

        response = self.client.query_points(
            collection_name=self.config.collection_name,
            query=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            query_filter=qf,
        )
        search_results = [
            SearchResult(id=str(r.id), score=r.score, payload=r.payload or {})
            for r in response.points
        ]
        return SearchResponse(results=search_results, total=len(search_results))

    def search_by_text(
        self,
        query_text: str,
        embedding_service,
        limit: int = 10,
        score_threshold: float | None = None,
        filter_document_id: str | None = None,
        filter_filename: str | None = None,
    ) -> SearchResponse:
        response = embedding_service.embed_texts(texts=[query_text], task_type="RETRIEVAL_QUERY")
        sr = self.search(
            query_vector=response.embeddings[0],
            limit=limit,
            score_threshold=score_threshold,
            filter_document_id=filter_document_id,
            filter_filename=filter_filename,
        )
        sr.query = query_text
        return sr

    def delete_document(self, document_id: str) -> int:
        scroll_result = self.client.scroll(
            collection_name=self.config.collection_name,
            scroll_filter=Filter(must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]),
            limit=10_000,
        )
        points = scroll_result[0]
        if not points:
            return 0
        ids = [p.id for p in points]
        self.client.delete(collection_name=self.config.collection_name, points_selector=ids)
        logger.info(f"Deleted {len(ids)} points for {document_id}")
        return len(ids)

    def delete_document_by_filename(self, filename: str) -> int:
        scroll_result = self.client.scroll(
            collection_name=self.config.collection_name,
            scroll_filter=Filter(must=[FieldCondition(key="filename", match=MatchValue(value=filename))]),
            limit=10_000,
        )
        points = scroll_result[0]
        if not points:
            return 0
        ids = [p.id for p in points]
        self.client.delete(collection_name=self.config.collection_name, points_selector=ids)
        logger.info(f"Deleted {len(ids)} points for filename: {filename}")
        return len(ids)

    def get_collection_info(self) -> dict[str, Any]:
        info = self.client.get_collection(collection_name=self.config.collection_name)
        return {
            "name": self.config.collection_name,
            "vectors_count": getattr(info, "vectors_count", getattr(info, "indexed_vectors_count", info.points_count)),
            "points_count": info.points_count,
            "config": {
                "vector_size": info.config.params.vectors.size,
                "distance": str(info.config.params.vectors.distance),
            },
        }

    def get_all_chunks(self) -> dict[str, dict[str, Any]]:
        """
        Retrieve all chunks from Qdrant for BM25 synchronization.
        """
        try:
            collections = self.client.get_collections()
            names = [c.name for c in collections.collections]
            if self.config.collection_name not in names:
                return {}
            scroll_result = self.client.scroll(
                collection_name=self.config.collection_name,
                limit=10000,
                with_payload=True,
                with_vectors=False,
            )
            records = scroll_result[0]
            chunks = {}
            for record in records:
                if record.payload and "chunk_id" in record.payload and "text" in record.payload:
                    chunks[record.payload["chunk_id"]] = {
                        "text": record.payload["text"],
                        "filename": record.payload.get("filename", ""),
                        "document_id": record.payload.get("document_id", ""),
                        "parent_chunk_id": record.payload.get("parent_chunk_id", ""),
                    }
            return chunks
        except Exception as e:
            logger.error(f"Failed to retrieve chunks for BM25 sync: {e}")
            return {}

    def close(self) -> None:
        self.client.close()