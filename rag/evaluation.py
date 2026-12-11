"""
Evaluation for RAG. Measure retrieval and generation separately, otherwise you cannot tell
which half is failing.

Retrieval (answerable questions)
    Hit@k   - is at least one relevant chunk in the top k?
    MRR@10  - mean of 1/rank of the first relevant chunk (0 if not in the top 10)
    A chunk is "relevant" if it comes from the expected file and contains every evidence string.

Generation
    Answer accuracy   - the answer contains every expected key fact (units/spacing normalised)
    Citation accuracy - at least one cited passage is a relevant chunk
    Abstention        - on unanswerable questions the system must say it could not find the answer;
                        on answerable ones it must NOT abstain (false-abstention rate)
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def normalize(s: str) -> str:
    """Lower-case, unify micro signs and +/-, drop all whitespace: '2.1 μA' == '2.1µA' == '2.1 uA'."""
    s = s.lower().replace("µ", "u").replace("μ", "u").replace("±", "+/-")
    return re.sub(r"\s+", "", s)


def load_questions(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def is_relevant(chunk: dict, item: dict) -> bool:
    text = normalize(chunk["text"])
    return chunk["source"] == item["source"] and all(normalize(e) in text for e in item["evidence"])


def retrieval_metrics(retriever, questions: list[dict], ks=(1, 3, 5)) -> dict:
    answerable = [q for q in questions if q["type"] == "answerable"]
    hits = {k: 0 for k in ks}
    rr_sum, per_question = 0.0, []
    for q in answerable:
        ranked = [h.chunk.to_dict() for h in retriever.retrieve(q["question"], k=10)]
        first = next((i for i, c in enumerate(ranked, start=1) if is_relevant(c, q)), None)
        for k in ks:
            hits[k] += int(first is not None and first <= k)
        rr_sum += 1.0 / first if first else 0.0
        per_question.append({"id": q["id"], "first_relevant_rank": first})
    n = len(answerable)
    return {**{f"hit@{k}": hits[k] / n for k in ks}, "mrr@10": rr_sum / n, "n_questions": n,
            "per_question": per_question}


def answer_metrics(pipeline, questions: list[dict], k: int | None = None) -> dict:
    rows, correct, cited_ok, false_abstain, true_abstain = [], 0, 0, 0, 0
    answerable = [q for q in questions if q["type"] == "answerable"]
    unanswerable = [q for q in questions if q["type"] == "unanswerable"]
    for q in questions:
        out = pipeline.ask(q["question"], k=k)
        row = {"id": q["id"], "question": q["question"], "answer": out["answer"], "abstained": out["abstained"]}
        if q["type"] == "answerable":
            ok = (not out["abstained"]) and all(normalize(a) in normalize(out["answer"]) for a in q["answer_contains"])
            cite = any(is_relevant(c, q) for c in out["citations"])
            correct += ok
            cited_ok += cite
            false_abstain += out["abstained"]
            row.update(correct=ok, citation_ok=cite)
        else:
            true_abstain += out["abstained"]
            row.update(correct=out["abstained"])
        rows.append(row)
    na, nu = len(answerable), max(len(unanswerable), 1)
    return {"answer_accuracy": correct / na, "citation_accuracy": cited_ok / na,
            "false_abstention_rate": false_abstain / na, "unanswerable_abstention_rate": true_abstain / nu,
            "n_answerable": na, "n_unanswerable": len(unanswerable), "rows": rows}
