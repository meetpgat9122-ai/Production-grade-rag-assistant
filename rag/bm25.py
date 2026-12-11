"""
Okapi BM25, implemented from scratch with an inverted index.

score(q, d) = sum over query terms t of
              IDF(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * |d| / avgdl))

IDF(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))

k1 controls term-frequency saturation, b controls document-length normalisation.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from .text import tokenize


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.postings: dict[str, list[tuple[int, int]]] = {}   # term -> [(doc_idx, term_freq)]
        self.doc_len: list[int] = []
        self.idf: dict[str, float] = {}
        self.avgdl = 0.0

    def fit(self, texts: list[str]) -> "BM25Index":
        postings = defaultdict(list)
        self.doc_len = []
        for i, text in enumerate(texts):
            tf = Counter(tokenize(text))
            self.doc_len.append(sum(tf.values()))
            for term, f in tf.items():
                postings[term].append((i, f))
        self.postings = dict(postings)
        n = len(texts)
        self.avgdl = sum(self.doc_len) / max(n, 1)
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.postings.items()}
        return self

    @property
    def n_docs(self) -> int:
        return len(self.doc_len)

    def unseen_idf(self) -> float:
        """IDF a term would get if it appeared in no document (used to judge query coverage)."""
        n = self.n_docs
        return math.log(1 + (n + 0.5) / 0.5)

    def scores(self, query: str) -> dict[int, float]:
        out: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            if term not in self.postings:
                continue
            idf = self.idf[term]
            for doc, f in self.postings[term]:
                norm = self.k1 * (1 - self.b + self.b * self.doc_len[doc] / self.avgdl)
                out[doc] += idf * f * (self.k1 + 1) / (f + norm)
        return out

    def search(self, query: str, k: int = 10) -> list[tuple[int, float]]:
        s = self.scores(query)
        return sorted(s.items(), key=lambda kv: kv[1], reverse=True)[:k]

    # persistence ----------------------------------------------------------------------
    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({"k1": self.k1, "b": self.b, "doc_len": self.doc_len,
                                          "postings": self.postings}))

    @classmethod
    def load(cls, path: str | Path) -> "BM25Index":
        d = json.loads(Path(path).read_text())
        idx = cls(d["k1"], d["b"])
        idx.doc_len = d["doc_len"]
        idx.postings = {t: [tuple(p) for p in ps] for t, ps in d["postings"].items()}
        n = len(idx.doc_len)
        idx.avgdl = sum(idx.doc_len) / max(n, 1)
        idx.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in idx.postings.items()}
        return idx
