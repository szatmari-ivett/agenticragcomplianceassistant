from __future__ import annotations

from app.graph.answer import synthesize_from_context
from app.graph.intent import classify_intent
from app.graph.query_rewrite import rewrite_query
from app.graph.state import AgentState
from app.graph.verification import verify_answer_against_sources
from app.llm.factory import get_llm_client
from app.tools.document_tools import document_catalog_tool, policy_validity_tool
from app.tools.rag_tool import rag_search_tool


def _append_trace(state: AgentState, message: str) -> list[str]:
    return [message]


def router_node(state: AgentState) -> AgentState:
    query = state.get("query", "")
    intent = classify_intent(query)
    return {
        "intent": intent,
        "route": intent,
        "trace": _append_trace(state, f"Router -> intent={intent}, route={intent}"),
    }


def query_rewriter_node(state: AgentState) -> AgentState:
    query = state.get("query", "")
    rewritten = rewrite_query(query)
    return {
        "rewritten_query": rewritten,
        "trace": _append_trace(state, f"Query rewriter -> {rewritten}"),
    }


def tool_executor_node(state: AgentState) -> AgentState:
    route = state.get("route", "policy_question")
    query = state.get("query", "")

    if route == "document_list":
        result = document_catalog_tool()
        return {
            "tool_name": result["tool_name"],
            "tool_output": result["output"],
            "sources": [],
            "trace": _append_trace(state, "Tool executor -> document_catalog"),
        }

    if route == "policy_validity":
        result = policy_validity_tool(query=query)
        return {
            "tool_name": result["tool_name"],
            "tool_output": result["output"],
            "sources": [],
            "trace": _append_trace(state, "Tool executor -> policy_validity"),
        }

    rag_result = rag_search_tool(query=query, rewritten_query=state.get("rewritten_query", query))
    return {
        "tool_name": rag_result["tool_name"],
        "retrieved_chunks": rag_result["retrieved_chunks"],
        "packed_context": rag_result["packed_context"],
        "rag_trace": rag_result["rag_trace"],
        "trace": _append_trace(state, "Tool executor -> rag_search"),
    }


def synthesizer_node(state: AgentState) -> AgentState:
    query = state.get("query", "")
    sources = state.get("retrieved_chunks", [])
    provider = state.get("llm_provider") or "dummy"

    if provider == "ollama":
        llm = get_llm_client("ollama")
        context = state.get("packed_context") or state.get("tool_output", "")
        prompt = (
            "Kontextus:\n"
            f"{context}\n\n"
            f"Kérdés: {query}\n\n"
            "Adj rövid, magyar, forrásközpontú választ."
        )
        draft = llm.generate(
            "Te egy belső compliance asszisztens vagy. Csak a megadott kontextus alapján válaszolj magyarul.",
            prompt,
        )
    else:
        draft = synthesize_from_context(query=query, chunks=sources)

    return {
        "draft_answer": draft,
        "sources": sources,
        "trace": _append_trace(state, "Synthesizer -> válasz draft elkészült"),
    }


def verifier_node(state: AgentState) -> AgentState:
    draft = state.get("draft_answer", "")
    sources = state.get("sources", [])
    verified, confidence = verify_answer_against_sources(draft, sources)
    return {
        "verified": verified,
        "confidence": confidence,
        "trace": _append_trace(
            state,
            f"Verifier -> verified={verified}, confidence={confidence:.2f}",
        ),
    }


def formatter_node(state: AgentState) -> AgentState:
    route = state.get("route", "policy_question")
    if route == "greeting":
        final = (
            "Üdvözöljük a DemoCorp Compliance Asszisztensben! "
            "Tegyen fel kérdést HR, adatvédelmi vagy IT biztonsági témában."
        )
    elif route in {"document_list", "policy_validity"}:
        final = state.get("tool_output", "Nincs elérhető kimenet.")
    else:
        final = state.get("draft_answer", "Sajnos nem találtam megfelelő választ.")
        if state.get("verified") is False:
            final += (
                "\n\nMegjegyzés: a válasz és a visszakeresett források közötti egyezés gyenge; "
                "ellenőrizze a chunkokat a RAG panelen."
            )
        sources = state.get("sources", [])
        if sources:
            refs = [
                f"- {item['title']} ({item['source']}, oldal {item['page']}, score={item['score']})"
                for item in sources[:3]
            ]
            final += "\n\nForrások:\n" + "\n".join(refs)

    return {
        "final_answer": final,
        "trace": _append_trace(state, "Formatter -> végső válasz"),
    }
