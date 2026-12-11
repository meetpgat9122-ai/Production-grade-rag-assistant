from rag.chunking import chunk_documents, split_sections
from rag.loaders import Document
from rag.text import reflow_pdf_text, split_sentences, tokenize


def test_tokenizer_keeps_part_numbers_and_splits_hyphens():
    toks = tokenize("The KM-32L runs at 3.3 V; high-repeatability mode")
    assert "km-32l" in toks and "km" in toks and "3.3" in toks
    assert "high" in toks and "repeatability" in toks
    assert "the" not in toks                                   # stop-word removed


def test_light_stemmer_is_consistent():
    assert tokenize("transmitting")[0] == tokenize("transmit")[0]
    assert tokenize("charges")[0] == tokenize("charging")[0]
    assert tokenize("batteries")[0] == tokenize("battery")[0]


def test_table_rows_get_column_names():
    units = split_sentences("| Mode | Current |\n|---|---|\n| Stop | 2.1 uA |")
    assert units == ["Mode: Stop; Current: 2.1 uA"]


def test_pdf_reflow_joins_broken_lines_but_not_headings():
    text = "1. Installation\nThe SDK requires Python 3.10 or\nnewer.\n2. GPIO API\nCall gpio_init."
    assert reflow_pdf_text(text).splitlines() == [
        "1. Installation", "The SDK requires Python 3.10 or newer.", "2. GPIO API", "Call gpio_init."]


def test_sections_follow_markdown_headings():
    doc = Document(text="# Title\nintro\n## A\ntext a\n### A1\ntext a1\n## B\ntext b", source="x.md",
                   metadata={"type": "markdown"})
    assert [s for s, _ in split_sections(doc)] == ["Title", "Title > A", "Title > A > A1", "Title > B"]


def test_chunks_respect_max_size_and_have_unique_ids():
    body = "\n\n".join(f"Paragraph {i}. " + "word " * 40 for i in range(20))
    doc = Document(text=f"# Doc\n## Sec\n{body}", source="d.md", metadata={"type": "markdown"})
    chunks = chunk_documents([doc], max_chars=500, overlap_chars=100)
    assert len(chunks) > 3
    assert all(len(c.text) <= 500 + 100 + 4 for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)
    assert all(c.section == "Doc > Sec" for c in chunks)
