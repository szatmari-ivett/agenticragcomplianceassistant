from __future__ import annotations

import hashlib
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import load_config, resolve_path
from app.rag.vectorstore import VectorStore, get_vector_store


def _extract_pdf_text(pdf_path: Path) -> list[tuple[int, str]]:
    reader = PdfReader(str(pdf_path))
    pages: list[tuple[int, str]] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        cleaned = " ".join(text.split())
        if cleaned:
            pages.append((index, cleaned))
    return pages


def ingest_documents(reset: bool = False) -> dict[str, int]:
    config = load_config()
    raw_dir = resolve_path(config["paths"]["raw_documents"])
    chroma_dir = resolve_path(config["paths"]["chroma_persist"])

    if reset:
        get_vector_store.cache_clear()

    if reset and chroma_dir.exists():
        for item in chroma_dir.iterdir():
            if item.is_file():
                item.unlink()
            elif item.is_dir():
                import shutil

                shutil.rmtree(item)

    store = get_vector_store()
    if not reset and store.count() > 0:
        return {"documents": len(config["documents"]), "chunks": store.count()}

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=int(config["rag"]["chunk_size"]),
        chunk_overlap=int(config["rag"]["chunk_overlap"]),
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    doc_meta = {item["file"]: item for item in config["documents"]}
    total_chunks = 0

    for pdf_path in sorted(raw_dir.glob("*.pdf")):
        meta = doc_meta.get(pdf_path.name, {})
        pages = _extract_pdf_text(pdf_path)
        for page_number, page_text in pages:
            chunks = splitter.split_text(page_text)
            ids: list[str] = []
            documents: list[str] = []
            metadatas: list[dict[str, str | int]] = []

            for chunk_index, chunk in enumerate(chunks):
                chunk_id = hashlib.md5(
                    f"{pdf_path.name}:{page_number}:{chunk_index}:{chunk[:80]}".encode()
                ).hexdigest()
                ids.append(chunk_id)
                documents.append(chunk)
                metadatas.append(
                    {
                        "source": pdf_path.name,
                        "page": page_number,
                        "chunk_index": chunk_index,
                        "doc_type": meta.get("doc_type", "unknown"),
                        "title": meta.get("title", pdf_path.stem),
                        "effective_date": meta.get("effective_date", "unknown"),
                    }
                )

            if ids:
                store.add_documents(ids=ids, documents=documents, metadatas=metadatas)
                total_chunks += len(ids)

    return {"documents": len(list(raw_dir.glob("*.pdf"))), "chunks": total_chunks}
