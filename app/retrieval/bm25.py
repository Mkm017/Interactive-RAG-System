from __future__ import annotations

import math
from collections import defaultdict

from loguru import logger


class BM25Searcher:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.documents: dict[str, str] = {}
        self.doc_freqs: dict[str, int] = defaultdict(int)
        self.doc_lengths: dict[str, int] = {}
        self.avg_doc_length: float = 0.0
        self.total_docs: int = 0

    def index(self, documents: dict[str, str]) -> None:
        self.documents = documents
        self.total_docs = len(documents)
        self.doc_freqs.clear()
        self.doc_lengths.clear()
        total_length = 0
        for doc_id, text in documents.items():
            tokens = self._tokenize(text)
            self.doc_lengths[doc_id] = len(tokens)
            total_length += len(tokens)
            unique_tokens = set(tokens)
            for token in unique_tokens:
                self.doc_freqs[token] += 1
        self.avg_doc_length = total_length / max(1, self.total_docs)
        logger.info(f"BM25 indexed {self.total_docs} documents")

    def search(self, query: str, top_k: int = 10) -> list[tuple[str, float]]:
        query_tokens = self._tokenize(query)
        scores: dict[str, float] = defaultdict(float)
        for token in query_tokens:
            df = self.doc_freqs.get(token, 0)
            if df == 0:
                continue
            idf = math.log((self.total_docs - df + 0.5) / (df + 0.5) + 1.0)
            for doc_id, doc_text in self.documents.items():
                doc_tokens = self._tokenize(doc_text)
                tf = doc_tokens.count(token)
                doc_len = self.doc_lengths[doc_id]
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_doc_length)
                scores[doc_id] += idf * numerator / max(denominator, 0.01)
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_docs[:top_k]

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return text.lower().split()