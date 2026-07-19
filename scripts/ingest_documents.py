from __future__ import annotations

import argparse

from app.rag.ingest import ingest_documents
from app.rag.vectorstore import get_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PDF documents into ChromaDB")
    parser.add_argument("--reset", action="store_true", help="Rebuild the vector index")
    args = parser.parse_args()

    stats = ingest_documents(reset=args.reset)
    get_vector_store.cache_clear()
    print(f"Ingest complete: {stats['documents']} documents, {stats['chunks']} chunks")


if __name__ == "__main__":
    main()
