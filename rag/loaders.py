"""Load .md / .txt / .pdf files into `Document` objects (one per file, or one per PDF page)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .text import reflow_pdf_text

SUPPORTED = {".md", ".markdown", ".txt", ".pdf"}


@dataclass
class Document:
    text: str
    source: str                       # file name, shown in citations
    page: int | None = None           # 1-based page for PDFs
    metadata: dict = field(default_factory=dict)


def _clean(text: str) -> str:
    text = text.replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"-\n(?=[a-z])", "", text)          # re-join words hyphenated across PDF lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(path: Path) -> list[Document]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [reflow_pdf_text(_clean(p.extract_text() or "")) for p in reader.pages]
    # Document title: PDF metadata if present, otherwise the first line of page 1
    title = (reader.metadata.title if reader.metadata and reader.metadata.title else "") or \
        next((ln.strip() for ln in (pages[0] if pages else "").splitlines() if ln.strip()), path.stem)
    return [Document(text=t, source=path.name, page=i, metadata={"type": "pdf", "title": title})
            for i, t in enumerate(pages, start=1) if t]


def load_file(path: str | Path) -> list[Document]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix in SUPPORTED:
        return [Document(text=_clean(path.read_text(encoding="utf-8", errors="ignore")), source=path.name,
                         metadata={"type": "markdown" if suffix != ".txt" else "text"})]
    raise ValueError(f"unsupported file type: {path.suffix}")


def load_directory(folder: str | Path) -> list[Document]:
    docs = []
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            docs.extend(load_file(path))
    if not docs:
        raise FileNotFoundError(f"no .md/.txt/.pdf files found in {folder}")
    return docs
