from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.ingestion.models import ExtractedDocument


class BaseLoader(ABC):
    """
    Base class for all document loaders.

    Every supported document type must inherit from this class and
    implement the `load()` method.
    """

    supported_extensions: tuple[str, ...] = ()

    @abstractmethod
    def load(self, file_path: Path) -> ExtractedDocument:
        """
        Extract a document from the given file.

        Args:
            file_path: Path to the document.

        Returns:
            ExtractedDocument containing extracted text and metadata.
        """
        raise NotImplementedError

    def validate_file(self, file_path: Path) -> None:
        """
        Validate that the file exists and has a supported extension.
        """

        if not file_path.exists():
            raise FileNotFoundError(
                f"File does not exist: {file_path}"
            )

        if not file_path.is_file():
            raise ValueError(
                f"Not a file: {file_path}"
            )

        if file_path.suffix.lower() not in self.supported_extensions:
            raise ValueError(
                f"Unsupported file type: {file_path.suffix}"
            )