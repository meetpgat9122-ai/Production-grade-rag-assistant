"""Ask questions from the command line.

    python scripts/ask.py "What is the I2C address of the KTH-20?"
    python scripts/ask.py                     # interactive mode
    RAG_LLM_BACKEND=ollama RAG_LLM_MODEL=llama3.2:3b python scripts/ask.py "..."
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag import RAGPipeline, Settings  # noqa: E402


def show(out: dict) -> None:
    print(f"\n{out['answer']}\n")
    for i, s in enumerate(out["sources"], start=1):
        page = f" p.{s['page']}" if s["page"] else ""
        print(f"  [{i}] {s['source']}{page} | {s['section']}  (score {s['score']})")
    t = out["timing_ms"]
    print(f"  retrieval {t['retrieval']} ms | generation {t['generation']} ms | {out['config']}\n")


def main():
    rag = RAGPipeline.load(Settings.from_env())
    if len(sys.argv) > 1:
        show(rag.ask(" ".join(sys.argv[1:])))
        return
    print("Ask a question about your documents (empty line to quit).")
    while (q := input("> ").strip()):
        show(rag.ask(q))


if __name__ == "__main__":
    main()
