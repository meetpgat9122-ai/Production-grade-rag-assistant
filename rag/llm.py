"""
Answer generators ("the G in RAG").

* ExtractiveAnswerer   - no LLM at all. Picks the best-matching sentences from the retrieved chunks
                         and cites them. Works offline; also a useful baseline for evaluation.
* OllamaLLM            - a local open-weights model served by Ollama (e.g. llama3.2:3b, qwen2.5:3b).
* OpenAICompatibleLLM  - any server that speaks the OpenAI /chat/completions protocol
                         (OpenAI, Groq, Google Gemini's OpenAI-compatible endpoint, vLLM, LM Studio ...).

The HTTP clients use only the Python standard library, so there is no SDK lock-in.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .bm25 import BM25Index
from .prompts import NOT_FOUND, build_messages
from .text import QUESTION_WORDS, split_sentences, tokenize


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: float = 120) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"LLM server returned HTTP {err.code}: {err.read().decode('utf-8', 'ignore')[:300]}")
    except urllib.error.URLError as err:
        raise RuntimeError(f"cannot reach LLM server at {url}: {err.reason}")


class ExtractiveAnswerer:
    name = "extractive"

    def __init__(self, bm25: BM25Index, max_sentences: int = 2, min_coverage: float = 0.5):
        self.bm25, self.max_sentences, self.min_coverage = bm25, max_sentences, min_coverage

    def _idf(self, term: str) -> float:
        return self.bm25.idf.get(term, self.bm25.unseen_idf())

    def generate(self, question: str, hits) -> str:
        q_terms = set(tokenize(question)) - QUESTION_WORDS
        if not q_terms or not hits:
            return NOT_FOUND
        total = sum(self._idf(t) for t in q_terms)
        candidates = []
        for i, h in enumerate(hits, start=1):
            header = set(tokenize(h.chunk.section))
            for sent in split_sentences(h.chunk.text):
                # "coverage" = share of the question's (IDF-weighted) terms found in this sentence + its heading
                coverage = sum(self._idf(t) for t in q_terms & (set(tokenize(sent)) | header)) / total
                candidates.append((coverage - 0.03 * (i - 1), coverage, i, sent))
        if not candidates:
            return NOT_FOUND
        candidates.sort(key=lambda c: c[0], reverse=True)
        best = candidates[0][1]
        if best < self.min_coverage:                       # the question's key terms are not in the context
            return NOT_FOUND
        picked, seen = [], set()
        for _, cov, i, sent in candidates:
            if cov < 0.75 * best or sent in seen:
                continue
            picked.append(f"{sent} [{i}]")
            seen.add(sent)
            if len(picked) == self.max_sentences:
                break
        return " ".join(picked)


class OllamaLLM:
    name = "ollama"

    def __init__(self, model: str = "llama3.2:3b", base_url: str = "http://localhost:11434",
                 temperature: float = 0.0):
        self.model, self.base_url, self.temperature = model, base_url.rstrip("/"), temperature

    def generate(self, question: str, hits) -> str:
        out = _post_json(f"{self.base_url}/api/chat", {
            "model": self.model, "messages": build_messages(question, hits), "stream": False,
            "options": {"temperature": self.temperature}})
        return out["message"]["content"].strip()


class OpenAICompatibleLLM:
    name = "openai"

    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1", api_key: str = "",
                 temperature: float = 0.0):
        self.model, self.base_url, self.api_key, self.temperature = model, base_url.rstrip("/"), api_key, temperature

    def generate(self, question: str, hits) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        out = _post_json(f"{self.base_url}/chat/completions", {
            "model": self.model, "messages": build_messages(question, hits), "temperature": self.temperature},
            headers=headers)
        return out["choices"][0]["message"]["content"].strip()


def make_llm(settings, bm25: BM25Index):
    backend = settings.llm_backend
    if backend == "extractive":
        return ExtractiveAnswerer(bm25)
    if backend == "ollama":
        return OllamaLLM(settings.llm_model, settings.llm_base_url or "http://localhost:11434")
    if backend == "openai":
        return OpenAICompatibleLLM(settings.llm_model, settings.llm_base_url or "https://api.openai.com/v1",
                                   settings.llm_api_key)
    raise ValueError("RAG_LLM_BACKEND must be 'extractive', 'ollama' or 'openai'")
