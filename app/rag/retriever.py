from __future__ import annotations

from app.config import load_config
from app.domain.doc_types import infer_doc_type
from app.rag.ranking import rerank_chunks
from app.rag.vectorstore import RetrievedChunk, get_vector_store


def retrieve_documents(
    query: str,
    top_k: int | None = None,
    preferred_doc_type: str | None = None,
) -> list[RetrievedChunk]:
    config = load_config()
    rag_cfg = config["rag"]
    final_top_k = top_k or int(rag_cfg["top_k"])
    candidate_k = final_top_k * int(rag_cfg.get("candidate_multiplier", 2))
    doc_type = preferred_doc_type or infer_doc_type(query)

    store = get_vector_store()
    candidates = store.query(query_text=query, top_k=candidate_k)
    return rerank_chunks(
        candidates,
        query=query,
        preferred_doc_type=doc_type,
        top_k=final_top_k,
        doc_type_boost=float(rag_cfg.get("doc_type_boost", 0.08)),
    )
