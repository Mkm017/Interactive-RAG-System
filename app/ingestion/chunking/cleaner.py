from __future__ import annotations

import re


class TextCleaner:
    """
    Utility class responsible for cleaning extracted document text
    before chunking.
    """

    MULTIPLE_SPACES = re.compile(r"[ \t]+")
    MULTIPLE_NEWLINES = re.compile(r"\n{3,}")
    NON_PRINTABLE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")

    @classmethod
    def clean(cls, text: str) -> str:
        """
        Clean extracted text.

        Operations:
        - Normalize line endings
        - Remove non-printable characters
        - Remove extra spaces
        - Normalize blank lines
        - Strip leading/trailing whitespace

        Args:
            text: Raw extracted text.

        Returns:
            Cleaned text.
        """

        if not text:
            return ""

        # Normalize line endings
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # Remove non printable characters
        text = cls.NON_PRINTABLE.sub("", text)

        # Replace tabs with spaces
        text = text.replace("\t", " ")

        # Remove repeated spaces
        text = cls.MULTIPLE_SPACES.sub(" ", text)

        # Remove excessive blank lines
        text = cls.MULTIPLE_NEWLINES.sub("\n\n", text)

        return text.strip()