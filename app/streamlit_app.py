"""Chat UI for the RAG assistant.

    streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from rag import RAGPipeline, Settings  # noqa: E402

st.set_page_config(page_title="TechDoc RAG", page_icon=":books:", layout="wide")


@st.cache_resource
def get_pipeline(mode: str, backend: str, model: str):
    settings = Settings.from_env(retrieval_mode=mode, llm_backend=backend, llm_model=model or None)
    try:
        return RAGPipeline.load(settings)
    except FileNotFoundError:
        return RAGPipeline.build(settings)


with st.sidebar:
    st.header("Settings")
    mode = st.selectbox("Retrieval", ["hybrid", "bm25", "dense"])
    backend = st.selectbox("Answer generator", ["extractive", "ollama", "openai"],
                           help="extractive works offline; ollama/openai need a running model (see README)")
    model = st.text_input("LLM model", value=Settings.from_env().llm_model)
    top_k = st.slider("Passages to retrieve", 1, 8, 4)
    uploaded = st.file_uploader("Add a document", type=["pdf", "md", "txt"])
    if uploaded is not None and st.button("Add and re-index"):
        docs_dir = Path(Settings.from_env().docs_dir)
        (docs_dir / uploaded.name).write_bytes(uploaded.getvalue())
        RAGPipeline.build(Settings.from_env())
        get_pipeline.clear()
        st.success(f"Indexed {uploaded.name}")

rag = get_pipeline(mode, backend, model)
st.title("Ask your technical documents")
st.caption(f"{len(rag.chunks)} chunks from {len({c.source for c in rag.chunks})} documents | "
           f"retrieval={rag.retriever.mode} | generator={rag.llm.name}")

if "history" not in st.session_state:
    st.session_state.history = []

for turn in st.session_state.history:
    st.chat_message("user").write(turn["question"])
    st.chat_message("assistant").write(turn["answer"])

if question := st.chat_input("e.g. What is the I2C address of the KTH-20?"):
    st.chat_message("user").write(question)
    try:
        out = rag.ask(question, k=top_k)
    except RuntimeError as err:
        st.error(str(err))
        st.stop()
    with st.chat_message("assistant"):
        st.write(out["answer"])
        with st.expander(f"Sources ({out['timing_ms']['retrieval']} ms retrieval, "
                         f"{out['timing_ms']['generation']} ms generation)"):
            for i, s in enumerate(out["sources"], start=1):
                page = f", page {s['page']}" if s["page"] else ""
                st.markdown(f"**[{i}] {s['source']}{page}** - {s['section']}  \nscore {s['score']}")
                st.text(s["text"][:600])
    st.session_state.history.append({"question": question, "answer": out["answer"]})
