from __future__ import annotations

import re

FILLER_PATTERN = re.compile(
    r"\b(kérdezném|kerdeznem|szeretném|szeretnem|tudnád|tudnad|meg| hogy| lenne| volna)\b",
    flags=re.IGNORECASE,
)


def rewrite_query(query: str) -> str:
    cleaned = FILLER_PATTERN.sub(" ", query)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?!.,")
    if not cleaned:
        return query.strip()
    return cleaned[0].upper() + cleaned[1:] if cleaned else query.strip()
