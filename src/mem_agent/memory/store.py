"""Long-term memory store backed by ChromaDB + SQLite entity index."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from .types import Memory, MemoryQuery, MemoryType


class LongTermStore:
    """Persistent memory storage with vector search.

    Uses ChromaDB for semantic vector storage and a simple
    in-memory index for metadata filtering (SQLite planned).
    """

    COLLECTION_NAME = "agent_memories"

    def __init__(self, persist_path: str = "./data/chroma"):
        self._client = chromadb.PersistentClient(
            path=persist_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add(self, memory: Memory, embedding: list[float]) -> None:
        """Store a memory with its embedding."""
        memory.embedding = embedding
        self._collection.add(
            ids=[memory.id],
            embeddings=[embedding],
            metadatas=[self._memory_to_metadata(memory)],
            documents=[memory.content],
        )

    def search(self, query: MemoryQuery, embedding: list[float]) -> list[Memory]:
        """Semantic search over stored memories."""
        where_filter = self._build_where_filter(query)

        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=query.limit,
            where=where_filter if where_filter else None,
            include=["documents", "metadatas", "distances", "embeddings"],
        )

        memories: list[Memory] = []
        if not results["ids"] or not results["ids"][0]:
            return memories

        for i, mem_id in enumerate(results["ids"][0]):
            meta = results["metadatas"][0][i] or {}
            memory = self._metadata_to_memory(mem_id, meta)
            memory.content = results["documents"][0][i] or ""
            if results["embeddings"] and results["embeddings"][0]:
                memory.embedding = results["embeddings"][0][i]
            memories.append(memory)

        return memories

    def update(self, memory: Memory) -> None:
        """Update a memory's metadata and content."""
        self._collection.update(
            ids=[memory.id],
            metadatas=[self._memory_to_metadata(memory)],
            documents=[memory.content],
        )

    def delete(self, memory_id: str) -> None:
        """Delete a single memory."""
        self._collection.delete(ids=[memory_id])

    def delete_by_filter(self, where_filter: dict) -> int:
        """Delete memories matching a filter. Returns count deleted."""
        results = self._collection.get(where=where_filter)
        if results["ids"]:
            self._collection.delete(ids=results["ids"])
        return len(results["ids"]) if results["ids"] else 0

    def get(self, memory_id: str) -> Optional[Memory]:
        """Get a single memory by ID."""
        results = self._collection.get(
            ids=[memory_id],
            include=["documents", "metadatas", "embeddings"],
        )
        if not results["ids"]:
            return None
        meta = results["metadatas"][0] or {}
        memory = self._metadata_to_memory(memory_id, meta)
        memory.content = results["documents"][0] or ""
        return memory

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def count(self) -> int:
        return self._collection.count()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _memory_to_metadata(m: Memory) -> dict:
        return {
            "memory_type": m.memory_type,
            "importance": m.importance,
            "session_id": m.session_id or "",
            "agent_id": m.agent_id or "",
            "user_id": m.user_id or "",
            "tool_name": m.tool_name or "",
            "retrieval_count": m.retrieval_count,
            "consolidation_score": m.consolidation_score,
            "decay_factor": m.decay_factor,
            "consolidation_round": m.consolidation_round,
            "created_at": m.created_at.isoformat() if m.created_at else "",
        }

    @staticmethod
    def _metadata_to_memory(mem_id: str, meta: dict) -> Memory:
        return Memory(
            id=mem_id,
            content="",  # filled in by caller
            memory_type=MemoryType(meta.get("memory_type", "episodic")),
            importance=meta.get("importance", "medium"),
            session_id=meta.get("session_id") or None,
            agent_id=meta.get("agent_id") or None,
            user_id=meta.get("user_id") or None,
            tool_name=meta.get("tool_name") or None,
            retrieval_count=meta.get("retrieval_count", 0),
            consolidation_score=meta.get("consolidation_score", 0.0),
            decay_factor=meta.get("decay_factor", 1.0),
            consolidation_round=meta.get("consolidation_round", 0),
            created_at=datetime.fromisoformat(meta["created_at"])
            if meta.get("created_at")
            else datetime.now(timezone.utc),
        )

    @staticmethod
    def _build_where_filter(query: MemoryQuery) -> Optional[dict]:
        """Build ChromaDB where filter from query parameters."""
        conditions = []

        if query.memory_types:
            types = [t.value for t in query.memory_types]
            if len(types) == 1:
                conditions.append({"memory_type": types[0]})
            else:
                conditions.append({"$or": [{"memory_type": t} for t in types]})

        if query.importance_min:
            # Importance levels ordered by priority
            order = ["critical", "high", "medium", "low", "archived"]
            min_idx = order.index(query.importance_min)
            allowed = order[: min_idx + 1]
            if len(allowed) == 1:
                conditions.append({"importance": allowed[0]})
            else:
                conditions.append({"$or": [{"importance": a} for a in allowed]})

        if query.session_id:
            conditions.append({"session_id": query.session_id})

        if query.tool_name:
            conditions.append({"tool_name": query.tool_name})

        if not conditions:
            return None
        if len(conditions) == 1:
            return conditions[0]
        return {"$and": conditions}
