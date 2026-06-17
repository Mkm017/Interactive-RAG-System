from __future__ import annotations

from pathlib import Path
from uuid import uuid4
import docx

from app.ingestion.loaders.base import BaseLoader
from app.ingestion.models import (
    DocumentMetadata,
    ExtractedDocument,
)


class DocxLoader(BaseLoader):
    """
    Production DOCX loader using python-docx.

    Features:
    - Paragraph text extraction
    - Metadata properties extraction (author, title, timestamps)
    - Table count metadata
    """

    supported_extensions = (".docx",)

    def load(self, file_path: Path) -> ExtractedDocument:
        """
        Load a DOCX document.

        Args:
            file_path: Path to DOCX file.

        Returns:
            ExtractedDocument
        """
        self.validate_file(file_path)

        try:
            doc = docx.Document(file_path)
            
            # Extract paragraphs
            paragraphs: list[str] = []
            for p in doc.paragraphs:
                cleaned_text = p.text.strip()
                if cleaned_text:
                    paragraphs.append(cleaned_text)
            
            full_text = "\n".join(paragraphs).strip()

            # Extract document metadata
            props = doc.core_properties
            
            document_metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="docx",
                file_size=file_path.stat().st_size,
                pages=1,  # DOCX does not natively store pre-rendered page counts
                author=props.author or None,
                title=props.title or None,
                subject=props.subject or None,
                creator=props.last_modified_by or None,
                producer=None,
                created_at=props.created,
                modified_at=props.modified,
                additional_metadata={
                    "paragraphs_count": len(doc.paragraphs),
                    "tables_count": len(doc.tables),
                },
            )

            return ExtractedDocument(
                document_id=str(uuid4()),
                source_path=str(file_path),
                text=full_text,
                metadata=document_metadata,
            )

        except Exception as e:
            raise RuntimeError(f"Failed to load Word document '{file_path.name}': {e}")
