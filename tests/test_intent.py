from __future__ import annotations

from app.graph.intent import classify_intent


def test_classify_greeting():
    assert classify_intent("Szia, miben tudsz segíteni?") == "greeting"


def test_classify_document_list():
    assert classify_intent("Milyen dokumentumok érhetők el?") == "document_list"


def test_classify_policy_validity():
    assert classify_intent("Érvényes-e a belső adatvédelmi szabályzat?") == "policy_validity"


def test_classify_policy_question():
    assert (
        classify_intent("Milyen adatkezelések tartoznak a munkáltatói ellenőrzés körébe?")
        == "policy_question"
    )
