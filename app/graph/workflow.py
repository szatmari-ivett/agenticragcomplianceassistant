from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    formatter_node,
    query_rewriter_node,
    router_node,
    synthesizer_node,
    tool_executor_node,
    verifier_node,
)
from app.graph.router import route_after_router, route_after_tool
from app.graph.state import AgentState


def build_workflow():
    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("query_rewriter", query_rewriter_node)
    graph.add_node("tool_executor", tool_executor_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("verifier", verifier_node)
    graph.add_node("formatter", formatter_node)

    graph.add_edge(START, "router")
    graph.add_conditional_edges(
        "router",
        route_after_router,
        {
            "query_rewriter": "query_rewriter",
            "tool_executor": "tool_executor",
            "formatter": "formatter",
        },
    )
    graph.add_edge("query_rewriter", "tool_executor")
    graph.add_conditional_edges(
        "tool_executor",
        route_after_tool,
        {
            "synthesizer": "synthesizer",
            "formatter": "formatter",
        },
    )
    graph.add_edge("synthesizer", "verifier")
    graph.add_edge("verifier", "formatter")
    graph.add_edge("formatter", END)

    return graph.compile()


@lru_cache(maxsize=1)
def get_workflow_app():
    return build_workflow()


def run_agent(query: str, llm_provider: str | None = None) -> AgentState:
    app = get_workflow_app()
    return app.invoke(
        {
            "query": query,
            "trace": [],
            "rag_trace": [],
            "llm_provider": llm_provider,
        }
    )
