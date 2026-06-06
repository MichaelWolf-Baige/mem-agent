"""Memory type definitions — the data model for agent memory."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    """Classification of agent memories by source/function.

    Based on the taxonomy in "Memory in the Age of AI Agents" (Hu et al., 2025),
    extended with tool-use specific categories.
    """

    # --- Conversation types (from existing literature) ---
    EPISODIC = "episodic"          # Raw interaction record
    SEMANTIC = "semantic"          # Abstracted factual knowledge
    PROCEDURAL = "procedural"      # How-to knowledge / skill

    # --- Tool-use types (our extension) ---
    TOOL_OUTPUT = "tool_output"           # Result returned by a tool call
    TOOL_ERROR = "tool_error"             # Error/failure pattern from tool use
    TOOL_CHAIN = "tool_chain"             # Successful sequence of tool calls
    USER_PREFERENCE = "user_preference"   # User-specific preferences and feedback
    ENVIRONMENT_STATE = "environment_state"  # State of the external environment


class MemoryImportance(str, Enum):
    """Importance level assigned during consolidation."""
    CRITICAL = "critical"     # Must never be forgotten (e.g., user identity)
    HIGH = "high"             # Important for task success
    MEDIUM = "medium"         # Useful but not essential
    LOW = "low"               # Transient, likely to decay
    ARCHIVED = "archived"     # Deprecated / superseded


class Memory(BaseModel):
    """A single memory entry in the agent's memory system."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    memory_type: MemoryType
    importance: MemoryImportance = MemoryImportance.MEDIUM

    # Metadata
    session_id: Optional[str] = None
    agent_id: Optional[str] = None
    user_id: Optional[str] = None
    tool_name: Optional[str] = None         # For tool-use memories
    tool_call_id: Optional[str] = None       # Links to specific tool invocation

    # Retrieval stats (updated over time)
    retrieval_count: int = 0
    last_retrieved_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None

    # Consolidation metadata
    consolidation_score: float = 0.0        # Current score from active strategy
    decay_factor: float = 1.0               # Multiplicative decay (1.0 = no decay)
    consolidation_round: int = 0            # How many consolidation cycles passed

    # Storage
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    embedding: Optional[list[float]] = None  # Assigned at storage time
    extra: dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True


class MemoryQuery(BaseModel):
    """A query against the memory store."""

    query: str
    limit: int = 10
    memory_types: Optional[list[MemoryType]] = None
    importance_min: Optional[MemoryImportance] = None
    session_id: Optional[str] = None
    tool_name: Optional[str] = None
    # Multi-signal retrieval weights
    semantic_weight: float = 0.5
    keyword_weight: float = 0.3
    entity_weight: float = 0.2


class ConsolidationReport(BaseModel):
    """Result of a consolidation run."""

    strategy_name: str
    memories_processed: int
    memories_consolidated: int      # Merged into existing
    memories_forgotten: int         # Decayed below threshold
    memories_promoted: int          # Importance upgraded
    new_semantic_memories: int      # Abstracted from episodic
    duration_ms: float
    details: dict[str, Any] = Field(default_factory=dict)
