from __future__ import annotations

from app.rag.subgraph import run_rag_subgraph


def rag_search_tool(query: str, rewritten_query: str | None = None) -> dict:
    result = run_rag_subgraph(query=query, rewritten_query=rewritten_query)
    return {
        "tool_name": "rag_search",
        "retrieved_chunks": result.get("retrieved_chunks", []),
        "packed_context": result.get("packed_context", ""),
        "rag_trace": result.get("rag_trace", []),
    }
