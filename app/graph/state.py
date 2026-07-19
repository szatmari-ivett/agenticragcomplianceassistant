from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict


class AgentState(TypedDict, total=False):
    query: str
    intent: str
    route: Literal["greeting", "policy_question", "document_list", "policy_validity"]
    rewritten_query: str
    retrieved_chunks: list[dict]
    packed_context: str
    tool_name: str
    tool_output: str
    draft_answer: str
    verified: bool
    confidence: float
    final_answer: str
    sources: list[dict]
    trace: Annotated[list[str], operator.add]
    rag_trace: Annotated[list[str], operator.add]
    llm_provider: str
