# Agentic RAG Compliance Assistant

**Agentic RAG** prototype for internal compliance, HR, and privacy questions. The solution includes a LangGraph-based agent workflow, a modular RAG subgraph, Streamlit UI, Docker setup, and a reproducible evaluation pipeline.

> **Note:** The application domain is **Hungarian by design** — UI labels, user questions, PDF sources, eval questions, and answers are in Hungarian. Code, config keys, and this documentation are in English.

## Problem and goals

### Business problem
DemoCorp employees often cannot find relevant sections of scattered internal and regulatory documents (HR, privacy, IT security) in time. This slows decisions and increases the risk of misinterpretation.

### Why it matters
Compliance questions are time-sensitive, and answers must be backed by sources.

### User needs
- Fast answers in Hungarian
- References to source document and page number
- Simple greetings and document-list queries handled on separate routes

### Why agentic RAG?
Not every question needs retrieval:
- **Greeting** → direct response
- **Document catalog / validity** → metadata tool
- **Policy question** → RAG subgraph + synthesis + verification

## Architecture

Detailed design decisions: [ARCHITECTURE.md](ARCHITECTURE.md)

### Main LangGraph workflow (6 nodes)
1. **router** – intent + conditional routing
2. **query_rewriter** – RAG-friendly query normalization
3. **tool_executor** – tool invocation
4. **synthesizer** – answer generation
5. **verifier** – source alignment check
6. **formatter** – final answer + citations

### RAG subgraph (separate module, not counted among main nodes)
1. **retrieve** – vector search (ChromaDB)
2. **filter** – doc_type boost + lexical rerank + deduplication
3. **pack_context** – context packaging

### Tools
| Tool | Type | Description |
|------|------|-------------|
| `rag_search` | Retrieval | Invokes the RAG subgraph |
| `document_catalog` | Non-RAG | Lists available PDFs |
| `policy_validity` | Non-RAG | Checks policy metadata validity |

### Data sources

The system uses **five public Hungarian PDFs** stored in the repo under **`data/raw/`**:

| File | Content |
|------|---------|
| `01_naih_munkahelyi_adatvedelem.pdf` | NAIH workplace data processing |
| `02_munkajogi_kisokos.pdf` | MASzSz labour law guide |
| `03_informatikai_biztonsag.pdf` | NKI information security handbook |
| `04_adatvedelmi_szabalyzat.pdf` | GFE privacy policy |
| `05_naih_gdpr_tajekoztato.pdf` | NAIH GDPR notice |

After cloning, run ingest to build the vector index. The generated index is stored in `data/chroma/` (gitignored, built locally).

### Model choices
| Component | Choice | Rationale |
|-----------|--------|-----------|
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` | Free, works for Hungarian |
| LLM (default) | Extractive answer building + deterministic verify | Reproducible, no API/GPU, testable |
| LLM (optional) | Ollama + `llama3.2:3b` | Open-source local model |

**Trade-off:** default extractive mode is less conversational but auditable and stable. Ollama improves language quality but needs RAM/GPU and slower inference.

## Tests

```powershell
$env:PYTHONPATH = (Get-Location).Path
pytest
```

## Project structure

```text
agentic-rag-compliance-assistant/
├── app/
│   ├── main.py                 # Streamlit UI
│   ├── graph/                  # Main LangGraph workflow
│   ├── rag/                    # Ingest + RAG subgraph
│   ├── tools/                  # RAG and non-RAG tools
│   └── llm/                    # Dummy + Ollama client
├── eval/
│   ├── questions.json          # 15 Hungarian eval questions
│   ├── run_eval.py
│   └── load_test.py
├── tests/                      # pytest unit tests
├── scripts/ingest_documents.py
├── data/raw/                   # PDF sources
├── config.yaml
├── ARCHITECTURE.md
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Installation and running

### Local (Windows / Linux)

```powershell
git clone https://github.com/szatmari-ivett/agenticragcomplianceassistant.git
cd agenticragcomplianceassistant
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH = (Get-Location).Path
python scripts/ingest_documents.py --reset
streamlit run app/main.py
```

Linux/macOS:

```bash
git clone https://github.com/szatmari-ivett/agenticragcomplianceassistant.git
cd agenticragcomplianceassistant
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=$PWD
python scripts/ingest_documents.py --reset
streamlit run app/main.py
```

### Docker

Ingest runs during the Docker build (`Dockerfile`); PDFs are copied from the repo `data/raw/` folder.

```bash
docker compose up --build
```

Streamlit UI: [http://localhost:8501](http://localhost:8501)

Optional Ollama:

```bash
docker compose --profile ollama up --build
```

Then select the `ollama` provider in the UI and set `llm.provider: ollama` in `config.yaml`.

## Evaluation

### Functional eval (15 questions)

```powershell
$env:PYTHONPATH = (Get-Location).Path
python eval/run_eval.py --mode full_workflow --llm-provider dummy --skip-ingest
python eval/run_eval.py --mode retrieval_only --skip-ingest
```

**Results (extractive default mode, 2026-07-19, after retrieval improvements):**

| Mode | Avg latency | Source recall | Keyword score |
|------|-------------|---------------|---------------|
| Full workflow | 916 ms | 0.87 | 0.63 |
| Retrieval only | 1025 ms | 1.00 | 0.73 |

**Observations:**
- doc_type boost + lexical rerank significantly improved source recall
- extractive synthesis gives stable keyword scores even in dummy mode
- Ollama is still recommended for more natural answers

### Load test (100 queries)

```powershell
python eval/load_test.py --queries 100 --llm-provider dummy --skip-ingest
```

**Results:**

| Metric | Value |
|--------|-------|
| Avg latency | 140 ms |
| p50 | 86 ms |
| p95 | 112 ms |
| Max | 6830 ms |
| Throughput | 7.13 QPS |

**Bottleneck:** with dummy LLM, mainly embedding + vector retrieval; with Ollama, LLM inference would dominate.

**Optimization ideas:**
1. Embedding cache for repeated questions
2. Reduce `top_k` and chunk size to speed up retrieval

## Repository

Public repo: [https://github.com/szatmari-ivett/agenticragcomplianceassistant](https://github.com/szatmari-ivett/agenticragcomplianceassistant)

## Requirements checklist

- [x] LangGraph agent workflow (6 nodes) + conditional routing
- [x] State management with intermediate results
- [x] ≥2 tools (RAG + non-RAG)
- [x] Separate RAG subgraph
- [x] Hungarian PDF data sources
- [x] Free LLM (dummy + optional Ollama)
- [x] Streamlit UI with agent trace + RAG chunk display
- [x] Dockerfile + docker-compose
- [x] 15-question eval + load test
- [x] README with setup guide
