from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import fitz

from app.ingestion.loaders.base import BaseLoader
from app.ingestion.models import (
    DocumentMetadata,
    ExtractedDocument,
)


class PDFLoader(BaseLoader):
    """
    Production PDF loader using PyMuPDF.

    Features:
    - Full text extraction
    - PDF metadata extraction
    - Page count
    - UTF-8 safe extraction
    """

    supported_extensions = (".pdf",)

    def load(self, file_path: Path) -> ExtractedDocument:
        """
        Load a PDF document.

        Args:
            file_path: Path to PDF.

        Returns:
            ExtractedDocument
        """

        self.validate_file(file_path)

        try:
            pdf = fitz.open(file_path)

            pages: list[str] = []

            for page in pdf:
                pages.append(page.get_text("text"))

            metadata = pdf.metadata or {}

            document_metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="pdf",
                file_size=file_path.stat().st_size,
                pages=len(pdf),
                author=metadata.get("author"),
                title=metadata.get("title"),
                subject=metadata.get("subject"),
                creator=metadata.get("creator"),
                producer=metadata.get("producer"),
                created_at=self._parse_pdf_date(
                    metadata.get("creationDate")
                ),
                modified_at=self._parse_pdf_date(
                    metadata.get("modDate")
                ),
                additional_metadata={
                    "encrypted": pdf.is_encrypted,
                    "page_count": len(pdf),
                },
            )

            return ExtractedDocument(
                document_id=str(uuid4()),
                source_path=str(file_path),
                text="\n".join(pages).strip(),
                metadata=document_metadata,
            )

        finally:
            pdf.close()

    @staticmethod
    def _parse_pdf_date(value: str | None) -> datetime | None:
        """
        Convert PDF metadata date into datetime.

        Example:
        D:20240101123045
        """

        if not value:
            return None

        value = value.replace("D:", "")

        try:
            return datetime.strptime(
                value[:14],
                "%Y%m%d%H%M%S",
            )
        except Exception:
            return None