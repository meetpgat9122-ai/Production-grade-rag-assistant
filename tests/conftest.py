import shutil
from pathlib import Path

import pytest

from rag import RAGPipeline, Settings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def pipeline(tmp_path_factory):
    """Index the bundled sample documents once per test session (offline LSA + extractive)."""
    tmp = tmp_path_factory.mktemp("rag")
    docs = tmp / "docs"
    shutil.copytree(ROOT / "data" / "docs", docs)
    settings = Settings(docs_dir=str(docs), index_dir=str(tmp / "index"), embedder="lsa",
                        retrieval_mode="hybrid", llm_backend="extractive")
    return RAGPipeline.build(settings)
