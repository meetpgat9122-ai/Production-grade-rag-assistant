"""All settings in one place. Override any of them with environment variables or a .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass, fields

try:                                    # optional: read a .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class Settings:
    docs_dir: str = "data/docs"
    index_dir: str = "index"
    embedder: str = "lsa"                          # "lsa" (offline) or "st" (sentence-transformers)
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    retrieval_mode: str = "hybrid"                 # "bm25" | "dense" | "hybrid"
    top_k: int = 4
    chunk_size: int = 800
    chunk_overlap: int = 150
    use_reranker: bool = False
    llm_backend: str = "extractive"                # "extractive" | "ollama" | "openai"
    llm_model: str = "llama3.2:3b"
    llm_base_url: str = ""
    llm_api_key: str = ""

    @classmethod
    def from_env(cls, **overrides) -> "Settings":
        """Environment variable RAG_<FIELD_NAME> overrides each default, e.g. RAG_LLM_BACKEND=ollama."""
        values = {}
        for f in fields(cls):
            raw = os.getenv(f"RAG_{f.name.upper()}")
            if raw is None:
                continue
            if f.type in ("int", int):
                values[f.name] = int(raw)
            elif f.type in ("bool", bool):
                values[f.name] = raw.strip().lower() in ("1", "true", "yes")
            else:
                values[f.name] = raw
        values.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**values)
