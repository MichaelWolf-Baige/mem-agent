"""MCP Tool definitions for Memory MCP Server."""

from __future__ import annotations

from mcp.types import Tool

# ------------------------------------------------------------------
# Tool Definitions
# ------------------------------------------------------------------

TOOLS = [
    Tool(
        name="memory_add",
        description="Add a new memory. Stores raw interaction data into the short-term episodic buffer. "
        "Supports different memory types: episodic (raw record), tool_output, tool_error, "
        "tool_chain, user_preference, and environment_state.",
        inputSchema={
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "The memory content to store.",
                },
                "memory_type": {
                    "type": "string",
                    "enum": [
                        "episodic",
                        "semantic",
                        "procedural",
                        "tool_output",
                        "tool_error",
                        "tool_chain",
                        "user_preference",
                        "environment_state",
                    ],
                    "default": "episodic",
                    "description": "Type of memory (default: episodic).",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional session identifier to group related memories.",
                },
                "tool_name": {
                    "type": "string",
                    "description": "For tool-use memories: name of the tool that was called.",
                },
                "metadata": {
                    "type": "object",
                    "description": "Optional extra metadata as key-value pairs.",
                },
            },
            "required": ["content"],
        },
    ),
    Tool(
        name="memory_search",
        description="Search memories using multi-signal retrieval (semantic + keyword + entity). "
        "Returns ranked results with relevance scores.",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query — natural language description of what to find.",
                },
                "limit": {
                    "type": "integer",
                    "default": 10,
                    "description": "Maximum number of results (1-50).",
                },
                "memory_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "episodic",
                            "semantic",
                            "procedural",
                            "tool_output",
                            "tool_error",
                            "tool_chain",
                            "user_preference",
                            "environment_state",
                        ],
                    },
                    "description": "Filter by memory types. Empty = all types.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Filter memories from a specific session.",
                },
                "tool_name": {
                    "type": "string",
                    "description": "Filter memories related to a specific tool.",
                },
            },
            "required": ["query"],
        },
    ),
    Tool(
        name="memory_update",
        description="Update an existing memory's content or metadata.",
        inputSchema={
            "type": "object",
            "properties": {
                "memory_id": {
                    "type": "string",
                    "description": "ID of the memory to update.",
                },
                "content": {
                    "type": "string",
                    "description": "New content (if changing).",
                },
                "importance": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "archived"],
                    "description": "New importance level.",
                },
            },
            "required": ["memory_id"],
        },
    ),
    Tool(
        name="memory_forget",
        description="Delete one or more memories. Use with caution — forgotten memories cannot be recovered.",
        inputSchema={
            "type": "object",
            "properties": {
                "memory_id": {
                    "type": "string",
                    "description": "ID of a single memory to delete.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Delete all memories from a session.",
                },
                "memory_type": {
                    "type": "string",
                    "description": "Delete all memories of a specific type.",
                },
            },
        },
    ),
    Tool(
        name="memory_consolidate",
        description="Manually trigger a memory consolidation cycle. Scores, merges, and prunes "
        "memories from the short-term buffer into long-term storage.",
        inputSchema={
            "type": "object",
            "properties": {
                "strategy": {
                    "type": "string",
                    "enum": ["recency", "frequency", "importance", "surprise", "utility", "hybrid"],
                    "default": "recency",
                    "description": "Consolidation strategy to use (default: recency).",
                }
            },
        },
    ),
    Tool(
        name="memory_stats",
        description="Get memory system statistics: buffer size, long-term store count, and breakdown by type.",
        inputSchema={"type": "object", "properties": {}},
    ),
    Tool(
        name="memory_summarize",
        description="Generate a summary of memories from a session or time range.",
        inputSchema={
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Summarize memories from a specific session.",
                },
                "limit": {
                    "type": "integer",
                    "default": 20,
                    "description": "Number of memories to include in summary.",
                },
            },
        },
    ),
]
