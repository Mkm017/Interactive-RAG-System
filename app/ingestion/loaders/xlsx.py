from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import uuid4
import pandas as pd

from app.ingestion.loaders.base import BaseLoader
from app.ingestion.models import (
    DocumentMetadata,
    ExtractedDocument,
)


class XlsxLoader(BaseLoader):
    """
    Production XLSX loader using pandas and openpyxl.

    Features:
    - Multi-sheet parsing
    - Tabular structure extraction (CSV formatted tables)
    - Cell metadata counts
    """

    supported_extensions = (".xlsx", ".xls")

    def load(self, file_path: Path) -> ExtractedDocument:
        """
        Load an Excel spreadsheet.

        Args:
            file_path: Path to Excel spreadsheet.

        Returns:
            ExtractedDocument
        """
        self.validate_file(file_path)

        try:
            # Load Excel workbook
            xlsx = pd.ExcelFile(file_path, engine="openpyxl")
            sheets_text: list[str] = []

            for sheet_name in xlsx.sheet_names:
                df = pd.read_excel(xlsx, sheet_name=sheet_name)
                if df.empty:
                    continue

                # Add sheet boundaries header for LLM reading
                sheets_text.append(f"--- Sheet: {sheet_name} ---")
                
                # Convert sheet rows to structured CSV format (standard for LLM query retrieval)
                csv_representation = df.to_csv(index=False)
                sheets_text.append(csv_representation.strip())
                sheets_text.append("\n")

            full_text = "\n".join(sheets_text).strip()

            document_metadata = DocumentMetadata(
                filename=file_path.name,
                file_type="xlsx",
                file_size=file_path.stat().st_size,
                pages=len(xlsx.sheet_names), # Sheet count mapped to page count
                author=None,
                title=None,
                subject=None,
                creator=None,
                producer=None,
                created_at=datetime.fromtimestamp(file_path.stat().st_ctime),
                modified_at=datetime.fromtimestamp(file_path.stat().st_mtime),
                additional_metadata={
                    "sheet_names": xlsx.sheet_names,
                    "sheets_count": len(xlsx.sheet_names),
                },
            )

            return ExtractedDocument(
                document_id=str(uuid4()),
                source_path=str(file_path),
                text=full_text,
                metadata=document_metadata,
            )

        except Exception as e:
            raise RuntimeError(f"Failed to load Excel spreadsheet '{file_path.name}': {e}")
