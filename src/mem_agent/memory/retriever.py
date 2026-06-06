"""Multi-signal retrieval combining semantic, keyword, and entity scoring."""

from __future__ import annotations

import re
from typing import Optional

import numpy as np

from .types import Memory, MemoryQuery


class MultiSignalRetriever:
    """Retriever that fuses three scoring signals:

    1. Semantic similarity (vector cosine distance)
    2. Keyword overlap (BM25-style term frequency)
    3. Entity matching (named entity co-occurrence)

    Scores are normalized and combined with configurable weights.
    """

    def __init__(
        self,
        semantic_weight: float = 0.5,
        keyword_weight: float = 0.3,
        entity_weight: float = 0.2,
    ):
        total = semantic_weight + keyword_weight + entity_weight
        self._w_sem = semantic_weight / total
        self._w_kw = keyword_weight / total
        self._w_ent = entity_weight / total

    def rerank(
        self,
        query: MemoryQuery,
        candidates: list[Memory],
        distances: list[float],
    ) -> list[tuple[Memory, float]]:
        """Rerank candidates by fused multi-signal score.

        Args:
            query: The memory query.
            candidates: Candidate memories from vector search.
            distances: Cosine distances from vector search (lower = better).

        Returns:
            List of (memory, combined_score) sorted by score descending.
        """
        if not candidates:
            return []

        # 1. Semantic score: convert distance to similarity [0, 1]
        sem_scores = self._normalize(np.array([max(0, 1.0 - d) for d in distances]))

        # 2. Keyword scores
        kw_scores = self._normalize(
            np.array([self._keyword_score(query.query, m.content) for m in candidates])
        )

        # 3. Entity scores
        ent_scores = self._normalize(
            np.array([self._entity_score(query.query, m.content) for m in candidates])
        )

        # Fused score
        combined = (
            self._w_sem * sem_scores
            + self._w_kw * kw_scores
            + self._w_ent * ent_scores
        )

        scored = list(zip(candidates, combined.tolist()))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    # ------------------------------------------------------------------
    # Scoring methods
    # ------------------------------------------------------------------

    @staticmethod
    def _keyword_score(query: str, document: str) -> float:
        """Simple keyword overlap score (Jaccard-like)."""
        query_tokens = set(query.lower().split())
        doc_tokens = set(document.lower().split())
        if not query_tokens:
            return 0.0
        intersection = query_tokens & doc_tokens
        return len(intersection) / len(query_tokens)

    @staticmethod
    def _entity_score(query: str, document: str) -> float:
        """Named entity co-occurrence score.

        Simple heuristic: extract capitalized words and Chinese
        named entities (2-4 char sequences), check overlap.
        """
        # English entities: capitalized words
        en_pattern = re.compile(r"\b[A-Z][a-z]+\b")
        query_entities = set(en_pattern.findall(query))
        doc_entities = set(en_pattern.findall(document))

        # Chinese entities: 2-4 character sequences (simple heuristic)
        cn_pattern = re.compile(r"[一-鿿]{2,4}")
        query_entities.update(cn_pattern.findall(query))
        doc_entities.update(cn_pattern.findall(document))

        if not query_entities:
            return 0.0
        intersection = query_entities & doc_entities
        return len(intersection) / len(query_entities)

    @staticmethod
    def _normalize(arr: np.ndarray) -> np.ndarray:
        """Min-max normalize to [0, 1]."""
        min_v, max_v = arr.min(), arr.max()
        if max_v - min_v < 1e-8:
            return np.ones_like(arr) * 0.5
        return (arr - min_v) / (max_v - min_v)
