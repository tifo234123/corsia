from __future__ import annotations

import json

import httpx
import pytest
from corsia_agents.llm import (
    DEV_MODEL_LABEL,
    FakeLLMClient,
    LLMError,
    OpenAICompatibleClient,
    client_from_env,
    dev_responder,
)
from corsia_agents.prompts import COPILOT_ANSWER, COPILOT_SCHEMA

MESSAGES = [{"role": "system", "content": "sys"}, {"role": "user", "content": "hello"}]


def _transport(captured: list[httpx.Request], status: int = 200, body: dict | str | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        if isinstance(body, str):
            return httpx.Response(status, text=body)
        return httpx.Response(
            status,
            json=body
            if body is not None
            else {
                "id": "x",
                "model": "google/medgemma-2-26b",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "the answer"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
            },
        )

    return httpx.MockTransport(handler)


def test_request_shape_with_guided_json_response_format():
    captured: list[httpx.Request] = []
    client = OpenAICompatibleClient(
        "http://vllm:8000", "google/medgemma-2-26b", api_key="k", transport=_transport(captured)
    )
    resp = client.complete(MESSAGES, json_schema=COPILOT_SCHEMA, temperature=0.0)
    req = captured[0]
    assert req.method == "POST"
    assert str(req.url) == "http://vllm:8000/v1/chat/completions"
    assert req.headers["Authorization"] == "Bearer k"
    body = json.loads(req.content)
    assert body["model"] == "google/medgemma-2-26b"
    assert body["messages"] == MESSAGES
    assert body["temperature"] == 0.0 and body["stream"] is False
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["schema"] == COPILOT_SCHEMA
    assert body["response_format"]["json_schema"]["name"] == "copilot_answer"
    assert "guided_json" not in body
    assert resp.text == "the answer"
    assert (resp.usage.prompt_tokens, resp.usage.completion_tokens) == (12, 3)
    assert resp.model == "google/medgemma-2-26b"


def test_request_shape_guided_json_mode_and_v1_base_url():
    captured: list[httpx.Request] = []
    client = OpenAICompatibleClient(
        "http://vllm:8000/v1/", "m", guided_mode="guided_json", transport=_transport(captured)
    )
    client.complete(MESSAGES, json_schema={"type": "object"})
    body = json.loads(captured[0].content)
    assert str(captured[0].url) == "http://vllm:8000/v1/chat/completions"
    assert body["guided_json"] == {"type": "object"} and "response_format" not in body
    assert captured[0].headers["Authorization"] == "Bearer none"


def test_plain_request_has_no_guided_decoding():
    captured: list[httpx.Request] = []
    OpenAICompatibleClient("http://vllm:8000", "m", transport=_transport(captured)).complete(MESSAGES)
    body = json.loads(captured[0].content)
    assert "response_format" not in body and "guided_json" not in body


@pytest.mark.parametrize(
    ("status", "body"), [(500, {"error": "boom"}), (200, {"choices": []}), (200, "not json")]
)
def test_server_errors_raise_llm_error(status, body):
    client = OpenAICompatibleClient("http://vllm:8000", "m", transport=_transport([], status, body))
    with pytest.raises(LLMError):
        client.complete(MESSAGES)


def test_fake_client_records_calls():
    fake = FakeLLMClient(lambda messages: "ok " + messages[-1]["content"])
    resp = fake.complete(MESSAGES, json_schema={"type": "object"})
    assert resp.text == "ok hello"
    assert fake.calls[0]["json_schema"] == {"type": "object"}
    assert resp.usage.completion_tokens == 2


def test_client_from_env(monkeypatch):
    monkeypatch.delenv("CORSIA_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("CORSIA_LLM_MODEL", raising=False)
    dev = client_from_env()
    assert isinstance(dev, FakeLLMClient) and "dev model" in dev.model
    monkeypatch.setenv("CORSIA_LLM_BASE_URL", "http://vllm:8000/v1")
    monkeypatch.setenv("CORSIA_LLM_MODEL", "google/medgemma-2-26b")
    real = client_from_env()
    assert isinstance(real, OpenAICompatibleClient)
    assert real.url == "http://vllm:8000/v1/chat/completions" and real.model == "google/medgemma-2-26b"


def test_dev_responder_answers_only_from_context():
    context = (
        "## LABS\n- Creatinine 2.4 mg/dL (2026-12-11 07:30) ⟦Observation/c/_history/1⟧\n"
        "- Potassium 4.9 mmol/L ⟦Observation/k/_history/1⟧"
    )
    out = json.loads(
        dev_responder(COPILOT_ANSWER.messages(context=context, question="What is the creatinine?"))
    )
    assert out["answer"].startswith(DEV_MODEL_LABEL)
    assert out["claims"] == [
        {
            "text": "Creatinine 2.4 mg/dL (2026-12-11 07:30)",
            "kind": "fact",
            "citations": ["Observation/c/_history/1"],
            "confidence": "moderate",
        }
    ]
    none = json.loads(dev_responder(COPILOT_ANSWER.messages(context=context, question="Any imaging done?")))
    assert none["abstain"] is True and none["claims"] == []
