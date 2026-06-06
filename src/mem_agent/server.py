"""MCP Server entry point for Memory MCP Server."""

from __future__ import annotations

import asyncio
from typing import Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent

from .consolidation import (
    ConsolidationEngine,
    FrequencyStrategy,
    RecencyStrategy,
)
from .memory import (
    ConsolidationReport,
    EpisodicBuffer,
    LongTermStore,
    Memory,
    MemoryImportance,
    MemoryQuery,
    MemoryType,
    MultiSignalRetriever,
)
from .tools import TOOLS
from .utils import get_config

# ------------------------------------------------------------------
# Server Setup
# ------------------------------------------------------------------

server = Server("mem-agent")

# Lazy-initialized singletons
_buffer: Optional[EpisodicBuffer] = None
_store: Optional[LongTermStore] = None
_retriever: Optional[MultiSignalRetriever] = None
_engine: Optional[ConsolidationEngine] = None


def _get_buffer() -> EpisodicBuffer:
    global _buffer
    if _buffer is None:
        _buffer = EpisodicBuffer(max_size=get_config().buffer_max_size)
    return _buffer


def _get_store() -> LongTermStore:
    global _store
    if _store is None:
        _store = LongTermStore(persist_path=get_config().chroma_persist_path)
    return _store


def _get_retriever() -> MultiSignalRetriever:
    global _retriever
    if _retriever is None:
        _retriever = MultiSignalRetriever(
            semantic_weight=get_config().semantic_weight,
            keyword_weight=get_config().keyword_weight,
            entity_weight=get_config().entity_weight,
        )
    return _retriever


def _get_engine() -> ConsolidationEngine:
    global _engine
    if _engine is None:
        strategy_map = {
            "recency": RecencyStrategy(),
            "frequency": FrequencyStrategy(),
        }
        strategy = strategy_map.get(
            get_config().default_strategy, RecencyStrategy()
        )
        _engine = ConsolidationEngine(
            buffer=_get_buffer(),
            store=_get_store(),
            strategy=strategy,
        )
    return _engine


# ------------------------------------------------------------------
# MCP Handlers
# ------------------------------------------------------------------


