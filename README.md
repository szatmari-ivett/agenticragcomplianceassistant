# Agentic RAG Compliance Assistant

Magyar nyelvű **Agentic RAG** prototípus belső compliance / HR / adatvédelmi kérdésekhez. A megoldás LangGraph alapú agent workflow-t, moduláris RAG algrafot, Streamlit UI-t, Docker környezetet és reprodukálható értékelési pipeline-t tartalmaz.

## Probléma és célkitűzés

### Üzleti probléma
A DemoCorp munkatársai gyakran nem találják időben a szétszórt belső és hatósági dokumentumok releváns részeit (HR, adatvédelem, IT biztonság). Ez lassítja a döntéshozatalt és növeli a hibás értelmezés kockázatát.

### Miért releváns?
Compliance kérdések időérzékenyek, a válasznak forrással alátámasztottnak kell lennie.

### Felhasználói igény
- Gyors, magyar nyelvű válasz
- Hivatkozás a forrás dokumentumra és oldalra
- Egyszerű üdvözlés / dokumentumlista kezelése külön útvonalon

### Miért agentic RAG?
Nem minden kérdés igényel visszakeresést:
- **Üdvözlés** → közvetlen válasz
- **Dokumentumkatalógus / érvényesség** → metadata tool
- **Szabályzati kérdés** → RAG subgraph + szintézis + ellenőrzés

## Architektúra

Részletes tervezési döntések: [ARCHITECTURE.md](ARCHITECTURE.md)

### Fő LangGraph workflow (6 node)
1. **router** – intent + conditional routing
2. **query_rewriter** – RAG-barát lekérdezés
3. **tool_executor** – tool hívás
4. **synthesizer** – válasz generálás
5. **verifier** – forrás-illeszkedés ellenőrzés
6. **formatter** – végleges válasz + források

### RAG subgraph (külön modul, nem számít a fő node-ok közé)
1. **retrieve** – vektor visszakeresés (ChromaDB)
2. **filter** – doc_type boost + lexical rerank + deduplikáció
3. **pack_context** – kontextus csomagolás

### Eszközök (tools)
| Tool | Típus | Leírás |
|------|-------|--------|
| `rag_search` | Retrieval | RAG subgraph hívása |
| `document_catalog` | Nem-RAG | Elérhető PDF-ek listázása |
| `policy_validity` | Nem-RAG | Szabályzat metadata érvényesség ellenőrzése |

### Adatforrások

A rendszer **öt nyilvános magyar PDF-fel** dolgozik, amelyek a repó **`data/raw/`** mappájában találhatók:

| Fájlnév | Tartalom |
|---------|----------|
| `01_naih_munkahelyi_adatvedelem.pdf` | NAIH munkahelyi adatkezelés |
| `02_munkajogi_kisokos.pdf` | MASzSz munkajogi kisokos |
| `03_informatikai_biztonsag.pdf` | NKI információbiztonsági kézikönyv |
| `04_adatvedelmi_szabalyzat.pdf` | GFE adatvédelmi szabályzat |
| `05_naih_gdpr_tajekoztato.pdf` | NAIH GDPR tájékoztató |

Klónozás után az ingest ezekből építi a vektor indexet. A generált index a `data/chroma/` mappába kerül (gitignore alatt, helyben épül).

### Modellválasztás
| Komponens | Választás | Indoklás |
|-----------|-----------|----------|
| Embedding | `paraphrase-multilingual-MiniLM-L12-v2` | Ingyenes, magyarul is működik |
| LLM (default) | Extractive válaszépítés + determinisztikus verify | Reprodukálható, API/GPU nélkül, tesztelhető |
| LLM (opcionális) | Ollama + `llama3.2:3b` | Nyílt forráskódú helyi modell |

**Trade-off:** az alapértelmezett extractive mód kevésbé „beszélgetős”, de auditálható és stabil. Ollama jobb nyelvi minőséget ad, de RAM/GPU igény és lassabb inference.

