"""TF-IDF based local search over reference chunks.

No external vector DB required -- uses scikit-learn's TfidfVectorizer for a
lightweight, fully-local retrieval baseline.
"""

import re
from dataclasses import dataclass, field

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .loader import Chunk


class ReferenceIndex:
    """In-memory TF-IDF index over reference chunks."""

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None  # sparse CSR matrix

    @property
    def is_loaded(self) -> bool:
        return len(self._chunks) > 0

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def build(self, chunks: list[Chunk]) -> None:
        """Build (or rebuild) the index from a list of chunks."""
        self._chunks = chunks
        if not chunks:
            self._vectorizer = None
            self._matrix = None
            return

        corpus = [self._prepare(c.text) for c in chunks]
        self._vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=20_000,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self._matrix = self._vectorizer.fit_transform(corpus)

    def search(self, query: str, top_k: int = 6) -> list[tuple[Chunk, float]]:
        """Return the top-k most relevant chunks for *query*, with scores."""
        if not self._chunks or self._vectorizer is None or self._matrix is None:
            return []

        q_vec = self._vectorizer.transform([self._prepare(query)])
        scores = cosine_similarity(q_vec, self._matrix).flatten()

        # Get top-k indices, highest score first.
        if top_k >= len(scores):
            top_indices = np.argsort(scores)[::-1]
        else:
            # partial argsort for efficiency
            top_indices = np.argpartition(scores, -top_k)[-top_k:]
            top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]

        results: list[tuple[Chunk, float]] = []
        for i in top_indices:
            if scores[i] > 0.0:
                results.append((self._chunks[i], float(scores[i])))

        return results

    # ------------------------------------------------------------------
    @staticmethod
    def _prepare(text: str) -> str:
        """Lowercase and lightly normalize text for TF-IDF."""
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s_&%$]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
