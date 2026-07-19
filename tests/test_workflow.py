from __future__ import annotations

from unittest.mock import patch

from app.graph.workflow import run_agent


@patch("app.graph.nodes.rag_search_tool")
def test_policy_question_uses_rag(mock_rag):
    mock_rag.return_value = {
        "tool_name": "rag_search",
        "retrieved_chunks": [
            {
                "text": "A munkáltatói ellenőrzés körébe tartozik a munkavállalók internethasználatának ellenőrzése.",
                "source": "01_naih_munkahelyi_adatvedelem.pdf",
                "page": 2,
                "score": 0.81,
                "doc_type": "adatvedelem",
                "title": "NAIH - Munkahelyi adatkezelések",
            }
        ],
        "packed_context": "mock context",
        "rag_trace": ["mock"],
    }

    result = run_agent(
        "Milyen adatkezelések tartoznak a munkáltatói ellenőrzés körébe?",
        llm_provider="dummy",
    )

    assert result["route"] == "policy_question"
    assert result["tool_name"] == "rag_search"
    assert "internethasználat" in result["final_answer"].lower()
    mock_rag.assert_called_once()
