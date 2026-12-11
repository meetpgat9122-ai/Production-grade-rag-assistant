"""A minimal vector store: a normalised matrix + brute-force cosine search.

For a few hundred thousand chunks this is fast enough (one matrix-vector product).
Beyond that, swap in FAISS / Chroma / pgvector - the interface stays the same.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


class VectorStore:
    def __init__(self, vectors: np.ndarray | None = None):
        self.vectors = np.zeros((0, 0), dtype=np.float32) if vectors is None else vectors.astype(np.float32)

    def search(self, query_vec: np.ndarray, k: int = 10) -> list[tuple[int, float]]:
        if len(self.vectors) == 0:
            return []
        sims = self.vectors @ query_vec.astype(np.float32)
        k = min(k, len(sims))
        top = np.argpartition(-sims, k - 1)[:k]                 # O(n) partial sort
        top = top[np.argsort(-sims[top])]
        return [(int(i), float(sims[i])) for i in top]

    def save(self, path: str | Path) -> None:
        np.save(path, self.vectors)

    @classmethod
    def load(cls, path: str | Path) -> "VectorStore":
        return cls(np.load(path))
