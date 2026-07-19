from __future__ import annotations

GREETING_PHRASES = ("szia", "hello", "üdv", "udv", "köszön", "kozon", "jó napot", "jo napot")
DOCUMENT_LIST_PHRASES = (
    "milyen dokumentum",
    "milyen doksik",
    "milyen pdf",
    "dokumentumok érhet",
    "dokumentumok erhet",
    "forrás",
    "forras",
    "indexelve",
)
VALIDITY_PHRASES = ("érvényes", "ervenyes", "hatályos", "hatalyos", "hatály", "hataly", "valid")


def classify_intent(query: str) -> str:
    lowered = query.lower().strip()
    if not lowered:
        return "greeting"
    if any(phrase in lowered for phrase in GREETING_PHRASES) and len(lowered.split()) <= 8:
        return "greeting"
    if any(phrase in lowered for phrase in DOCUMENT_LIST_PHRASES):
        return "document_list"
    if any(phrase in lowered for phrase in VALIDITY_PHRASES):
        return "policy_validity"
    return "policy_question"
