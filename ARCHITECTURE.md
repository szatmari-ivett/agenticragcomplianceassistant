# ARCHITECTURE.md

## Purpose

This document records the design decisions for the **DemoCorp Compliance Assistant**: why agentic RAG, how the main workflow and RAG subsystem are separated, and where intentional trade-offs were made.

The application serves **Hungarian** compliance / HR / IT security questions. Documentation is in English; user-facing text and source documents are in Hungarian.

## Problem

Users ask Hungarian compliance / HR / IT security questions. Answers must be:

- fast,
- in Hungarian,
- backed by sources

without running full document search for every question.

## High-level architecture

```text
Streamlit UI
    │
    ▼
LangGraph main workflow (6 nodes)
    ├── router (deterministic intent)
    ├── query_rewriter (deterministic normalization)
    ├── tool_executor
    │     ├── document_catalog
    │     ├── policy_validity
    │     └── rag_search ──► RAG subgraph
    ├── synthesizer (extractive dummy / Ollama generative)
    ├── verifier (token-overlap heuristic)
    └── formatter

RAG subgraph (3 nodes)
    ├── retrieve (Chroma + embedding)
    ├── filter (doc_type boost + keyword rerank)
    └── pack_context
```

## Why agentic?

| Intent | Route | Rationale |
|--------|-------|-----------|
| `greeting` | formatter | no retrieval needed |
| `document_list` | metadata tool | fast catalog lookup |
| `policy_validity` | metadata tool | validity metadata, not chunk text |
| `policy_question` | RAG + synthesis + verify | content question |

This reduces unnecessary embedding calls and demonstrates autonomous routing.

## Core components

### 1. Intent routing (`app/graph/intent.py`)

- **Decision:** deterministic rules, not an LLM intent classifier.
- **Rationale:** reproducible, testable, no API dependency.
- **Trade-off:** less flexible than a fine-tuned classifier.

### 2. Query rewrite (`app/graph/query_rewrite.py`)

- **Decision:** rule-based cleanup (remove filler words).
- **Rationale:** the previous dummy LLM “rewrite” was effectively a no-op.
- **Trade-off:** does not handle synonyms deeply.

### 3. RAG retrieval (`app/rag/`)

- **Embedding:** `paraphrase-multilingual-MiniLM-L12-v2`
- **Vector store:** ChromaDB persistent
- **Chunking:** 800 chars / 120 overlap, metadata: `source`, `page`, `doc_type`, `title`, `effective_date`
- **Rerank:** `app/rag/ranking.py`
  - doc_type boost
  - query-chunk token overlap
  - deduplication by source + page

**Why no cross-encoder?** prototype scope and runtime. doc_type + lexical rerank gives measurable improvement without loading a heavy model.

### 4. Synthesis (`app/graph/answer.py`)

| Provider | Behavior |
|----------|----------|
| `dummy` (default) | extractive: select relevant sentences from chunks |
| `ollama` | generative: local LLM from packed context |

**Rationale:** the dummy provider should not pretend to be an LLM — it answers from retrieved text.

### 5. Verifier (`app/graph/verification.py`)

- **Decision:** token-overlap heuristic between answer and chunks.
- **Threshold:** min. 2 shared tokens + 15% overlap.
- **Rationale:** the previous dummy verifier always returned `YES|0.82`.
- **Trade-off:** not an NLP NLI model, but auditable and unit-testable.

### 6. Metadata tools (`app/tools/document_tools.py`)

- `document_catalog`: list of indexed documents
- `policy_validity`: **metadata-based** currency check by effective date

**Important limitation:** this is not legal validity assessment, only a check against project catalog metadata. The README and tool output communicate this clearly.

## State management

`AgentState` (`app/graph/state.py`) stores:

- routing: `intent`, `route`
- RAG: `rewritten_query`, `retrieved_chunks`, `packed_context`
- tool: `tool_name`, `tool_output`
- answer: `draft_answer`, `final_answer`, `verified`, `confidence`
- observability: `trace`, `rag_trace` (appended via reducer)

## Performance

- **Workflow cache:** `get_workflow_app()` and `get_rag_subgraph_app()` use `@lru_cache`.
- **Load test bottleneck (dummy):** embedding + retrieval.
- **Suggested optimizations:**
  1. embedding cache for repeated queries
  2. tune `top_k` / `candidate_multiplier`

## Testing

`tests/` folder:

- intent / rewrite / verify / ranking / answer unit tests
- workflow routing test with mocked RAG

Run:

```bash
pytest
```

## Reproducibility

- pinned versions in `requirements.txt`
- centralized parameters in `config.yaml`
- deterministic index build via `scripts/ingest_documents.py`
- Docker build runs ingest

## Known limitations

1. Keyword-based intent routing does not cover all nuanced questions.
2. Extractive dummy answers are less natural than Ollama.
3. Retrieval quality depends heavily on PDF text extraction quality.
4. The mixed public PDF corpus is demo-grade, not a real corporate policy bundle.

## Extension directions

1. Cross-encoder reranker
2. LangSmith / OpenTelemetry trace export
3. CI pipeline (`pytest` + docker build)
4. Ollama as default eval mode to measure generative quality
