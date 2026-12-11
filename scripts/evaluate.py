"""Evaluate retrieval (BM25 vs dense vs hybrid) and end-to-end answers on data/eval/questions.json.

    python scripts/evaluate.py                          # LSA embeddings, extractive answers (offline)
    python scripts/evaluate.py --embedder st            # neural embeddings
    RAG_LLM_BACKEND=ollama python scripts/evaluate.py   # grade a real LLM
    python scripts/evaluate.py --chunk-sweep            # also compare chunk sizes
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from rag import RAGPipeline, Settings  # noqa: E402
from rag.evaluation import answer_metrics, load_questions, retrieval_metrics  # noqa: E402
from rag.retriever import Retriever  # noqa: E402


def retrieval_table(rag, questions):
    rows = {}
    for mode in ("bm25", "dense", "hybrid"):
        r = Retriever(rag.chunks, rag.bm25, rag.store, rag.embedder, mode=mode)
        rows[mode] = retrieval_metrics(r, questions)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedder", choices=["lsa", "st"], default="lsa")
    ap.add_argument("--questions", default="data/eval/questions.json")
    ap.add_argument("--chunk-sweep", action="store_true")
    a = ap.parse_args()

    questions = load_questions(a.questions)
    settings = Settings.from_env(embedder=a.embedder, index_dir=f"index_eval_{a.embedder}")
    rag = RAGPipeline.build(settings)

    report = {"embedder": a.embedder, "n_chunks": len(rag.chunks), "retrieval": retrieval_table(rag, questions)}
    print(f"\nRetrieval ({len(rag.chunks)} chunks, {report['retrieval']['bm25']['n_questions']} questions, "
          f"embedder={a.embedder})")
    print(f"{'mode':8s} {'Hit@1':>7s} {'Hit@3':>7s} {'Hit@5':>7s} {'MRR@10':>7s}")
    for mode, m in report["retrieval"].items():
        print(f"{mode:8s} {m['hit@1']:7.3f} {m['hit@3']:7.3f} {m['hit@5']:7.3f} {m['mrr@10']:7.3f}")

    settings.retrieval_mode = "hybrid"
    rag = RAGPipeline.load(settings)
    ans = answer_metrics(rag, questions)
    lat = [rag.ask(q["question"])["timing_ms"]["retrieval"] for q in questions[:30]]
    ans["median_retrieval_ms"] = float(np.median(lat))
    report["answers"] = {"llm": rag.llm.name, **ans}
    print(f"\nEnd-to-end (hybrid retrieval, top-{settings.top_k}, generator={rag.llm.name})")
    for key in ("answer_accuracy", "citation_accuracy", "false_abstention_rate", "unanswerable_abstention_rate",
                "median_retrieval_ms"):
        print(f"  {key:30s} {ans[key]:.3f}")

    if a.chunk_sweep:
        report["chunk_sweep"] = {}
        print("\nChunk-size sweep (hybrid retrieval)")
        for size in (300, 500, 800, 1200):
            s = Settings.from_env(embedder=a.embedder, index_dir=f"index_eval_{a.embedder}_{size}",
                                  chunk_size=size, chunk_overlap=min(150, size // 4))
            r = RAGPipeline.build(s)
            m = retrieval_metrics(Retriever(r.chunks, r.bm25, r.store, r.embedder, mode="hybrid"), questions)
            report["chunk_sweep"][size] = {k: v for k, v in m.items() if k != "per_question"} | \
                {"n_chunks": len(r.chunks)}
            print(f"  chunk_size={size:5d}  chunks={len(r.chunks):4d}  Hit@1={m['hit@1']:.3f}  MRR={m['mrr@10']:.3f}")

    Path("results").mkdir(exist_ok=True)
    out = Path("results") / f"eval_{a.embedder}_{rag.llm.name}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nsaved {out}")


if __name__ == "__main__":
    main()
