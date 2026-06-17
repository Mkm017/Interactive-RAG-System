from __future__ import annotations

import time
from collections import OrderedDict

from loguru import logger

from app.retrieval.bm25 import BM25Searcher
from app.retrieval.models import RetrievedChunk, RetrievalRequest, RetrievalResponse
from app.vectordb.models import SearchResponse
from app.vectordb.service import QdrantService
from app.embeddings.service import EmbeddingService


class HybridRetrievalService:
    def __init__(
        self,
        qdrant_service: QdrantService,
        embedding_service: EmbeddingService,
    ) -> None:
        self.qdrant = qdrant_service
        self.embeddings = embedding_service
        self.bm25 = BM25Searcher()
        self.chunk_metadata: dict[str, dict[str, any]] = {}
        self._sync_bm25()

    def build_bm25_index(self, documents: dict[str, str]) -> None:
        self._sync_bm25()

    def _sync_bm25(self) -> None:
        """
        Synchronize BM25 searcher index with all chunks in Qdrant.
        """
        chunks = self.qdrant.get_all_chunks()
        if chunks:
            self.chunk_metadata = chunks
            self.bm25.index({chunk_id: val["text"] for chunk_id, val in chunks.items()})
            logger.info(f"BM25 index synchronized with {len(chunks)} chunks from Qdrant")
        else:
            self.chunk_metadata = {}
            logger.info("BM25 index initialized empty (no chunks found in Qdrant)")

    def retrieve(self, request: RetrievalRequest) -> RetrievalResponse:
        start_time = time.time()
        vector_results = self._vector_search(request)
        bm25_results = self._bm25_search(request)
        
        # Capture raw vector search results for debugging
        vector_list = [
            {
                "chunk_id": r.id,
                "filename": r.payload.get("filename", "Unknown"),
                "text": r.payload.get("text", ""),
                "score": r.score,
            }
            for r in vector_results.results
        ]
        
        # Capture raw BM25 search results for debugging
        bm25_list = []
        for chunk_id, score in bm25_results:
            meta = self.chunk_metadata.get(chunk_id, {})
            bm25_list.append({
                "chunk_id": chunk_id,
                "filename": meta.get("filename", "Unknown"),
                "text": meta.get("text", ""),
                "score": score,
            })
            
        combined = self._combine_scores(vector_results, bm25_results, request)
        if request.rerank:
            combined = self._rerank(combined, request.query)[: request.final_k]
        else:
            combined = combined[: request.final_k]
            
        retrieval_time = (time.time() - start_time) * 1000
        chunks = [
            RetrievedChunk(
                chunk_id=r["chunk_id"],
                parent_chunk_id=r["parent_chunk_id"],
                text=r["text"],
                score=r["score"],
                source=r["source"],
                metadata=r.get("metadata", {}),
            )
            for r in combined
        ]
        logger.info(f"Retrieved {len(chunks)} chunks in {retrieval_time:.1f}ms")
        
        return RetrievalResponse(
            query=request.query,
            chunks=chunks,
            total_found=len(combined),
            retrieval_time_ms=retrieval_time,
            vector_results=vector_list,
            bm25_results=bm25_list,
        )

    def _vector_search(self, request: RetrievalRequest) -> SearchResponse:
        return self.qdrant.search_by_text(
            query_text=request.query,
            embedding_service=self.embeddings,
            limit=request.top_k,
            filter_document_id=request.filter_document_id,
            filter_filename=request.filter_filename,
        )

    def _bm25_search(self, request: RetrievalRequest) -> list[tuple[str, float]]:
        raw_results = self.bm25.search(request.query, top_k=request.top_k * 5)
        filtered = []
        for chunk_id, score in raw_results:
            meta = self.chunk_metadata.get(chunk_id, {})
            if request.filter_document_id and meta.get("document_id") != request.filter_document_id:
                continue
            if request.filter_filename and meta.get("filename") != request.filter_filename:
                continue
            filtered.append((chunk_id, score))
        return filtered[:request.top_k]

    def _combine_scores(
        self,
        vector_results: SearchResponse,
        bm25_results: list[tuple[str, float]],
        request: RetrievalRequest,
    ) -> list[dict]:
        vector_scores: dict[str, dict] = {}
        max_vector_score = 1.0
        for r in vector_results.results:
            score = r.score / max(max_vector_score, 0.001)
            vector_scores[r.id] = {
                "chunk_id": r.id,
                "parent_chunk_id": r.payload.get("parent_chunk_id", ""),
                "text": r.payload.get("text", ""),
                "score": score,
                "source": "vector",
                "metadata": r.payload,
            }
        bm25_scores: dict[str, dict] = {}
        max_bm25_score = 1.0
        if bm25_results:
            max_bm25_score = max(s for _, s in bm25_results)
        for chunk_id, score in bm25_results:
            norm_score = score / max(max_bm25_score, 0.001)
            meta = self.chunk_metadata.get(chunk_id, {})
            bm25_scores[chunk_id] = {
                "chunk_id": chunk_id,
                "parent_chunk_id": meta.get("parent_chunk_id", ""),
                "text": meta.get("text", ""),
                "score": norm_score,
                "source": "bm25",
                "metadata": {
                    "filename": meta.get("filename", ""),
                    "document_id": meta.get("document_id", ""),
                    "parent_chunk_id": meta.get("parent_chunk_id", ""),
                },
            }
        combined: OrderedDict[str, dict] = OrderedDict()
        all_ids = set(vector_scores.keys()) | set(bm25_scores.keys())
        for chunk_id in all_ids:
            vs = vector_scores.get(chunk_id, {})
            bs = bm25_scores.get(chunk_id, {})
            final_score = request.vector_weight * vs.get("score", 0) + request.bm25_weight * bs.get("score", 0)
            text = vs.get("text") or bs.get("text") or ""
            parent_chunk_id = vs.get("parent_chunk_id") or bs.get("parent_chunk_id") or ""
            merged_metadata = {**bs.get("metadata", {}), **vs.get("metadata", {})}
            combined[chunk_id] = {
                "chunk_id": chunk_id,
                "parent_chunk_id": parent_chunk_id,
                "text": text,
                "score": final_score,
                "source": "hybrid",
                "metadata": merged_metadata,
            }
        return sorted(combined.values(), key=lambda x: x["score"], reverse=True)

    def _rerank(self, results: list[dict], query: str) -> list[dict]:
        return sorted(results, key=lambda x: x["score"], reverse=True)

    def deduplicate_by_parent(self, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        seen_parents: OrderedDict[str, RetrievedChunk] = OrderedDict()
        for chunk in chunks:
            pid = chunk.parent_chunk_id
            if pid not in seen_parents or chunk.score > seen_parents[pid].score:
                seen_parents[pid] = chunk
        return list(seen_parents.values())