## Tesztek

```powershell
$env:PYTHONPATH = (Get-Location).Path
pytest
```

## Projektstruktúra

```text
agentic-rag-compliance-assistant/
├── app/
│   ├── main.py                 # Streamlit UI
│   ├── graph/                  # Fő LangGraph workflow
│   ├── rag/                    # Ingest + RAG subgraph
│   ├── tools/                  # RAG és nem-RAG toolok
│   └── llm/                    # Dummy + Ollama kliens
├── eval/
│   ├── questions.json          # 15 magyar eval kérdés
│   ├── run_eval.py
│   └── load_test.py
├── tests/                        # pytest unit tesztek
├── scripts/ingest_documents.py
├── data/raw/                   # PDF források
├── config.yaml
├── ARCHITECTURE.md
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Telepítés és futtatás

### Helyi futtatás (Windows / Linux)

```powershell
cd C:\Users\User\Documents\PwC_AIEng\agentic-rag-compliance-assistant
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH = (Get-Location).Path
python scripts/ingest_documents.py --reset
streamlit run app/main.py
```

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=$PWD
python scripts/ingest_documents.py --reset
streamlit run app/main.py
```

### Docker

A build során ingest fut (`Dockerfile`), a PDF-ek a repó `data/raw/` mappájából kerülnek be.

```bash
docker compose up --build
```

Streamlit UI: [http://localhost:8501](http://localhost:8501)

Opcionális Ollama:

```bash
docker compose --profile ollama up --build
```

Majd a UI-ban válaszd az `ollama` providert, és a `config.yaml`-ban állítsd `llm.provider: ollama`.

## Értékelés

### Funkcionális eval (15 kérdés)

```powershell
$env:PYTHONPATH = (Get-Location).Path
python eval/run_eval.py --mode full_workflow --llm-provider dummy --skip-ingest
python eval/run_eval.py --mode retrieval_only --skip-ingest
```

**Eredmények (extractive default mód, 2026-07-19, javított retrieval után):**

| Mód | Átlag latency | Source recall | Keyword score |
|-----|---------------|---------------|---------------|
| Full workflow | 916 ms | 0.87 | 0.63 |
| Retrieval only | 1025 ms | 1.00 | 0.73 |

**Megfigyelések:**
- A doc_type boost + lexical rerank jelentősen javította a source recall-t.
- Az extractive szintézis stabil keyword score-t ad dummy módban is.
- Ollama továbbra is ajánlott természetesebb válaszokhoz.

### Terhelés teszt (100 lekérdezés)

```powershell
python eval/load_test.py --queries 100 --llm-provider dummy --skip-ingest
```

**Eredmények:**

| Metrika | Érték |
|---------|-------|
| Átlag latency | 140 ms |
| p50 | 86 ms |
| p95 | 112 ms |
| Max | 6830 ms |
| Throughput | 7.13 QPS |

**Bottleneck:** dummy LLM mellett főleg embedding + vektor retrieval; Ollama mellett az LLM inference dominálna.

**Optimalizálási javaslatok:**
1. Embedding cache ismétlődő kérdésekre
2. `top_k` és chunk méret csökkentése a retrieval gyorsításához

## Git

A projekt lokális git repóként inicializálva. **GitHub push nem történt.**

```bash
git init
git add .
git commit -m "Initial agentic RAG compliance assistant prototype"
```

## Követelmény checklist

- [x] LangGraph agent workflow (6 node) + conditional routing
- [x] State management köztes eredményekkel
- [x] ≥2 tool (RAG + nem-RAG)
- [x] Külön RAG subgraph
- [x] Magyar PDF adatforrások
- [x] Ingyenes LLM (dummy + opcionális Ollama)
- [x] Streamlit UI agent trace + RAG chunk megjelenítéssel
- [x] Dockerfile + docker-compose
- [x] 15 kérdéses eval + load test
- [x] README telepítési útmutatóval
