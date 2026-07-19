from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from app.config import resolve_path
from app.graph.workflow import run_agent
from app.rag.ingest import ingest_documents
from app.rag.retriever import retrieve_documents
from app.rag.vectorstore import get_vector_store


def keyword_score(text: str, keywords: list[str]) -> float:
    if not keywords:
        return 1.0
    lowered = text.lower()
    hits = sum(1 for keyword in keywords if keyword.lower() in lowered)
    return hits / len(keywords)


def source_hit(retrieved_sources: list[str], expected_sources: list[str]) -> float:
    if not expected_sources:
        return 1.0
    if not retrieved_sources:
        return 0.0
    hits = sum(1 for source in expected_sources if source in retrieved_sources)
    return hits / len(expected_sources)


def evaluate(mode: str, llm_provider: str) -> dict:
    questions_path = Path(__file__).resolve().parent / "questions.json"
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    rows = []

    for item in questions:
        start = time.perf_counter()
        if mode == "retrieval_only":
            chunks = retrieve_documents(item["question"])
            retrieved_sources = [chunk.source for chunk in chunks]
            answer = "\n".join(chunk.text for chunk in chunks[:2])
            route = "retrieval_only"
            verified = None
        else:
            result = run_agent(query=item["question"], llm_provider=llm_provider)
            chunks = result.get("retrieved_chunks", [])
            retrieved_sources = [chunk["source"] for chunk in chunks]
            answer = result.get("final_answer", "")
            route = result.get("route", "")
            verified = result.get("verified")

        elapsed_ms = (time.perf_counter() - start) * 1000
        row = {
            "id": item["id"],
            "question": item["question"],
            "mode": mode,
            "route": route,
            "latency_ms": round(elapsed_ms, 2),
            "source_recall": round(source_hit(retrieved_sources, item.get("expected_sources", [])), 3),
            "keyword_score": round(keyword_score(answer, item.get("expected_keywords", [])), 3),
            "verified": verified,
            "retrieved_sources": retrieved_sources[:5],
        }
        rows.append(row)

    summary = {
        "mode": mode,
        "llm_provider": llm_provider,
        "question_count": len(rows),
        "avg_latency_ms": round(sum(row["latency_ms"] for row in rows) / len(rows), 2),
        "avg_source_recall": round(sum(row["source_recall"] for row in rows) / len(rows), 3),
        "avg_keyword_score": round(sum(row["keyword_score"] for row in rows) / len(rows), 3),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "rows": rows,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run functional evaluation")
    parser.add_argument(
        "--mode",
        choices=["full_workflow", "retrieval_only"],
        default="full_workflow",
    )
    parser.add_argument("--llm-provider", default="dummy")
    parser.add_argument("--skip-ingest", action="store_true")
    args = parser.parse_args()

    if not args.skip_ingest:
        ingest_documents(reset=False)
        get_vector_store.cache_clear()

    summary = evaluate(mode=args.mode, llm_provider=args.llm_provider)
    output_dir = resolve_path("data/eval_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"eval_{args.mode}_{args.llm_provider}.json"
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(
        {
            "output": str(output_path),
            "avg_latency_ms": summary["avg_latency_ms"],
            "avg_source_recall": summary["avg_source_recall"],
            "avg_keyword_score": summary["avg_keyword_score"],
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
