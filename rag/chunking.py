"""
Structure-aware chunking.

1. Split each document into sections using its headings (markdown '#' headings, or numbered
   headings such as '3.1 Absolute maximum ratings' in PDFs / plain text).
2. Pack paragraphs of a section into chunks of at most `max_chars` characters; a paragraph that is
   too long is split into sentences / table rows. Consecutive chunks of one section overlap a little.
3. Every chunk remembers its heading path ("KM-32L Datasheet > 4. Power modes"). That path is
   prepended when indexing (a "contextual chunk header"), so a table row such as
   "Stop | 2.1 uA" still knows it belongs to the KM-32L power-mode table.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .loaders import Document
from .text import HEADING_RE, split_sentences

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass
class Chunk:
    id: str
    text: str
    source: str
    section: str
    page: int | None = None

    @property
    def indexed_text(self) -> str:
        """What retrieval actually sees: heading path + body."""
        return f"{self.section}\n{self.text}" if self.section else self.text

    def to_dict(self) -> dict:
        return asdict(self)


def split_sections(doc: Document) -> list[tuple[str, str]]:
    """Return (heading_path, body_text) pairs in document order."""
    stack: list[tuple[int, str]] = []          # (level, title)
    if doc.metadata.get("title"):              # PDFs / text: start every path with the document title
        stack.append((0, doc.metadata["title"]))
    sections, buf = [], []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            sections.append((" > ".join(t for _, t in stack), body))
        buf.clear()

    for line in doc.text.splitlines():
        stripped = line.strip()
        m = _MD_HEADING.match(stripped)
        level, title = (len(m.group(1)), m.group(2).strip()) if m else (None, None)
        if level is None and doc.metadata.get("type") != "markdown":
            n = HEADING_RE.match(stripped)
            if n:
                level, title = n.group(1).count(".") + 2, stripped     # numbered heading
        if level is not None and title == doc.metadata.get("title"):
            continue                           # the title line itself is already in the path
        if level is not None:
            flush()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
        else:
            buf.append(line)
    flush()
    return sections


def _paragraphs(body: str) -> list[str]:
    """Blank-line separated blocks. A whole table or list stays together as one block."""
    return [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]


def _split_long(paragraph: str, max_chars: int) -> list[str]:
    """Break an oversized paragraph into pieces made of whole sentences / table rows."""
    pieces, cur = [], ""
    for unit in split_sentences(paragraph):
        if cur and len(cur) + len(unit) + 1 > max_chars:
            pieces.append(cur)
            cur = unit
        else:
            cur = f"{cur}\n{unit}" if cur else unit
    if cur:
        pieces.append(cur)
    return pieces


def chunk_documents(docs: list[Document], max_chars: int = 800, overlap_chars: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    counter: dict[str, int] = {}
    for doc in docs:
        for section, body in split_sections(doc):
            units: list[str] = []
            for p in _paragraphs(body):
                units.extend([p] if len(p) <= max_chars else _split_long(p, max_chars))

            current: list[str] = []
            for unit in units:
                if current and sum(len(u) + 2 for u in current) + len(unit) > max_chars:
                    chunks.append(_make_chunk(doc, section, current, counter))
                    # overlap: carry the tail of the previous chunk into the next one
                    tail = _overlap(current[-1], overlap_chars) if overlap_chars else ""
                    current = [tail] if tail else []
                current.append(unit)
            if current:
                chunks.append(_make_chunk(doc, section, current, counter))
    return chunks


def _overlap(text: str, n: int) -> str:
    """Last ~n characters of `text`, starting at a word boundary so it does not begin mid-word.

    Tables are never split for overlap: a table row without its header row is misleading.
    """
    if text.lstrip().startswith("|"):
        return ""
    if len(text) <= n:
        return text
    fragment = text[-n:]
    space = fragment.find(" ")
    return fragment[space + 1:] if 0 <= space < 30 else fragment


def _make_chunk(doc: Document, section: str, parts: list[str], counter: dict) -> Chunk:
    n = counter.get(doc.source, 0)
    counter[doc.source] = n + 1
    return Chunk(id=f"{doc.source}::{n}", text="\n\n".join(parts).strip(), source=doc.source,
                 section=section, page=doc.page)
