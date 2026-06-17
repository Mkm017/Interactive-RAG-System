from __future__ import annotations

from pathlib import Path

from loguru import logger

from app.ingestion.chunking.cleaner import TextCleaner
from app.ingestion.chunking.builder import ParentChunkBuilder
from app.ingestion.chunking.splitter import ChildChunkSplitter
from app.ingestion.chunking.result import ChunkedDocument, ChunkingStatistics
from app.ingestion.models import ExtractedDocument


class ChunkingService:
    """
    Orchestrates the full chunking pipeline.

    Pipeline:
        ExtractedDocument
            ↓
        TextCleaner.clean()
            ↓
        ParentChunkBuilder.build()
            ↓
        ChildChunkSplitter.split_many()
            ↓
        ChunkedDocument
    """

    def __init__(
        self,
        parent_max_tokens: int = 1200,
        child_chunk_size: int = 300,
        child_overlap_tokens: int = 50,
    ) -> None:
        """
        Args:
            parent_max_tokens: Maximum tokens per parent chunk.
            child_chunk_size: Maximum tokens per child chunk.
            child_overlap_tokens: Overlap tokens between child chunks.
        """
        self.cleaner = TextCleaner()
        self.parent_builder = ParentChunkBuilder(
            max_tokens=parent_max_tokens,
        )
        self.child_splitter = ChildChunkSplitter(
            child_chunk_size=child_chunk_size,
            overlap_tokens=child_overlap_tokens,
        )

    def chunk(
        self,
        document: ExtractedDocument,
    ) -> ChunkedDocument:
        """
        Run the full chunking pipeline on an extracted document.

        Args:
            document: ExtractedDocument from a loader.

        Returns:
            ChunkedDocument containing parent chunks, child chunks,
            and statistics.
        """
        logger.info(
            f"Starting chunking for document: {document.metadata.filename}"
        )

        # Step 1: Clean the text
        cleaned_text = self.cleaner.clean(document.text)
        logger.debug(f"Cleaned text length: {len(cleaned_text)} chars")

        # Create a cleaned copy of the document
        cleaned_document = ExtractedDocument(
            document_id=document.document_id,
            source_path=document.source_path,
            text=cleaned_text,
            metadata=document.metadata,
        )

        # Step 2: Build parent chunks
        parent_chunks = self.parent_builder.build(cleaned_document)
        logger.info(f"Built {len(parent_chunks)} parent chunks")

        # Step 3: Split into overlapping child chunks
        child_chunks = self.child_splitter.split_many(parent_chunks)
        logger.info(f"Split into {len(child_chunks)} child chunks")

        # Step 4: Calculate statistics
        total_tokens = sum(
            child.metadata.token_count for child in child_chunks
        )

        statistics = ChunkingStatistics(
            parent_chunks=len(parent_chunks),
            child_chunks=len(child_chunks),
            total_tokens=total_tokens,
        )

        logger.info(
            f"Chunking complete: {statistics.parent_chunks} parents, "
            f"{statistics.child_chunks} children, "
            f"{statistics.total_tokens} total tokens"
        )

        return ChunkedDocument(
            document_id=document.document_id,
            parent_chunks=parent_chunks,
            child_chunks=child_chunks,
            statistics=statistics,
        )

    def chunk_file(
        self,
        file_path: Path,
        ingestion_service=None,
    ) -> ChunkedDocument:
        """
        Load and chunk a file in one step.

        Args:
            file_path: Path to the document file.
            ingestion_service: DocumentIngestionService instance.
                If None, one will be created with default loaders.

        Returns:
            ChunkedDocument
        """
        if ingestion_service is None:
            from app.ingestion.service import DocumentIngestionService
            from app.ingestion.loaders.txt import TXTLoader
            from app.ingestion.loaders.pdf import PDFLoader
            from app.ingestion.loaders.docx import DocxLoader
            from app.ingestion.loaders.xlsx import XlsxLoader

            ingestion_service = DocumentIngestionService()
            ingestion_service.register_loader(TXTLoader())
            ingestion_service.register_loader(PDFLoader())
            ingestion_service.register_loader(DocxLoader())
            ingestion_service.register_loader(XlsxLoader())

        document = ingestion_service.load_document(file_path)
        return self.chunk(document)