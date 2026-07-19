from __future__ import annotations

from app.rag.ranking import rerank_chunks
from app.rag.vectorstore import RetrievedChunk


def _chunk(doc_type: str, text: str, score: float = 0.5) -> RetrievedChunk:
    return RetrievedChunk(
        text=text,
        source=f"{doc_type}.pdf",
        page=1,
        score=score,
        doc_type=doc_type,
        title=doc_type,
    )


def test_rerank_prefers_matching_doc_type():
    chunks = [
        _chunk("belso_szabalyzat", "Belső adatvédelmi szabályzat célja az adatbiztonság.", 0.55),
        _chunk("it_biztonsag", "Információbiztonsági kézikönyv célja a védelem.", 0.56),
    ]
    ranked = rerank_chunks(
        chunks,
        query="Mi az adatvédelmi szabályzat célja?",
        preferred_doc_type="belso_szabalyzat",
        top_k=1,
    )
    assert ranked[0].doc_type == "belso_szabalyzat"
