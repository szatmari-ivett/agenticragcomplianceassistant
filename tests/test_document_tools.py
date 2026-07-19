from __future__ import annotations

from app.domain.doc_types import infer_doc_type
from app.tools.document_tools import policy_validity_tool


def test_infer_belso_szabalyzat():
    assert infer_doc_type("Érvényes-e a belső adatvédelmi szabályzat?") == "belso_szabalyzat"


def test_policy_validity_single_match():
    result = policy_validity_tool(query="Érvényes-e a belső adatvédelmi szabályzat?")
    assert result["tool_name"] == "policy_validity"
    assert len(result["matches"]) == 1
    assert "GFE" in result["output"] or "Adatvédelmi" in result["output"]
