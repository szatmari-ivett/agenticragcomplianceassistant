from __future__ import annotations

import re

TOKEN_PATTERN = re.compile(r"[a-záéíóöőúüű0-9]{4,}", flags=re.IGNORECASE)


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_PATTERN.findall(text)}


def verify_answer_against_sources(answer: str, sources: list[dict]) -> tuple[bool, float]:
    if not answer.strip() or not sources:
        return False, 0.0

    answer_tokens = _tokens(answer)
    if not answer_tokens:
        return False, 0.0

    source_tokens: set[str] = set()
    for source in sources:
        source_tokens.update(_tokens(source.get("text", "")))

    if not source_tokens:
        return False, 0.0

    overlap = answer_tokens & source_tokens
    confidence = len(overlap) / max(len(answer_tokens), 1)
    verified = confidence >= 0.15 and len(overlap) >= 2
    return verified, round(min(confidence, 1.0), 3)
