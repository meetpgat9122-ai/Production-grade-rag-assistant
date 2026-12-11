"""REST API for the RAG assistant.

    uvicorn api.main:app --reload
    open http://127.0.0.1:8000/docs

Endpoints
    GET  /health          index statistics
    POST /ask             {"question": "...", "top_k": 4}
    POST /documents       upload a .pdf/.md/.txt file -> saved to the docs folder and the index is rebuilt
"""
import shutil
import sys
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI, File, HTTPException, UploadFile  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from rag import RAGPipeline, Settings  # noqa: E402
from rag.loaders import SUPPORTED  # noqa: E402

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings.from_env()
    try:
        state["rag"] = RAGPipeline.load(settings)
    except FileNotFoundError:                       # first run: build the index from the docs folder
        state["rag"] = RAGPipeline.build(settings)
    yield
    state.clear()


app = FastAPI(title="TechDoc RAG", version="1.0.0", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    top_k: int = Field(4, ge=1, le=10)


@app.get("/health")
def health():
    rag = state["rag"]
    return {"status": "ok", "chunks": len(rag.chunks), "documents": sorted({c.source for c in rag.chunks}),
            "retrieval_mode": rag.retriever.mode, "embedder": rag.settings.embedder, "llm": rag.llm.name}


@app.post("/ask")
def ask(req: AskRequest):
    try:
        return state["rag"].ask(req.question, k=req.top_k)
    except RuntimeError as err:                      # e.g. the LLM server is not reachable
        raise HTTPException(status_code=502, detail=str(err))


@app.post("/documents")
def upload(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(status_code=415, detail=f"supported types: {sorted(SUPPORTED)}")
    settings = state["rag"].settings
    target = Path(settings.docs_dir) / Path(file.filename).name
    with target.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    state["rag"] = RAGPipeline.build(settings)        # small corpora: a full rebuild takes well under a second
    return {"saved": str(target), "chunks": len(state["rag"].chunks)}
