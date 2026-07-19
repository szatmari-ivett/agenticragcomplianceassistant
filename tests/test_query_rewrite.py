from __future__ import annotations

from app.graph.query_rewrite import rewrite_query


def test_rewrite_removes_filler_words():
    rewritten = rewrite_query("Kérdezném, hogy mi a heti pihenőidő minimális hossza?")
    assert "Kérdezném" not in rewritten
    assert "pihenőidő" in rewritten.lower()
