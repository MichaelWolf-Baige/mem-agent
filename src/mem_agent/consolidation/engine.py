"""Memory consolidation — convert episodic buffer to long-term semantic knowledge."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from mem_agent.memory.buffer import EpisodicBuffer
from mem_agent.memory.store import LongTermStore
from mem_agent.memory.types import ConsolidationReport, Memory, MemoryType


class ConsolidationEngine:
    """Orchestrates the consolidation pipeline.

    Consolidation is the process of converting raw episodic memories
    in the short-term buffer into structured, compressed knowledge
    in the long-term store. This involves:

    1. Scoring: Assign consolidation scores using active strategy
    2. Merging: Combine semantically similar memories
    3. Abstracting: Extract patterns and facts from episodes
    4. Forgetting: Decay or remove low-value memories
    """

    def __init__(
        self,
        buffer: EpisodicBuffer,
        store: LongTermStore,
        strategy: ConsolidationStrategy | None = None,
    ):
        self.buffer = buffer
        self.store = store
        self.strategy: ConsolidationStrategy = strategy or RecencyStrategy()

    def run(self) -> ConsolidationReport:
        """Execute one consolidation cycle."""
        start = time.time()
        memories = self.buffer.get_all()
        report = ConsolidationReport(
            strategy_name=self.strategy.name,
            memories_processed=len(memories),
            memories_consolidated=0,
            memories_forgotten=0,
            memories_promoted=0,
            new_semantic_memories=0,
            duration_ms=0.0,
        )

        if not memories:
            report.duration_ms = (time.time() - start) * 1000
            return report

        # Score all memories
        scored = self.strategy.score(memories)

        # Merge similar memories (semantic similarity > 0.9)
        merged = self._merge_similar(scored)

        # Promote high-score memories to semantic
        for mem, score in merged:
            if score > 0.8 and mem.memory_type == MemoryType.EPISODIC:
                mem.memory_type = MemoryType.SEMANTIC
                report.memories_promoted += 1

        # Apply decay to low-score memories
        for mem, score in merged:
            if score < 0.1:
                mem.decay_factor *= 0.5
                if mem.decay_factor < 0.1:
                    report.memories_forgotten += 1
                    continue
            mem.consolidation_score = score
            mem.consolidation_round += 1

        report.memories_consolidated = len(merged)
        report.duration_ms = (time.time() - start) * 1000
        return report

    def _merge_similar(
        self, scored: list[tuple[Memory, float]]
    ) -> list[tuple[Memory, float]]:
        """Placeholder: merge semantically similar memories."""
        # TODO: Implement semantic merging with embedding similarity
        return scored


# ------------------------------------------------------------------
# Strategy Interface
# ------------------------------------------------------------------


class ConsolidationStrategy:
    """Base class for consolidation strategies."""

    name: str = "base"

    def score(self, memories: list[Memory]) -> list[tuple[Memory, float]]:
        """Score each memory. Higher = more worth keeping."""
        raise NotImplementedError


class RecencyStrategy(ConsolidationStrategy):
    """Newer memories score higher."""

    name = "recency"

    def score(self, memories: list[Memory]) -> list[tuple[Memory, float]]:
        if not memories:
            return []

        now = datetime.now(timezone.utc)
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        now_ts = (now - epoch).total_seconds()
        timestamps = [(m.created_at - epoch).total_seconds() for m in memories]
        max_age = max(now_ts - ts for ts in timestamps) or 1.0

        scores = [1.0 - (now_ts - ts) / max_age for ts in timestamps]
        return list(zip(memories, scores))


class FrequencyStrategy(ConsolidationStrategy):
    """More frequently retrieved memories score higher."""

    name = "frequency"

    def score(self, memories: list[Memory]) -> list[tuple[Memory, float]]:
        if not memories:
            return []
        max_count = max(m.retrieval_count for m in memories) or 1
        scores = [m.retrieval_count / max_count for m in memories]
        return list(zip(memories, scores))
