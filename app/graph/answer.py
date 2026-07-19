from __future__ import annotations

import re

from app.graph.verification import _tokens

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def synthesize_from_context(query: str, chunks: list[dict], max_sentences: int = 3) -> str:
    if not chunks:
        return "A megadott dokumentumokban nem találtam releváns információt."

    query_tokens = _tokens(query)
    scored_sentences: list[tuple[float, str, dict]] = []

    for chunk in chunks:
        for sentence in SENTENCE_SPLIT.split(chunk.get("text", "")):
            sentence = sentence.strip()
            if len(sentence) < 40:
                continue
            sentence_tokens = _tokens(sentence)
            if not sentence_tokens:
                continue
            overlap = len(query_tokens & sentence_tokens)
            score = overlap + chunk.get("score", 0.0)
            scored_sentences.append((score, sentence, chunk))

    if not scored_sentences:
        top = chunks[0]
        snippet = top.get("text", "")[:320].strip()
        return f"A releváns dokumentumrészlet alapján: {snippet}"

    scored_sentences.sort(key=lambda item: item[0], reverse=True)
    lines: list[str] = []
    seen: set[str] = set()
    for _, sentence, chunk in scored_sentences:
        key = sentence[:80]
        if key in seen:
            continue
        seen.add(key)
        lines.append(
            f"- {sentence} "
            f"({chunk.get('title', chunk.get('source'))}, oldal {chunk.get('page')})"
        )
        if len(lines) >= max_sentences:
            break

    return "A rendelkezésre álló szabályzati részletek alapján:\n" + "\n".join(lines)
