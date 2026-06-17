from __future__ import annotations

from pathlib import Path

from app.ingestion.loaders.base import BaseLoader
from app.ingestion.models import ExtractedDocument


class DocumentIngestionService:
    """
    Service responsible for selecting the correct loader
    and extracting documents.
    """

    def __init__(self) -> None:
        self._loaders: dict[str, BaseLoader] = {}

    def register_loader(self, loader: BaseLoader) -> None:
        """
        Register a document loader.

        Args:
            loader: Loader instance.
        """

        for extension in loader.supported_extensions:
            self._loaders[extension] = loader

    def get_loader(self, file_path: Path) -> BaseLoader:
        """
        Return the appropriate loader for a file.
        """

        extension = file_path.suffix.lower()

        if extension not in self._loaders:
            raise ValueError(
                f"No loader registered for '{extension}' files."
            )

        return self._loaders[extension]

    def load_document(
        self,
        file_path: Path,
    ) -> ExtractedDocument:
        """
        Load a document using the correct loader.
        """

        loader = self.get_loader(file_path)

        return loader.load(file_path)