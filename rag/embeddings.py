"""
Embedding back-ends. Both return L2-normalised float32 vectors, so cosine similarity = dot product.

* LSAEmbedder                 - TF-IDF + truncated SVD (Latent Semantic Analysis). Runs fully offline
                                with scikit-learn; good for tests, CI and machines without internet.
* SentenceTransformerEmbedder - a neural bi-encoder (default BAAI/bge-small-en-v1.5, 33M params).
                                Much better semantic matching; downloads the model on first use.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np


def _l2(x: np.ndarray) -> np.ndarray:
    return (x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)).astype(np.float32)


class LSAEmbedder:
    name = "lsa"

    def __init__(self, n_components: int = 128):
        self.n_components = n_components
        self.vectorizer = None
        self.svd = None

    def fit(self, texts: list[str]) -> "LSAEmbedder":
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), stop_words="english",
                                          token_pattern=r"(?u)\b[\w.\-]+\b")
        tfidf = self.vectorizer.fit_transform(texts)
        k = max(2, min(self.n_components, tfidf.shape[0] - 1, tfidf.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=0).fit(tfidf)
        return self

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return _l2(self.svd.transform(self.vectorizer.transform(texts)))

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([text])[0]

    def save(self, path: str | Path) -> None:
        joblib.dump({"n_components": self.n_components, "vectorizer": self.vectorizer, "svd": self.svd}, path)

    @classmethod
    def load(cls, path: str | Path) -> "LSAEmbedder":
        d = joblib.load(path)
        emb = cls(d["n_components"])
        emb.vectorizer, emb.svd = d["vectorizer"], d["svd"]
        return emb


class SentenceTransformerEmbedder:
    name = "st"
    # BGE models work best when the *query* (not the passage) carries this instruction
    QUERY_PREFIX = {"BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
                    "BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: "}

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def fit(self, texts: list[str]) -> "SentenceTransformerEmbedder":
        return self                              # pre-trained: nothing to fit

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        prefix = self.QUERY_PREFIX.get(self.model_name, "")
        return self.embed_documents([prefix + text])[0]

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.model_name)

    @classmethod
    def load(cls, path: str | Path) -> "SentenceTransformerEmbedder":
        return cls(Path(path).read_text().strip())


def make_embedder(kind: str, model_name: str | None = None):
    if kind == "lsa":
        return LSAEmbedder()
    if kind == "st":
        return SentenceTransformerEmbedder(model_name or "BAAI/bge-small-en-v1.5")
    raise ValueError("embedder must be 'lsa' or 'st'")


def load_embedder(kind: str, path: str | Path):
    return LSAEmbedder.load(path) if kind == "lsa" else SentenceTransformerEmbedder.load(path)
