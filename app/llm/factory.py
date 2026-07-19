from __future__ import annotations

from app.config import load_config
from app.llm.base import LLMClient
from app.llm.dummy_llm import DummyLLMClient
from app.llm.ollama_client import OllamaLLMClient


def get_llm_client(provider: str | None = None) -> LLMClient:
    config = load_config()
    llm_cfg = config["llm"]
    selected = provider or llm_cfg.get("provider", "dummy")

    if selected == "ollama":
        return OllamaLLMClient(
            base_url=llm_cfg["ollama_base_url"],
            model=llm_cfg["ollama_model"],
        )
    return DummyLLMClient()
