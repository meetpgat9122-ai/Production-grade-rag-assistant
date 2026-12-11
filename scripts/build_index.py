"""Build the search index from every .md/.txt/.pdf file in the docs folder.

    python scripts/build_index.py                         # offline LSA embeddings (default)
    python scripts/build_index.py --embedder st           # neural embeddings (BAAI/bge-small-en-v1.5)
    python scripts/build_index.py --docs my_pdfs/ --index my_index/
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag import RAGPipeline, Settings  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs")
    ap.add_argument("--index")
    ap.add_argument("--embedder", choices=["lsa", "st"])
    ap.add_argument("--chunk-size", type=int)
    ap.add_argument("--chunk-overlap", type=int)
    a = ap.parse_args()
    s = Settings.from_env(docs_dir=a.docs, index_dir=a.index, embedder=a.embedder, chunk_size=a.chunk_size,
                          chunk_overlap=a.chunk_overlap)
    RAGPipeline.build(s)
    print(json.dumps(json.loads((Path(s.index_dir) / "manifest.json").read_text()), indent=2))


if __name__ == "__main__":
    main()
