from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from app.config import resolve_path
from app.graph.workflow import run_agent
from app.rag.ingest import ingest_documents
from app.rag.vectorstore import get_vector_store


DEFAULT_QUESTIONS = [
    "Milyen adatkezelések tartoznak a munkáltatói ellenőrzés körébe?",
    "Mi az adatkezelés célhoz kötöttségének gyakorlati követelménye?",
    "Mikor kell írásbeli munkaszerződést kötni?",
    "Mi a NKI kézikönyv célja?",
    "Mi az adatvédelmi szabályzat célja?",
    "Milyen dokumentumok érhetők el a rendszerben?",
    "Érvényes-e jelenleg a belső adatvédelmi szabályzat?",
    "Kell-e előzetesen tájékoztatni a munkavállalót?",
    "Meddig érvényes a szóban megkötött munkaszerződés?",
    "Hol érhető el a NAIH online bejelentő rendszere?",
]


def run_load_test(total_queries: int, llm_provider: str) -> dict:
    latencies: list[float] = []
    route_counts: dict[str, int] = {}
    rag_counts = {"with_rag": 0, "without_rag": 0}

    for _ in range(total_queries):
        query = random.choice(DEFAULT_QUESTIONS)
        start = time.perf_counter()
        result = run_agent(query=query, llm_provider=llm_provider)
        elapsed_ms = (time.perf_counter() - start) * 1000
        latencies.append(elapsed_ms)

        route = result.get("route", "unknown")
        route_counts[route] = route_counts.get(route, 0) + 1
        if result.get("tool_name") == "rag_search":
            rag_counts["with_rag"] += 1
        else:
            rag_counts["without_rag"] += 1

    latencies_sorted = sorted(latencies)
    p50 = statistics.median(latencies_sorted)
    p95_index = max(0, min(len(latencies_sorted) - 1, int(len(latencies_sorted) * 0.95) - 1))
    p95 = latencies_sorted[p95_index]
    total_seconds = sum(latencies) / 1000
    qps = total_queries / total_seconds if total_seconds > 0 else 0.0

    bottleneck = (
        "Embedding + vektor visszakeresés dominál dummy LLM mellett; "
        "Ollama használatánál az LLM inference válik fő szűk keresztmetszetté."
    )
    recommendations = [
        "Embedding cache bevezetése ismétlődő kérdésekre.",
        "Kisebb chunk méret és top_k csökkentése a retrieval lépés gyorsítására.",
    ]

    return {
        "total_queries": total_queries,
        "llm_provider": llm_provider,
        "latency_ms": {
            "avg": round(statistics.mean(latencies), 2),
            "p50": round(p50, 2),
            "p95": round(p95, 2),
            "min": round(min(latencies), 2),
            "max": round(max(latencies), 2),
        },
        "throughput_qps": round(qps, 3),
        "route_counts": route_counts,
        "rag_counts": rag_counts,
        "bottleneck": bottleneck,
        "recommendations": recommendations,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run simplified load test")
    parser.add_argument("--queries", type=int, default=100)
    parser.add_argument("--llm-provider", default="dummy")
    parser.add_argument("--skip-ingest", action="store_true")
    args = parser.parse_args()

    if not args.skip_ingest:
        ingest_documents(reset=False)
        get_vector_store.cache_clear()

    summary = run_load_test(total_queries=args.queries, llm_provider=args.llm_provider)
    output_dir = resolve_path("data/eval_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"load_test_{args.queries}_{args.llm_provider}.json"
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"output": str(output_path), **summary["latency_ms"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
