"""Prompt templates. Grounding + citations + permission to say "I don't know" = fewer hallucinations."""
from __future__ import annotations

NOT_FOUND = "I couldn't find this in the provided documents."

SYSTEM_PROMPT = f"""You are a precise assistant for electronics and firmware documentation.
Rules:
1. Answer ONLY with facts stated in the numbered context passages. Do not use outside knowledge.
2. Cite every fact with the passage number in square brackets, e.g. [2]. Use only numbers that exist.
3. Keep exact values and units as written (e.g. 2.1 µA, 0x44, 4.5 V to 28 V).
4. If the context does not contain the answer, reply exactly: "{NOT_FOUND}"
5. Be concise: one to four sentences, or a short list."""


def format_context(hits) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        loc = h.chunk.source + (f", page {h.chunk.page}" if h.chunk.page else "")
        blocks.append(f"[{i}] ({loc} | {h.chunk.section})\n{h.chunk.text}")
    return "\n\n".join(blocks)


def build_messages(question: str, hits) -> list[dict]:
    user = f"Context passages:\n\n{format_context(hits)}\n\nQuestion: {question}\nAnswer:"
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
