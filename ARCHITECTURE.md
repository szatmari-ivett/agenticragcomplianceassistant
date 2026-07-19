# ARCHITECTURE.md

## Cél

Ez a dokumentum a **DemoCorp Compliance Asszisztens** tervezési döntéseit rögzíti: miért agentic RAG, hogyan válik szét a fő workflow és a RAG alrendszer, és hol vannak a tudatos kompromisszumok.

## Probléma

A felhasználók magyar compliance / HR / IT biztonsági kérdéseket tesznek fel. A válasznak:

- gyorsnak,
- magyar nyelvűnek,
- forrással alátámaszthatónak

kell lennie anélkül, hogy minden kérdéshez teljes dokumentum-keresés futna.

## Magas szintű architektúra

```text
Streamlit UI
    │
    ▼
LangGraph fő workflow (6 node)
    ├── router (determinisztikus intent)
    ├── query_rewriter (determinisztikus normalizálás)
    ├── tool_executor
    │     ├── document_catalog
    │     ├── policy_validity
    │     └── rag_search ──► RAG subgraph
    ├── synthesizer (extractive dummy / Ollama generative)
    ├── verifier (token-overlap heurisztika)
    └── formatter

RAG subgraph (3 node)
    ├── retrieve (Chroma + embedding)
    ├── filter (doc_type boost + keyword rerank)
    └── pack_context
```

## Miért agentic?

| Intent | Útvonal | Indok |
|--------|---------|-------|
| `greeting` | formatter | nincs szükség retrievalre |
| `document_list` | metadata tool | gyors katalógus |
| `policy_validity` | metadata tool | hatály metaadat, nem chunk szöveg |
| `policy_question` | RAG + szintézis + verify | tartalmi kérdés |

Ez csökkenti a felesleges embedding hívásokat és demonstrálja az autonóm routingot.

## Fő komponensek

### 1. Intent routing (`app/graph/intent.py`)

- **Döntés:** determinisztikus szabályok, nem LLM intent classifier.
- **Indok:** reprodukálható, tesztelhető, nincs API függés.
- **Trade-off:** kevésbé rugalmas, mint egy fine-tuned classifier.

### 2. Query rewrite (`app/graph/query_rewrite.py`)

- **Döntés:** szabály-alapú tisztítás (filler szavak eltávolítása).
- **Indok:** a korábbi dummy LLM „rewrite” valójában no-op volt.
- **Trade-off:** nem érti a szinonimákat mélyen.

### 3. RAG retrieval (`app/rag/`)

- **Embedding:** `paraphrase-multilingual-MiniLM-L12-v2`
- **Vector store:** ChromaDB persistent
- **Chunkolás:** 800 / 120 overlap, metadata: `source`, `page`, `doc_type`, `title`, `effective_date`
- **Rerank:** `app/rag/ranking.py`
  - doc_type boost
  - query-chunk token overlap
  - deduplikáció forrás+oldal szerint

**Miért nincs cross-encoder?** prototípus méret és futási idő. A doc_type + lexical rerank mérhető javulást ad anélkül, hogy nehéz modellt töltene.

### 4. Szintézis (`app/graph/answer.py`)

| Provider | Viselkedés |
|----------|------------|
| `dummy` (default) | extractive: releváns mondatok kiválasztása chunkokból |
| `ollama` | generative: helyi LLM a csomagolt kontextusból |

**Indok:** a dummy provider ne „színleljen LLM-et”, hanem valóban a visszakeresett szövegből válaszoljon.

### 5. Verifier (`app/graph/verification.py`)

- **Döntés:** token-overlap heurisztika a válasz és chunkok között.
- **Küszöb:** min. 2 közös token + 15% overlap.
- **Indok:** korábbi dummy verifier mindig `IGEN|0.82` volt.
- **Trade-off:** nem NLP NLI modell, de auditálható és unit tesztelhető.

### 6. Metadata toolok (`app/tools/document_tools.py`)

- `document_catalog`: indexelt dokumentumok listája
- `policy_validity`: hatály kezdete alapján **metaadat-szerinti** aktualitás

**Fontos korlát:** ez nem jogi érvényesség-ellenőrzés, csak a projekt katalógus metaadatának ellenőrzése. A README és a tool output is ezt kommunikálja.

## Állapotkezelés

`AgentState` (`app/graph/state.py`) tárolja:

- routing: `intent`, `route`
- RAG: `rewritten_query`, `retrieved_chunks`, `packed_context`
- tool: `tool_name`, `tool_output`
- válasz: `draft_answer`, `final_answer`, `verified`, `confidence`
- observability: `trace`, `rag_trace` (reducerrel append)

## Teljesítmény

- **Workflow cache:** `get_workflow_app()` és `get_rag_subgraph_app()` `@lru_cache`-sel.
- **Load test bottleneck (dummy):** embedding + retrieval.
- **Javasolt optimalizációk:**
  1. embedding cache ismétlődő query-kre
  2. `top_k` / `candidate_multiplier` finomhangolás

## Tesztelés

`tests/` mappa:

- intent / rewrite / verify / ranking / answer unit tesztek
- workflow routing teszt mock RAG-gal

Futtatás:

```bash
pytest
```

## Reprodukálhatóság

- `requirements.txt` pinelt verziókkal
- `config.yaml` centralizált paraméterek
- `scripts/ingest_documents.py` determinisztikus index építés
- Docker build ingestet futtat

## Known limitations

1. Keyword-alapú intent routing nem fedezi le az összes árnyalt kérdést.
2. Extractive dummy válasz kevésbé természetes, mint Ollama.
3. Retrieval minőség erősen függ a PDF szövegkinyerés minőségétől.
4. A vegyes nyilvános PDF korpusz demo jellegű, nem valós céges szabályzat-csomag.

## Bővítési irányok

1. Cross-encoder reranker
2. LangSmith / OpenTelemetry trace export
3. CI pipeline (`pytest` + docker build)
4. Ollama alapértelmezett eval futtatás a generatív minőség méréséhez
