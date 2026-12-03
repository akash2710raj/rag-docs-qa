import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import generate

CHUNKS = [
    {"title": "Kafka", "heading": "Topics", "text": "Topics are partitioned."},
    {"title": "Spark", "heading": "Intro", "text": "Spark runs on a cluster."},
]


def test_prompt_numbers_the_chunks_and_includes_the_question():
    prompt = generate.build_prompt("How is data split?", CHUNKS)
    assert "[1] Kafka - Topics" in prompt
    assert "[2] Spark - Intro" in prompt
    assert "Question: How is data split?" in prompt


def test_no_chunks_means_no_llm_call(monkeypatch):
    monkeypatch.setattr(generate, "load_dotenv", lambda *a, **k: None)
    assert generate.generate("anything", []) == generate.NO_ANSWER


def test_missing_key_gives_a_clear_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(generate.LLMError, match="GEMINI_API_KEY"):
        generate.ask_gemini("prompt")


class Reply:
    def __init__(self, status_code):
        self.status_code = status_code
        self.ok = status_code == 200

    def json(self):
        return {"done": True} if self.ok else {"error": {"message": "busy"}}


def test_busy_server_is_retried(monkeypatch):
    replies = iter([Reply(503), Reply(200)])
    monkeypatch.setattr(generate.requests, "request", lambda *a, **k: next(replies))
    monkeypatch.setattr(generate.time, "sleep", lambda seconds: None)
    assert generate.call("GET", "https://example.org") == {"done": True}


def test_gives_up_after_the_last_retry(monkeypatch):
    monkeypatch.setattr(generate.requests, "request", lambda *a, **k: Reply(503))
    monkeypatch.setattr(generate.time, "sleep", lambda seconds: None)
    with pytest.raises(generate.LLMError, match="503"):
        generate.call("GET", "https://example.org")


def test_gemini_answer_is_read_from_the_response(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    reply = {"candidates": [{"content": {"parts": [{"text": " In partitions [1]. "}]}}]}
    monkeypatch.setattr(generate, "call", lambda *a, **k: reply)
    assert generate.ask_gemini("prompt") == "In partitions [1]."
