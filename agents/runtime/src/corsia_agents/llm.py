"""Model access. MedGemma 2 is served by vLLM behind an OpenAI-compatible API (/v1/chat/completions).

The model explains and drafts; it never decides thresholds and never does clinical arithmetic.
Prompts are not written to ops logs here; the orchestrator records hashes in the audit store.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from typing import Literal, Protocol, runtime_checkable

import httpx
from corsia_schemas import Usage
from pydantic import BaseModel, Field

DEV_MODEL_LABEL = "[dev model]"


class LLMResponse(BaseModel):
    text: str
    usage: Usage = Field(default_factory=Usage)
    model: str | None = None


class LLMError(RuntimeError):
    """The model server failed or answered with something that is not a chat completion."""


@runtime_checkable
class LLMClient(Protocol):
    def complete(
        self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0.0
    ) -> LLMResponse: ...


GuidedMode = Literal["response_format", "guided_json"]


class OpenAICompatibleClient:
    """Client for vLLM's OpenAI-compatible server.

    `base_url` may be the server root (``http://vllm:8000``) or include ``/v1``. With a `json_schema`,
    output is constrained by guided decoding: ``response_format={"type": "json_schema", ...}`` (default,
    OpenAI style, supported by current vLLM) or vLLM's ``guided_json`` extra parameter for older servers.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "none",
        timeout: float = 30,
        *,
        guided_mode: GuidedMode = "response_format",
        max_tokens: int | None = 1024,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        root = base_url.rstrip("/")
        self.url = f"{root}/chat/completions" if root.endswith("/v1") else f"{root}/v1/chat/completions"
        self.model = model
        self.guided_mode = guided_mode
        self.max_tokens = max_tokens
        self._client = httpx.Client(
            timeout=timeout,
            transport=transport,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )

    def build_request(self, messages: list[dict], *, json_schema: dict | None, temperature: float) -> dict:
        body: dict = {"model": self.model, "messages": messages, "temperature": temperature, "stream": False}
        if self.max_tokens is not None:
            body["max_tokens"] = self.max_tokens
        if json_schema is not None:
            if self.guided_mode == "guided_json":
                body["guided_json"] = json_schema
            else:
                body["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": json_schema.get("title", "corsia_output"),
                        "schema": json_schema,
                        "strict": True,
                    },
                }
        return body

    def complete(
        self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0.0
    ) -> LLMResponse:
        body = self.build_request(messages, json_schema=json_schema, temperature=temperature)
        try:
            resp = self._client.post(self.url, json=body)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"model server returned HTTP {exc.response.status_code}") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMError(
                f"model server unreachable or returned invalid JSON: {type(exc).__name__}"
            ) from exc
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("model server response has no choices[0].message.content") from exc
        usage = data.get("usage") or {}
        return LLMResponse(
            text=text,
            usage=Usage(
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
            ),
            model=data.get("model") or self.model,
        )

    def close(self) -> None:
        self._client.close()


class FakeLLMClient:
    """Deterministic client for dev and tests: `responder(messages)` returns the text."""

    def __init__(self, responder: Callable[[list[dict]], str], *, model: str = "fake") -> None:
        self.responder = responder
        self.model = model
        self.calls: list[dict] = []

    def complete(
        self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0.0
    ) -> LLMResponse:
        self.calls.append({"messages": messages, "json_schema": json_schema, "temperature": temperature})
        text = self.responder(messages)
        prompt_words = sum(len(str(m.get("content", "")).split()) for m in messages)
        return LLMResponse(
            text=text,
            usage=Usage(prompt_tokens=prompt_words, completion_tokens=len(text.split())),
            model=self.model,
        )


# -- dev model: answers only from the context pack, clearly labelled -------------------------------

_TAGGED_LINE = re.compile(r"^- (?P<text>.+?)\s+(?P<tags>(?:⟦[^⟧]+⟧\s*)+)$")
_TAG = re.compile(r"⟦([^⟧]+)⟧")
_PROMPT_ID = re.compile(r"\[prompt:(?P<id>[\w.]+)@")
_STOPWORDS = frozenset(
    [
        "what",
        "which",
        "with",
        "that",
        "this",
        "from",
        "have",
        "does",
        "about",
        "patient",
        "there",
        "their",
        "latest",
        "last",
    ]
)


def _context_lines(text: str) -> list[tuple[str, str, list[str]]]:
    """(section, text, refs) for every tagged line of a rendered context pack."""
    out, section = [], ""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        m = _TAGGED_LINE.match(line)
        if m:
            out.append((section, m.group("text").strip(), _TAG.findall(m.group("tags"))))
    return out


def dev_responder(messages: list[dict]) -> str:
    """A rule-based stand-in for the model, used when no model server is configured.

    It never invents content: answers are lines copied from the context pack with their own refs.
    """
    system = next((str(m.get("content", "")) for m in messages if m.get("role") == "system"), "")
    user = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "user")
    prompt = _PROMPT_ID.search(system) or _PROMPT_ID.search(user)
    prompt_id = prompt.group("id") if prompt else ""
    lines = _context_lines(user)
    if prompt_id.startswith("copilot"):
        q = re.search(r"QUESTION:\s*(.+)", user)
        words = {
            w for w in re.findall(r"[a-z0-9]{4,}", (q.group(1) if q else "").lower()) if w not in _STOPWORDS
        }
        hits = [ln for ln in lines if words & set(re.findall(r"[a-z0-9]{4,}", ln[1].lower()))]
        if not hits:
            return json.dumps(
                {
                    "answer": f"{DEV_MODEL_LABEL} The record in context does not answer this.",
                    "abstain": True,
                    "claims": [],
                }
            )
        hits = hits[:5]
        claims = [
            {"text": text, "kind": "fact", "citations": refs, "confidence": "moderate"}
            for _, text, refs in hits
        ]
        answer = f"{DEV_MODEL_LABEL} From the record: " + "; ".join(text for _, text, _ in hits) + "."
        return json.dumps({"answer": answer, "abstain": False, "claims": claims})
    facts = [text for section, text, _ in lines if section in ("FINDINGS", "VITALS", "LABS")]
    return f"{DEV_MODEL_LABEL} Rule-based summary for review: " + "; ".join(facts[:6]) + "."


def client_from_env() -> LLMClient:
    """OpenAI-compatible client when CORSIA_LLM_BASE_URL and CORSIA_LLM_MODEL are set, else the dev model."""
    base_url = os.environ.get("CORSIA_LLM_BASE_URL", "").strip()
    model = os.environ.get("CORSIA_LLM_MODEL", "").strip()
    if base_url and model:
        return OpenAICompatibleClient(
            base_url,
            model,
            api_key=os.environ.get("CORSIA_LLM_API_KEY", "none"),
            timeout=float(os.environ.get("CORSIA_LLM_TIMEOUT", "30")),
            guided_mode="guided_json"
            if os.environ.get("CORSIA_LLM_GUIDED") == "guided_json"
            else "response_format",
        )
    return FakeLLMClient(dev_responder, model="dev model (rule-based, no LLM)")
