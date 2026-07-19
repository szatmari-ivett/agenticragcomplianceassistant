from __future__ import annotations

from app.graph.state import AgentState


def route_after_router(state: AgentState) -> str:
    route = state.get("route", "policy_question")
    if route == "greeting":
        return "formatter"
    if route == "document_list":
        return "tool_executor"
    if route == "policy_validity":
        return "tool_executor"
    return "query_rewriter"


def route_after_tool(state: AgentState) -> str:
    if state.get("route") == "document_list":
        return "formatter"
    return "synthesizer"
