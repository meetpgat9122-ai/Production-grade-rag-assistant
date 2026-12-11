import shutil
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
try:                                   # FastAPI file uploads need python-multipart
    import python_multipart  # noqa: F401
except ImportError:
    pytest.importorskip("multipart")
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "data" / "docs", tmp_path / "docs")
    monkeypatch.setenv("RAG_DOCS_DIR", str(tmp_path / "docs"))
    monkeypatch.setenv("RAG_INDEX_DIR", str(tmp_path / "index"))
    from api.main import app
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json()["chunks"] > 10


def test_ask(client):
    r = client.post("/ask", json={"question": "What is the I2C address of the KTH-20?", "top_k": 3})
    assert r.status_code == 200 and "0x44" in r.json()["answer"]


def test_upload_new_document(client):
    r = client.post("/documents", files={"file": ("note.md", b"# Note\n\nThe secret code is 7731.", "text/markdown")})
    assert r.status_code == 200
    assert "7731" in client.post("/ask", json={"question": "What is the secret code?"}).json()["answer"]
