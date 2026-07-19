from __future__ import annotations

from app.graph.answer import synthesize_from_context


def test_synthesize_extracts_relevant_sentence():
    chunks = [
        {
            "text": "A munkáltatói ellenőrzés körébe tartozik a munkavállalók internethasználatának ellenőrzése.",
            "title": "NAIH",
            "source": "01.pdf",
            "page": 3,
            "score": 0.8,
        }
    ]
    answer = synthesize_from_context(
        "Milyen adatkezelések tartoznak a munkáltatói ellenőrzés körébe?",
        chunks,
    )
    assert "munkáltatói ellenőrzés" in answer.lower()
