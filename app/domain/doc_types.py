from __future__ import annotations

DOC_TYPE_ALIASES: dict[str, tuple[str, ...]] = {
    "belso_szabalyzat": (
        "belső adatvédelmi",
        "belső szabályzat",
        "belso szabalyzat",
        "adatvédelmi szabályzat",
        "gfe",
        "egyetemi adatvédelmi",
    ),
    "adatvedelem": (
        "munkahelyi adat",
        "munkavállaló ellenőrzés",
        "munkaltatoi ellenorzes",
        "naih munkahelyi",
        "munkahelyi adatkezel",
    ),
    "munkajog": (
        "munkaszerződés",
        "munkaszerodés",
        "szabadság",
        "pihenőidő",
        "munkajog",
        "maszsz",
    ),
    "it_biztonsag": (
        "információbiztonság",
        "informaciobiztonsag",
        "informatikai biztonság",
        "nki",
    ),
    "gdpr": ("gdpr", "bejelentés", "bejelentes", "online bejelentő", "online bejelento"),
}


def infer_doc_type(query: str) -> str | None:
    lowered = query.lower()
    best_type: str | None = None
    best_len = 0
    for doc_type, aliases in DOC_TYPE_ALIASES.items():
        for alias in aliases:
            if alias in lowered and len(alias) > best_len:
                best_type = doc_type
                best_len = len(alias)
    return best_type
