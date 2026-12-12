"""Patient copilot: answers a question (``task.inputs["question"]``) from the citation-tagged context pack.

The model returns JSON claims with source tags (guided JSON); claims that break the claim schema are
dropped here (and audited), and the verifier checks the rest against the sources. The free-text answer is
marked as model-written, so the verifier withholds it when it states unsupported numbers, uses unsafe
wording or when any claim was struck. If the model is down the run fails visibly (no answer is invented).
"""

from __future__ import annotations

import json

from corsia_schemas import AgentResult, AgentTask, Claim, SourceKind, SourceRef
from pydantic import ValidationError

from corsia_agents.agents._base import bundle_version
from corsia_agents.context import build_context_pack
from corsia_agents.llm import LLMClient
from corsia_agents.prompts import COPILOT_ANSWER, COPILOT_SCHEMA
from corsia_agents.tools import ToolGateway

MAX_QUESTION_CHARS = 2000
RULES = {"max_question_chars": MAX_QUESTION_CHARS, "schema": COPILOT_SCHEMA}


def to_source_ref(tag: str) -> SourceRef:
    ref = tag.strip().strip("⟦⟧").strip()
    if ref.startswith("calc:"):
        return SourceRef(kind=SourceKind.CALC, ref=ref)
    if ref.startswith("rag:"):
        return SourceRef(kind=SourceKind.RAG, ref=ref)
    if ref.startswith("document:"):
        return SourceRef(kind=SourceKind.DOCUMENT, ref=ref)
    return SourceRef(kind=SourceKind.FHIR, ref=ref)


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{") :]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in model output")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("model output is not a JSON object")
    return data


class Copilot:
    name = "copilot"
    version = "1.0.0"

    @property
    def bundle(self) -> str:
        return bundle_version(self.name, self.version, (COPILOT_ANSWER,), RULES)

    def run(self, task: AgentTask, gw: ToolGateway, llm: LLMClient) -> AgentResult:
        base = {
            "task_id": task.task_id,
            "agent": self.name,
            "bundle_version": self.bundle,
            "tool_trace_id": gw.trace_id,
        }
        question = str(task.inputs.get("question") or "").strip()
        missing = [m for m, ok in (("patient_key", task.patient_key), ("question", question)) if not ok]
        if missing:
            return AgentResult(
                **base,
                status="insufficient_data",
                summary="A patient and a question are needed.",
                missing_data=missing,
            )
        assert task.patient_key is not None
        question = question[:MAX_QUESTION_CHARS]
        pack = build_context_pack(gw, task.patient_key, task.intent or "copilot")
        response = llm.complete(
            COPILOT_ANSWER.messages(context=pack.render(), question=question),
            json_schema=COPILOT_SCHEMA,
            temperature=0.0,
        )
        try:
            data = _extract_json(response.text)
        except ValueError as exc:
            gw.note("llm_output_unparsed", {"prompt": COPILOT_ANSWER.tag, "error": str(exc)})
            return AgentResult(
                **base,
                status="abstain",
                tokens=response.usage,
                summary="The model's answer could not be read, so no answer is shown.",
            )

        claims: list[Claim] = []
        dropped = 0
        for raw in data.get("claims") or []:
            try:
                cites = [to_source_ref(str(c)) for c in raw.get("citations") or []]
                claims.append(
                    Claim(
                        text=str(raw.get("text", "")).strip(),
                        kind=raw.get("kind"),
                        citations=cites,
                        confidence=raw.get("confidence") or "moderate",
                    )
                )
            except (ValidationError, AttributeError, TypeError, ValueError):
                dropped += 1
        if dropped:
            gw.note("claims_dropped", {"count": dropped, "reason": "claim failed the claim schema"})
        answer = str(data.get("answer") or "").strip()
        abstain = bool(data.get("abstain")) or (not claims and not answer)
        gaps = [ln.text for ln in pack.lines if ln.section == "GAPS"]
        return AgentResult(
            **base,
            status="abstain" if abstain else "ok",
            summary=answer or "The record in context does not answer this question.",
            summary_source="model" if answer else "rules",
            claims=claims,
            missing_data=gaps,
            tokens=response.usage,
        )
