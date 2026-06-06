"""Consolidation package — strategies for memory scoring and compression."""

from .engine import (
    ConsolidationEngine,
    ConsolidationStrategy,
    FrequencyStrategy,
    RecencyStrategy,
)

__all__ = [
    "ConsolidationEngine",
    "ConsolidationStrategy",
    "RecencyStrategy",
    "FrequencyStrategy",
]