@server.list_tools()
async def list_tools():
    return TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Route tool calls to handlers."""
    try:
        if name == "memory_add":
            return await _handle_memory_add(arguments)
        elif name == "memory_search":
            return await _handle_memory_search(arguments)
        elif name == "memory_update":
            return await _handle_memory_update(arguments)
        elif name == "memory_forget":
            return await _handle_memory_forget(arguments)
        elif name == "memory_consolidate":
            return await _handle_memory_consolidate(arguments)
        elif name == "memory_stats":
            return await _handle_memory_stats(arguments)
        elif name == "memory_summarize":
            return await _handle_memory_summarize(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {e}")]


# ------------------------------------------------------------------
# Tool Handlers
# ------------------------------------------------------------------


async def _handle_memory_add(args: dict) -> list[TextContent]:
    """Add a memory to the episodic buffer."""
    memory_type = MemoryType(args.get("memory_type", "episodic"))
    memory = Memory(
        content=args["content"],
        memory_type=memory_type,
        session_id=args.get("session_id"),
        tool_name=args.get("tool_name"),
        extra=args.get("metadata", {}),
    )

    _get_buffer().add(memory)

    return [
        TextContent(
            type="text",
            text=f"Memory stored (id={memory.id}, type={memory_type.value})",
        )
    ]


async def _handle_memory_search(args: dict) -> list[TextContent]:
    """Search memories with multi-signal retrieval."""
    query = MemoryQuery(
        query=args["query"],
        limit=min(args.get("limit", 10), 50),
        memory_types=(
            [MemoryType(t) for t in args["memory_types"]]
            if args.get("memory_types")
            else None
        ),
        session_id=args.get("session_id"),
        tool_name=args.get("tool_name"),
    )

    # Search long-term store (dense vector search)
    # For now, use a dummy embedding (placeholder until embedding model is integrated)
    dummy_embedding = [0.0] * 384  # Placeholder dimension
    candidates = _get_store().search(query, dummy_embedding)

    # Also search buffer
    buffer_memories = _get_buffer().get_all()
    if query.memory_types:
        buffer_memories = [
            m for m in buffer_memories if m.memory_type in query.memory_types
        ]

    # Rerank with multi-signal scoring
    all_candidates = candidates + buffer_memories
    if not all_candidates:
        return [TextContent(type="text", text="No memories found.")]

    distances = [0.5] * len(all_candidates)  # Placeholder (no real embedding yet)
    reranked = _get_retriever().rerank(query, all_candidates, distances)

    # Format results
    lines = [f"Found {len(reranked)} memories:"]
    for mem, score in reranked[: query.limit]:
        lines.append(
            f"\n[{mem.memory_type}] {mem.content[:200]}"
            f"\n  id={mem.id} score={score:.3f} retrievals={mem.retrieval_count}"
        )

    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_memory_update(args: dict) -> list[TextContent]:
    """Update a memory."""
    memory_id = args["memory_id"]
    memory = _get_store().get(memory_id)
    if memory is None:
        return [TextContent(type="text", text=f"Memory {memory_id} not found.")]

    if "content" in args:
        memory.content = args["content"]
    if "importance" in args:
        memory.importance = MemoryImportance(args["importance"])

    _get_store().update(memory)
    return [TextContent(type="text", text=f"Memory {memory_id} updated.")]


async def _handle_memory_forget(args: dict) -> list[TextContent]:
    """Delete memories."""
    store = _get_store()

    if "memory_id" in args:
        store.delete(args["memory_id"])
        return [TextContent(type="text", text=f"Memory {args['memory_id']} deleted.")]

    if "session_id" in args:
        count = store.delete_by_filter({"session_id": args["session_id"]})
        return [
            TextContent(
                type="text", text=f"Deleted {count} memories from session {args['session_id']}."
            )
        ]

    if "memory_type" in args:
        count = store.delete_by_filter({"memory_type": args["memory_type"]})
        return [
            TextContent(
                type="text", text=f"Deleted {count} memories of type {args['memory_type']}."
            )
        ]

    return [TextContent(type="text", text="Specify memory_id, session_id, or memory_type.")]


async def _handle_memory_consolidate(args: dict) -> list[TextContent]:
    """Run a consolidation cycle."""
    strategy_name = args.get("strategy", "recency")

    strategy_map = {
        "recency": RecencyStrategy(),
        "frequency": FrequencyStrategy(),
        # Other strategies to be implemented
    }

    strategy = strategy_map.get(strategy_name, RecencyStrategy())
    _get_engine().strategy = strategy

    report = _get_engine().run()

    lines = [
        f"Consolidation complete ({report.strategy_name}):",
        f"  Processed: {report.memories_processed}",
        f"  Consolidated: {report.memories_consolidated}",
        f"  Forgotten: {report.memories_forgotten}",
        f"  Promoted to semantic: {report.memories_promoted}",
        f"  Duration: {report.duration_ms:.1f}ms",
    ]
    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_memory_stats(args: dict) -> list[TextContent]:
    """Return memory system statistics."""
    buffer = _get_buffer()
    store = _get_store()

    lines = [
        "=== Memory System Stats ===",
        f"Buffer size: {buffer.size} / {buffer._max_size}",
        f"Long-term store: {store.count()} memories",
    ]
    return [TextContent(type="text", text="\n".join(lines))]


async def _handle_memory_summarize(args: dict) -> list[TextContent]:
    """Summarize memories (placeholder)."""
    session_id = args.get("session_id")
    limit = args.get("limit", 20)

    memories = _get_buffer().get_all(limit=limit)
    if session_id:
        memories = [m for m in memories if m.session_id == session_id]

    if not memories:
        return [TextContent(type="text", text="No memories to summarize.")]

    # Simple concatenation summary (placeholder for LLM-based summarization)
    lines = [f"Summary of {len(memories)} memories:"]
    for m in memories:
        lines.append(f"  [{m.memory_type}] {m.content[:100]}...")

    return [TextContent(type="text", text="\n".join(lines))]


# ------------------------------------------------------------------
# Entry Point
# ------------------------------------------------------------------


async def run_server():
    """Run the MCP server via stdio."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main():
    """Main entry point."""
    asyncio.run(run_server())


if __name__ == "__main__":
    main()
