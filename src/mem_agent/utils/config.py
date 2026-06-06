"""Global configuration for mem-agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    """Configuration for Memory MCP Server."""

    # Storage
    chroma_persist_path: str = field(
        default_factory=lambda: os.environ.get(
            "MEM_AGENT_CHROMA_PATH", "./data/chroma"
        )
    )

    # Buffer
    buffer_max_size: int = field(
        default_factory=lambda: int(os.environ.get("MEM_AGENT_BUFFER_SIZE", "1000"))
    )

    # Consolidation
    default_strategy: str = field(
        default_factory=lambda: os.environ.get("MEM_AGENT_STRATEGY", "recency")
    )
    auto_consolidate: bool = True
    consolidate_on_buffer_full: bool = True
    consolidate_on_session_end: bool = True

    # Retrieval
    semantic_weight: float = 0.5
    keyword_weight: float = 0.3
    entity_weight: float = 0.2
    default_search_limit: int = 10

    # LLM (for importance scoring)
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = field(
        default_factory=lambda: os.environ.get("OPENAI_API_KEY", "")
    )


# Global singleton
_config: Config | None = None


def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config()
    return _config
