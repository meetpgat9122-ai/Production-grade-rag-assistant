import math

from rag.bm25 import BM25Index
from rag.evaluation import is_relevant, normalize
from rag.retriever import Retriever


def test_bm25_matches_formula():
    docs = ["apple banana apple", "banana cherry", "cherry cherry cherry date"]
    idx = BM25Index(k1=1.5, b=0.75).fit(docs)
    n, avgdl = 3, (3 + 2 + 4) / 3
    idf = math.log(1 + (n - 1 + 0.5) / (1 + 0.5))              # 'apple' appears in 1 document
    expected = idf * 2 * 2.5 / (2 + 1.5 * (1 - 0.75 + 0.75 * 3 / avgdl))
    assert abs(idx.scores("apple")[0] - expected) < 1e-9
    assert idx.search("cherry", k=1)[0][0] == 2                   # highest term frequency wins


def test_bm25_save_load(tmp_path):
    idx = BM25Index().fit(["alpha beta", "beta gamma"])
    idx.save(tmp_path / "b.json")
    again = BM25Index.load(tmp_path / "b.json")
    assert again.search("gamma") == idx.search("gamma")


def test_exact_part_number_query_finds_right_document(pipeline):
    hits = pipeline.retriever.retrieve("KTH-20 I2C address", k=3)
    assert hits[0].chunk.source == "kth20_sensor_datasheet.md"


def test_all_modes_return_k_hits(pipeline):
    for mode in ("bm25", "dense", "hybrid"):
        r = Retriever(pipeline.chunks, pipeline.bm25, pipeline.store, pipeline.embedder, mode=mode)
        assert len(r.retrieve("buck converter switching frequency", k=4)) == 4


def test_normalize_unifies_units():
    assert normalize("2.1 μA") == normalize("2.1µA") == normalize("2.1 uA")


def test_relevance_needs_source_and_evidence():
    item = {"source": "a.md", "evidence": ["0x44"]}
    assert is_relevant({"source": "a.md", "text": "address 0x44"}, item)
    assert not is_relevant({"source": "b.md", "text": "address 0x44"}, item)
