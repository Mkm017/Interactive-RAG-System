from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.ingestion.loaders.base import BaseLoader
from app.ingestion.models import (
    DocumentMetadata,
    ExtractedDocument,
)


class TXTLoader(BaseLoader):
    """
    Loader for plain text files.
    """

    supported_extensions = (".txt",)

    def load(self, file_path: Path) -> ExtractedDocument:
        """
        Extract text from a plain text file.

        Args:
            file_path: Path to the text file.

        Returns:
            ExtractedDocument
        """

        self.validate_file(file_path)

        text = file_path.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        metadata = DocumentMetadata(
            filename=file_path.name,
            file_type="txt",
            file_size=file_path.stat().st_size,
            pages=1,
        )

        return ExtractedDocument(
            document_id=str(uuid4()),
            source_path=str(file_path),
            text=text.strip(),
            metadata=metadata,
        )