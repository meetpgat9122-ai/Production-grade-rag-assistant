"""The full RAG pipeline: build/load an index, then answer questions with citations."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .bm25 import BM25Index
from .chunking import Chunk, chunk_documents
from .config import Settings
from .embeddings import load_embedder, make_embedder
from .llm import make_llm
from .loaders import load_directory
from .prompts import NOT_FOUND
from .retriever import CrossEncoderReranker, Retriever
from .vector_store import VectorStore


class RAGPipeline:
    def __init__(self, settings: Settings, chunks: list[Chunk], bm25: BM25Index, store: VectorStore, embedder):
        self.settings, self.chunks, self.bm25, self.store, self.embedder = settings, chunks, bm25, store, embedder
        reranker = CrossEncoderReranker() if settings.use_reranker else None
        self.retriever = Retriever(chunks, bm25, store, embedder, mode=settings.retrieval_mode, reranker=reranker)
        self.llm = make_llm(settings, bm25)

    # ---------------------------------------------------------------- indexing
    @classmethod
    def build(cls, settings: Settings) -> "RAGPipeline":
        t0 = time.time()
        docs = load_directory(settings.docs_dir)
        chunks = chunk_documents(docs, settings.chunk_size, settings.chunk_overlap)
        texts = [c.indexed_text for c in chunks]
        bm25 = BM25Index().fit(texts)
        embedder = make_embedder(settings.embedder, settings.embedding_model).fit(texts)
        store = VectorStore(embedder.embed_documents(texts))

        out = Path(settings.index_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "chunks.json").write_text(json.dumps([c.to_dict() for c in chunks], indent=1))
        bm25.save(out / "bm25.json")
        store.save(out / "vectors.npy")
        embedder.save(out / f"embedder_{settings.embedder}.bin")
        model = settings.embedding_model if settings.embedder == "st" else "TF-IDF + truncated SVD (LSA)"
        manifest = {"embedder": settings.embedder, "embedding_model": model,
                    "chunk_size": settings.chunk_size, "chunk_overlap": settings.chunk_overlap,
                    "n_documents": len({d.source for d in docs}), "n_chunks": len(chunks),
                    "vector_dim": int(store.vectors.shape[1]), "built_at": datetime.now(timezone.utc).isoformat(),
                    "build_seconds": round(time.time() - t0, 2), "sources": sorted({d.source for d in docs})}
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        return cls(settings, chunks, bm25, store, embedder)

    @classmethod
    def load(cls, settings: Settings) -> "RAGPipeline":
        idx = Path(settings.index_dir)
        if not (idx / "manifest.json").exists():
            raise FileNotFoundError(f"no index in {idx}/ - run `python scripts/build_index.py` first")
        manifest = json.loads((idx / "manifest.json").read_text())
        settings.embedder = manifest["embedder"]                     # must match what the index was built with
        chunks = [Chunk(**c) for c in json.loads((idx / "chunks.json").read_text())]
        bm25 = BM25Index.load(idx / "bm25.json")
        store = VectorStore.load(idx / "vectors.npy")
        embedder = load_embedder(manifest["embedder"], idx / f"embedder_{manifest['embedder']}.bin")
        return cls(settings, chunks, bm25, store, embedder)

    # ---------------------------------------------------------------- querying
    def ask(self, question: str, k: int | None = None) -> dict:
        k = k or self.settings.top_k
        t0 = time.perf_counter()
        hits = self.retriever.retrieve(question, k)
        t1 = time.perf_counter()
        answer = self.llm.generate(question, hits)
        t2 = time.perf_counter()

        cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer) if 1 <= int(n) <= len(hits)})
        return {
            "question": question,
            "answer": answer,
            "abstained": answer.strip().startswith(NOT_FOUND[:25]),
            "citations": [hits[n - 1].to_dict() for n in cited],
            "sources": [h.to_dict() for h in hits],
            "timing_ms": {"retrieval": round(1000 * (t1 - t0), 2), "generation": round(1000 * (t2 - t1), 2)},
            "config": {"retrieval_mode": self.retriever.mode, "embedder": self.settings.embedder,
                       "llm": self.llm.name, "top_k": k},
        }
