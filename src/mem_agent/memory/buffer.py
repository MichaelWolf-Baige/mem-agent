"""Short-term episodic buffer — in-memory queue backed by SQLite."""

from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timezone
from typing import Optional

from .types import Memory, MemoryType


class EpisodicBuffer:
    """Fixed-size ring buffer for recent agent interactions.

    Stores raw episodic memories before consolidation.
    Thread-safe for single-agent usage.
    """

    def __init__(self, max_size: int = 1000):
        self._max_size = max_size
        self._buffer: deque[Memory] = deque(maxlen=max_size)
        self._lock = threading.Lock()

    def add(self, memory: Memory) -> None:
        """Add a memory to the buffer. Evicts oldest if full."""
        with self._lock:
            self._buffer.append(memory)

    def get_all(self, limit: Optional[int] = None) -> list[Memory]:
        """Get all memories in order (oldest first)."""
        with self._lock:
            items = list(self._buffer)
            if limit:
                items = items[-limit:]
            return items

    def get_by_session(self, session_id: str) -> list[Memory]:
        """Get all memories from a specific session."""
        with self._lock:
            return [m for m in self._buffer if m.session_id == session_id]

    def get_by_type(self, memory_type: MemoryType) -> list[Memory]:
        """Get memories of a specific type."""
        with self._lock:
            return [m for m in self._buffer if m.memory_type == memory_type]

    def clear(self) -> None:
        """Clear the buffer."""
        with self._lock:
            self._buffer.clear()

    def mark_retrieved(self, memory_id: str) -> None:
        """Update retrieval stats for a memory."""
        with self._lock:
            for m in self._buffer:
                if m.id == memory_id:
                    m.retrieval_count += 1
                    m.last_retrieved_at = datetime.now(timezone.utc)
                    break

    @property
    def size(self) -> int:
        return len(self._buffer)

    @property
    def is_full(self) -> bool:
        return len(self._buffer) >= self._max_size
