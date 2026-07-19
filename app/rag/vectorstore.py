from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from app.config import load_config, resolve_path


@dataclass
class RetrievedChunk:
    text: str
    source: str
    page: int
    score: float
    doc_type: str
    title: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "source": self.source,
            "page": self.page,
            "score": self.score,
            "doc_type": self.doc_type,
            "title": self.title,
        }


class VectorStore:
    def __init__(self) -> None:
        config = load_config()
        self.config = config
        self.persist_dir = str(resolve_path(config["paths"]["chroma_persist"]))
        self.collection_name = "compliance_docs"
        self.embedding_model = config["rag"]["embedding_model"]
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=self.embedding_model
        )
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(
        self,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        self.collection.add(ids=ids, documents=documents, metadatas=metadatas)

    def query(self, query_text: str, top_k: int) -> list[RetrievedChunk]:
        result = self.collection.query(
            query_texts=[query_text],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        chunks: list[RetrievedChunk] = []
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        threshold = float(self.config["rag"]["score_threshold"])
        for document, metadata, distance in zip(documents, metadatas, distances):
            score = 1.0 - float(distance)
            if score < threshold:
                continue
            chunks.append(
                RetrievedChunk(
                    text=document,
                    source=metadata.get("source", "unknown"),
                    page=int(metadata.get("page", 0)),
                    score=round(score, 4),
                    doc_type=metadata.get("doc_type", "unknown"),
                    title=metadata.get("title", metadata.get("source", "unknown")),
                )
            )
        return chunks

    def count(self) -> int:
        return self.collection.count()


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    return VectorStore()
