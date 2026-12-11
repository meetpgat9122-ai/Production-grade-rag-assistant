# TechDoc RAG: question answering over technical documents, with citations

Ask questions in plain English about datasheets, user guides and SDK manuals (PDF, Markdown or text) and get short answers that cite the exact passages they came from. If the answer is not in the documents, the system says so instead of guessing.

The pipeline is built from scratch: structure-aware chunking, a hand-written BM25 index, dense embeddings, hybrid retrieval with Reciprocal Rank Fusion, pluggable LLM back-ends, a FastAPI service, a Streamlit chat UI and an evaluation harness that scores both the retrieval and the answers.

```
PDF / MD / TXT ──► loader ──► heading-aware chunker ──► BM25 index (sparse)
                                                    └─► embeddings ──► vector store (dense)
question ──► BM25 top-20 ┐
         └─► dense top-20 ┴─► Reciprocal Rank Fusion ──► (optional cross-encoder re-rank) ──► top-k passages
top-k passages + question ──► grounded prompt ──► LLM (Ollama / OpenAI-compatible) or extractive fallback
                                                  ──► answer with [n] citations, or "I couldn't find this ..."
```

## Results on the bundled evaluation set

The evaluation set has 60 hand-written questions over 6 sample documents (58 chunks): 54 answerable questions with labelled evidence and 6 questions whose answer is *not* in the documents. The numbers below come from the fully offline configuration (LSA embeddings + extractive answers). Run `python scripts/evaluate.py` to reproduce them.

| Retrieval mode | Hit@1 | Hit@3 | MRR@10 |
|---|---|---|---|
| BM25 (from scratch) | 0.889 | 0.981 | 0.929 |
| Dense (LSA) | 0.796 | 0.963 | 0.879 |
| **Hybrid (RRF)** | **0.907** | **0.981** | **0.941** |

| End-to-end (hybrid, top-4, extractive generator) | Score |
|---|---|
| Answer accuracy (all key facts present) | 0.852 |
| Citation accuracy (cited passage is relevant) | 0.907 |
| Correctly abstained on unanswerable questions | 6 / 6 |
| False abstentions on answerable questions | 0.056 |
| Median retrieval latency (CPU) | < 1 ms |

A chunk-size sweep (300 / 500 / 800 / 1200 characters) gave hybrid Hit@1 of 0.759 / 0.833 / 0.907 / 0.907, which is why 800 is the default.

The set is small and was also used while tuning the tokenizer, so treat these as development numbers. With `--embedder st` (neural embeddings) and a real LLM the scores will be different. Run the evaluation yourself and report your own numbers.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/build_index.py                          # index data/docs (offline, ~1 s)
python scripts/ask.py "What is the I2C address of the KTH-20?"
python scripts/evaluate.py --chunk-sweep               # metrics -> results/
python -m pytest -q                                    # tests
```

### Use a real LLM

**Local and free with [Ollama](https://ollama.com):**
```bash
ollama pull llama3.2:3b
RAG_LLM_BACKEND=ollama RAG_LLM_MODEL=llama3.2:3b python scripts/ask.py "How do I enter UF2 mode?"
```

**Any OpenAI-compatible API** (OpenAI, Groq, Gemini's OpenAI endpoint, a vLLM or LM Studio server):
```bash
export RAG_LLM_BACKEND=openai RAG_LLM_MODEL=<model-name> RAG_LLM_BASE_URL=<base-url> RAG_LLM_API_KEY=<key>
python scripts/evaluate.py      # grades the LLM's answers with the same metrics
```

### Use neural embeddings and re-ranking
```bash
python scripts/build_index.py --embedder st            # BAAI/bge-small-en-v1.5 (downloads ~130 MB once)
RAG_USE_RERANKER=true python scripts/ask.py "..."      # cross-encoder/ms-marco-MiniLM-L-6-v2
python scripts/evaluate.py --embedder st
```

### API and UI
```bash
uvicorn api.main:app --reload            # http://127.0.0.1:8000/docs  (POST /ask, POST /documents)
streamlit run app/streamlit_app.py       # chat UI with sources and file upload
docker build -t techdoc-rag . && docker run -p 8000:8000 techdoc-rag
```

### Your own documents
Drop PDFs or Markdown files into `data/docs/` (or point `RAG_DOCS_DIR` elsewhere) and rebuild the index. To grade quality on your documents, add questions to `data/eval/questions.json`; each answerable item needs `source`, `evidence` (exact text found in the right passage) and `answer_contains`.

Continuous integration: `.github/workflows/tests.yml` runs the test suite on every push.

## Project layout
```
rag/
  text.py          tokenizer, light stemmer, sentence/table-row splitter, PDF line re-flow
  loaders.py       .pdf (pypdf) / .md / .txt -> Document
  chunking.py      heading-aware chunking with overlap and contextual headers
  bm25.py          Okapi BM25 with an inverted index (from scratch)
  embeddings.py    LSA (offline) and sentence-transformers embedders
  vector_store.py  cosine-similarity search with NumPy
  retriever.py     BM25 / dense / hybrid (RRF) + optional cross-encoder re-ranker
  prompts.py       grounded prompt with citation and "I don't know" rules
  llm.py           extractive answerer, Ollama client, OpenAI-compatible client (stdlib HTTP)
  pipeline.py      build / load index, ask()
  evaluation.py    Hit@k, MRR, answer accuracy, citation accuracy, abstention
scripts/           build_index, ask, evaluate, make_plots, make_sample_pdf
api/main.py        FastAPI service       app/streamlit_app.py  chat UI
data/docs/         6 sample documents (5 Markdown + 1 PDF)   data/eval/questions.json  60 questions
tests/             pytest suite (includes a fake LLM server to test the HTTP clients offline)
```

The sample documents describe **fictional** products (Kestrel Microsystems) so that the questions cannot be answered from an LLM's general knowledge. That makes it a fair test of grounding.
