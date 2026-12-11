import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from rag.llm import OllamaLLM, OpenAICompatibleLLM
from rag.prompts import NOT_FOUND


class _FakeLLMServer(BaseHTTPRequestHandler):
    """Pretends to be Ollama (/api/chat) and an OpenAI-compatible server (/v1/chat/completions)."""
    last_body: dict = {}
    last_auth: str = ""

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).last_body, type(self).last_auth = body, self.headers.get("Authorization", "")
        text = "The address is 0x44 [1]."
        if self.path == "/api/chat":
            reply = {"message": {"role": "assistant", "content": text}}
        elif self.path == "/v1/chat/completions":
            reply = {"choices": [{"message": {"role": "assistant", "content": text}}]}
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def fake_server():
    server = HTTPServer(("127.0.0.1", 0), _FakeLLMServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_ollama_client(fake_server, pipeline):
    hits = pipeline.retriever.retrieve("KTH-20 I2C address", k=2)
    out = OllamaLLM("llama3.2:3b", fake_server).generate("What is the I2C address?", hits)
    assert "0x44" in out
    body = _FakeLLMServer.last_body
    assert body["model"] == "llama3.2:3b" and body["stream"] is False
    assert body["messages"][0]["role"] == "system" and "[1]" in body["messages"][1]["content"]


def test_openai_compatible_client_sends_key(fake_server, pipeline):
    hits = pipeline.retriever.retrieve("KTH-20 I2C address", k=2)
    llm = OpenAICompatibleLLM("some-model", f"{fake_server}/v1", api_key="sk-test")
    assert "0x44" in llm.generate("What is the I2C address?", hits)
    assert _FakeLLMServer.last_auth == "Bearer sk-test"


def test_unreachable_server_raises_clear_error(pipeline):
    with pytest.raises(RuntimeError, match="cannot reach"):
        OllamaLLM("x", "http://127.0.0.1:9").generate("q", [])


def test_pipeline_answers_with_citation(pipeline):
    out = pipeline.ask("What is the I2C address of the KTH-20 sensor?")
    assert "0x44" in out["answer"] and not out["abstained"]
    assert out["citations"] and out["citations"][0]["source"] == "kth20_sensor_datasheet.md"


def test_pipeline_abstains_when_answer_is_missing(pipeline):
    out = pipeline.ask("Who is the CEO of Kestrel Microsystems?")
    assert out["answer"] == NOT_FOUND and out["abstained"]


def test_index_can_be_reloaded(pipeline):
    from rag import RAGPipeline
    again = RAGPipeline.load(pipeline.settings)
    assert len(again.chunks) == len(pipeline.chunks)
    assert again.ask("KM-32L Stop mode current")["sources"][0]["id"] == \
        pipeline.ask("KM-32L Stop mode current")["sources"][0]["id"]
