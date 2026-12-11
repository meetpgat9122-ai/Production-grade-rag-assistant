"""
Retrievers: sparse (BM25), dense (embeddings) and hybrid (Reciprocal Rank Fusion), plus an
optional cross-encoder re-ranker.

Why hybrid? BM25 is excellent at exact tokens that matter in technical documents
(part numbers like "KM-32L", register names, "0x44"), while dense vectors understand
paraphrases ("how much power does it draw while sleeping" ~ "sleep current").
RRF combines the two rankings without having to calibrate their very different score scales:

    RRF(d) = sum over retrievers r of 1 / (k + rank_r(d)),   k = 60
"""
from __future__ import annotations

from dataclasses import dataclass

from .bm25 import BM25Index
from .chunking import Chunk
from .vector_store import VectorStore


@dataclass
class Hit:
    chunk: Chunk
    score: float
    rank: int

    def to_dict(self) -> dict:
        return {**self.chunk.to_dict(), "score": round(self.score, 4), "rank": self.rank}


class Retriever:
    """mode: 'bm25' | 'dense' | 'hybrid'"""

    def __init__(self, chunks: list[Chunk], bm25: BM25Index, store: VectorStore | None = None, embedder=None,
                 mode: str = "hybrid", rrf_k: int = 60, candidates: int = 20, reranker=None):
        if mode in ("dense", "hybrid") and (store is None or embedder is None):
            raise ValueError(f"mode={mode!r} needs a vector store and an embedder")
        self.chunks, self.bm25, self.store, self.embedder = chunks, bm25, store, embedder
        self.mode, self.rrf_k, self.candidates, self.reranker = mode, rrf_k, candidates, reranker

    def _bm25(self, query: str, k: int):
        return self.bm25.search(query, k)

    def _dense(self, query: str, k: int):
        return self.store.search(self.embedder.embed_query(query), k)

    def retrieve(self, query: str, k: int = 5) -> list[Hit]:
        n = max(k, self.candidates)
        if self.mode == "bm25":
            ranked = self._bm25(query, n)
        elif self.mode == "dense":
            ranked = self._dense(query, n)
        else:
            fused: dict[int, float] = {}
            for results in (self._bm25(query, n), self._dense(query, n)):
                for rank, (idx, _) in enumerate(results, start=1):
                    fused[idx] = fused.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)
            ranked = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)[:n]

        hits = [Hit(self.chunks[i], s, r) for r, (i, s) in enumerate(ranked, start=1)]
        if self.reranker is not None:
            hits = self.reranker.rerank(query, hits)
        return hits[:k]


class CrossEncoderReranker:
    """Re-scores (query, chunk) pairs jointly with a cross-encoder. Slower, more accurate.

    Retrieve ~20 candidates cheaply, then re-rank only those.
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        if not hits:
            return hits
        scores = self.model.predict([(query, h.chunk.indexed_text) for h in hits])
        order = sorted(zip(hits, scores), key=lambda hs: float(hs[1]), reverse=True)
        return [Hit(h.chunk, float(s), r) for r, (h, s) in enumerate(order, start=1)]
