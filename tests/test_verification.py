from __future__ import annotations

from app.graph.verification import verify_answer_against_sources


def test_verify_detects_supported_answer():
    sources = [
        {
            "text": "A munkáltatói ellenőrzés körébe tartozik a munkavállalók internethasználatának ellenőrzése.",
        }
    ]
    answer = "A munkáltatói ellenőrzés internethasználat ellenőrzést is tartalmazhat."
    verified, confidence = verify_answer_against_sources(answer, sources)
    assert verified is True
    assert confidence > 0.15


def test_verify_rejects_unsupported_answer():
    sources = [{"text": "A NKI kézikönyv célja a védelmi intézkedések magyarázata."}]
    answer = "A heti pihenőidő minimum 48 óra."
    verified, confidence = verify_answer_against_sources(answer, sources)
    assert verified is False
