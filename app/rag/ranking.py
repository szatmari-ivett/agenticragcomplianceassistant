from __future__ import annotations

import re

from app.rag.vectorstore import RetrievedChunk

TOKEN_PATTERN = re.compile(r"[a-záéíóöőúüű0-9]{4,}", flags=re.IGNORECASE)


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_PATTERN.findall(text)}


def rerank_chunks(
    chunks: list[RetrievedChunk],
    query: str,
    preferred_doc_type: str | None = None,
    top_k: int = 4,
    doc_type_boost: float = 0.08,
) -> list[RetrievedChunk]:
    if not chunks:
        return []

    query_tokens = _tokens(query)
    scored: list[tuple[float, RetrievedChunk]] = []

    for chunk in chunks:
        score = chunk.score
        if preferred_doc_type and chunk.doc_type == preferred_doc_type:
            score += doc_type_boost

        chunk_tokens = _tokens(chunk.text)
        if query_tokens and chunk_tokens:
            overlap_ratio = len(query_tokens & chunk_tokens) / len(query_tokens)
            score += overlap_ratio * 0.12

        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)

    deduped: list[RetrievedChunk] = []
    seen: set[tuple[str, int]] = set()
    for adjusted_score, chunk in scored:
        key = (chunk.source, chunk.page)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(
            RetrievedChunk(
                text=chunk.text,
                source=chunk.source,
                page=chunk.page,
                score=round(adjusted_score, 4),
                doc_type=chunk.doc_type,
                title=chunk.title,
            )
        )
        if len(deduped) >= top_k:
            break

    return deduped
