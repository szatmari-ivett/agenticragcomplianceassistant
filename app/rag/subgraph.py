from __future__ import annotations

from functools import lru_cache
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.domain.doc_types import infer_doc_type
from app.rag.ranking import rerank_chunks
from app.rag.retriever import retrieve_documents
from app.rag.vectorstore import RetrievedChunk


class RAGState(TypedDict, total=False):
    query: str
    rewritten_query: str
    retrieved_chunks: list[dict]
    packed_context: str
    rag_trace: list[str]


def _to_chunks(payload: list[dict]) -> list[RetrievedChunk]:
    return [
        RetrievedChunk(
            text=chunk["text"],
            source=chunk["source"],
            page=int(chunk["page"]),
            score=float(chunk["score"]),
            doc_type=chunk["doc_type"],
            title=chunk["title"],
        )
        for chunk in payload
    ]


def retrieve_node(state: RAGState) -> RAGState:
    query = state.get("rewritten_query") or state.get("query", "")
    chunks = retrieve_documents(query)
    return {
        "retrieved_chunks": [chunk.to_dict() for chunk in chunks],
        "rag_trace": state.get("rag_trace", []) + [f"Visszakeresés: {len(chunks)} találat"],
    }


def filter_node(state: RAGState) -> RAGState:
    query = state.get("rewritten_query") or state.get("query", "")
    preferred_doc_type = infer_doc_type(query)
    filtered = rerank_chunks(
        _to_chunks(state.get("retrieved_chunks", [])),
        query=query,
        preferred_doc_type=preferred_doc_type,
        top_k=4,
    )
    return {
        "retrieved_chunks": [chunk.to_dict() for chunk in filtered],
        "rag_trace": state.get("rag_trace", [])
        + [
            "Rerank/doc_type szűrés: "
            f"{len(filtered)} chunk (preferált típus: {preferred_doc_type or 'nincs'})"
        ],
    }


def pack_context_node(state: RAGState) -> RAGState:
    chunks = state.get("retrieved_chunks", [])
    packed_lines = []
    for index, chunk in enumerate(chunks, start=1):
        packed_lines.append(
            f"[{index}] {chunk['title']} ({chunk['source']}, oldal {chunk['page']}, score={chunk['score']})\n"
            f"{chunk['text']}"
        )
    packed_context = "\n\n".join(packed_lines) if packed_lines else "Nincs releváns találat."
    return {
        "packed_context": packed_context,
        "rag_trace": state.get("rag_trace", []) + ["Kontextus csomagolás kész"],
    }


def build_rag_subgraph():
    graph = StateGraph(RAGState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("filter", filter_node)
    graph.add_node("pack_context", pack_context_node)

    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "filter")
    graph.add_edge("filter", "pack_context")
    graph.add_edge("pack_context", END)
    return graph.compile()


@lru_cache(maxsize=1)
def get_rag_subgraph_app():
    return build_rag_subgraph()


def run_rag_subgraph(query: str, rewritten_query: str | None = None) -> dict:
    app = get_rag_subgraph_app()
    return app.invoke(
        {
            "query": query,
            "rewritten_query": rewritten_query or query,
            "rag_trace": [],
        }
    )
