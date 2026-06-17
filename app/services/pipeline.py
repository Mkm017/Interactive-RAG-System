from __future__ import annotations

from pathlib import Path
from typing import Any, Generator

from loguru import logger

from app.ingestion.service import DocumentIngestionService
from app.ingestion.loaders.txt import TXTLoader
from app.ingestion.loaders.pdf import PDFLoader
from app.ingestion.loaders.docx import DocxLoader
from app.ingestion.loaders.xlsx import XlsxLoader
from app.ingestion.chunking.service import ChunkingService
from app.embeddings.service import EmbeddingService
from app.vectordb.service import QdrantService
from app.retrieval.service import HybridRetrievalService
from app.retrieval.models import RetrievalRequest
from app.llm.service import GeminiService
from app.llm.models import LLMResponse, LLMRequest
from app.ingestion.chunking.result import ChunkedDocument


class RAGPipeline:
    def __init__(self) -> None:
        self.ingestion_service = DocumentIngestionService()
        self.ingestion_service.register_loader(TXTLoader())
        self.ingestion_service.register_loader(PDFLoader())
        self.ingestion_service.register_loader(DocxLoader())
        self.ingestion_service.register_loader(XlsxLoader())
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()
        self.qdrant_service = QdrantService()
        self.retrieval_service = HybridRetrievalService(
            qdrant_service=self.qdrant_service,
            embedding_service=self.embedding_service,
        )
        self.llm_service = GeminiService()
        logger.info("RAG Pipeline initialized")

    def ingest_document(self, file_path: Path) -> ChunkedDocument:
        logger.info(f"Ingesting: {file_path.name}")
        extracted = self.ingestion_service.load_document(file_path)
        chunked = self.chunking_service.chunk(extracted)
        embedded = self.embedding_service.embed_child_chunks(chunked.child_chunks)
        self.qdrant_service.upsert_embedded_chunks(embedded)
        bm25_docs = {c.chunk_id: c.text for c in chunked.child_chunks}
        self.retrieval_service.build_bm25_index(bm25_docs)
        logger.info(f"Done: {file_path.name}")
        return chunked

    def query(
        self,
        question: str,
        top_k: int = 20,
        final_k: int = 5,
        filter_document_id: str | None = None,
        filter_filename: str | None = None,
    ) -> LLMResponse:
        request = RetrievalRequest(
            query=question,
            top_k=top_k,
            final_k=final_k,
            filter_document_id=filter_document_id,
            filter_filename=filter_filename,
        )
        retrieval_response = self.retrieval_service.retrieve(request)
        deduped = self.retrieval_service.deduplicate_by_parent(retrieval_response.chunks)
        return self.llm_service.generate_from_chunks(query=question, chunks=deduped[:final_k])

    def query_stream(
        self,
        question: str,
        top_k: int = 20,
        final_k: int = 5,
        filter_document_id: str | None = None,
        filter_filename: str | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        request = RetrievalRequest(
            query=question,
            top_k=top_k,
            final_k=final_k,
            filter_document_id=filter_document_id,
            filter_filename=filter_filename,
        )
        retrieval_response = self.retrieval_service.retrieve(request)
        
        # Keep only chunks with combined score >= 0.35 for the LLM context (prevents noise matches)
        deduped = self.retrieval_service.deduplicate_by_parent(retrieval_response.chunks)
        final_chunks_for_llm = [c for c in deduped if c.score >= 0.35]
        
        # Package citations payload for RAG Debugger UI
        citations = {
            "vector_results": retrieval_response.vector_results,
            "bm25_results": retrieval_response.bm25_results,
            "final_results": [
                {
                    "chunk_id": c.chunk_id,
                    "filename": c.metadata.get("filename", "Unknown"),
                    "text": c.text,
                    "relevance_score": c.score,
                }
                for c in final_chunks_for_llm[:final_k]
            ]
        }
        yield {"event": "citations", "citations": citations}

        context_chunks = [
            {
                "chunk_id": c.chunk_id,
                "text": c.text,
                "parent_chunk_id": c.parent_chunk_id,
                "document_id": c.metadata.get("document_id", ""),
                "filename": c.metadata.get("filename", ""),
                "score": c.score,
            }
            for c in final_chunks_for_llm[:final_k]
        ]
        
        llm_request = LLMRequest(
            query=question,
            context_chunks=context_chunks,
            include_citations=True,
        )
        
        try:
            for text_chunk in self.llm_service.generate_stream(llm_request):
                yield {"event": "content", "text": text_chunk}
        except Exception as e:
            yield {"event": "error", "error": str(e)}
            return

        yield {
            "event": "done",
            "model": self.llm_service.model,
        }

    def get_stats(self) -> dict:
        return self.qdrant_service.get_collection_info()