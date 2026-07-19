from __future__ import annotations

from app.llm.base import LLMClient


class DummyLLMClient(LLMClient):
    """Compatibility client kept for optional explicit dummy provider usage."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return (
            "A dummy LLM provider jelenleg csak fallbackként maradt fenn. "
            "A fő workflow determinisztikus rewrite/verify/szintézis modulokat használ; "
            "Ollama esetén valódi LLM generálás történik."
        )
