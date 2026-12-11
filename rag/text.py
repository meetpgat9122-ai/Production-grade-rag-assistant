"""Tiny text utilities: tokenizer, light stemmer, stop-words, sentence splitter. No NLTK needed."""
from __future__ import annotations

import re

STOPWORDS = frozenset("""
a an and are as at be been but by can do does for from has have how i if in into is it its
me my no not of on or our should so than that the their them then there these they this to
use used using was we what when where which while who why will with you your
""".split())

# Words that only shape a question ("how MUCH", "how LONG does it TAKE"). They are ignored when
# judging whether the context covers the question, but they still go through BM25 unchanged.
QUESTION_WORDS_RAW = "much many long far take takes give gives get need happens happen mean means tell know"

_TOKEN = re.compile(r"[a-z0-9]+(?:[.\-+][a-z0-9]+)*")
HEADING_RE = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+([A-Z][^.:|]{1,70})$")


def normalize_token(t: str) -> str:
    """Light suffix-stripping stemmer: 'charges'/'charging' -> 'charg', 'transmitting' -> 'transmit'.

    Tokens containing digits (part numbers, values such as '3.3' or 'km-32l') are left untouched.
    The same function runs on documents and queries, so it only has to be consistent, not pretty.
    """
    if any(c.isdigit() for c in t):
        return t
    if len(t) > 4 and t.endswith("ies"):
        t = t[:-3] + "y"
    elif len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    for suf in ("ing", "ed"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            t = t[: -len(suf)]
            if len(t) > 2 and t[-1] == t[-2] and t[-1] not in "lsz":   # transmitt -> transmit
                t = t[:-1]
            break
    if len(t) > 3 and t.endswith("e"):
        t = t[:-1]
    return t


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    """Lower-case tokens. Hyphenated words are kept whole AND split ('km-32l' -> km-32l, km, 32l),
    so 'high-repeatability' still matches 'high repeatability'."""
    out = []
    for tok in _TOKEN.findall(text.lower()):
        parts = [tok] + (tok.split("-") if "-" in tok else [])
        for p in parts:
            if p and not (remove_stopwords and p in STOPWORDS):
                out.append(normalize_token(p))
    return out


QUESTION_WORDS = frozenset(normalize_token(w) for w in QUESTION_WORDS_RAW.split())

_SENT_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def split_sentences(text: str) -> list[str]:
    """Split into answerable units: sentences, list items and table rows.

    A table row is rewritten with its column names, e.g.
    '| Stop | 2.1 µA | 5 µs |' under header '| Mode | Typical current | Wake-up time |'
    becomes 'Mode: Stop; Typical current: 2.1 µA; Wake-up time: 5 µs'.
    """
    units, header = [], None
    lines = [ln.strip() for ln in text.splitlines()]
    for i, line in enumerate(lines):
        if not line:
            header = None
            continue
        if line.startswith("|"):
            if set(line) <= set("|-: "):                     # separator row
                continue
            cells = _cells(line)
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if header is None and nxt.startswith("|") and set(nxt) <= set("|-: "):
                header = cells                                # this row is the table header
                continue
            if header and len(header) == len(cells):
                units.append("; ".join(f"{h}: {c}" for h, c in zip(header, cells) if c and c != "-"))
            else:
                units.append(" | ".join(c for c in cells if c))
            continue
        header = None
        line = re.sub(r"^([-*]|\d+\.)\s+", "", line)         # bullets / numbered lists
        units.extend(s.strip() for s in _SENT_END.split(line) if s.strip())
    return units


def reflow_pdf_text(text: str) -> str:
    """PDF extraction breaks lines mid-sentence. Re-join them, keeping headings on their own line."""
    out: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            out.append("")
            continue
        prev = out[-1] if out else ""
        if prev and not HEADING_RE.match(s) and not HEADING_RE.match(prev) and not prev.endswith((".", ":")):
            out[-1] = f"{prev} {s}"
        else:
            out.append(s)
    return "\n".join(out)
