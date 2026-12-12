"""Shared pieces for domain agents: the Agent protocol, bundle hashing, guarded LLM explanations."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from typing import Any, Protocol, runtime_checkable

from corsia_schemas import AgentResult, AgentTask, Claim, ProposedAction, Usage

from corsia_agents.llm import LLMClient
from corsia_agents.prompts import Prompt
from corsia_agents.safety import DOWNPLAY_PATTERN, unsafe_wording
from corsia_agents.tools import ToolGateway
from corsia_agents.verifier import calc_contradiction, numbers_in, numbers_supported


@runtime_checkable
class Agent(Protocol):
    name: str
    version: str

    def run(self, task: AgentTask, gw: ToolGateway, llm: LLMClient) -> AgentResult: ...


def bundle_version(name: str, version: str, prompts: tuple[Prompt, ...], rules: dict[str, Any]) -> str:
    """Content hash of what defines the agent's behaviour (plan §3.7): code version, prompts, rules."""
    material = json.dumps(
        {"agent": f"{name}@{version}", "prompts": [p.sha256 for p in prompts], "rules": rules},
        sort_keys=True,
        default=str,
    )
    return f"{name}@{version}#{hashlib.sha256(material.encode()).hexdigest()[:12]}"


def add_usage(a: Usage, b: Usage) -> Usage:
    return Usage(
        prompt_tokens=a.prompt_tokens + b.prompt_tokens,
        completion_tokens=a.completion_tokens + b.completion_tokens,
    )


def render_findings(claims: list[Claim]) -> str:
    lines = []
    for claim in claims:
        tags = " ".join(f"⟦{c.ref}⟧" for c in claim.citations)
        lines.append(f"- {claim.text} {tags}".rstrip())
    return "\n".join(lines)


# Wording that would overrule a rule that has fired. The model explains; it does not decide.
DOWNPLAY = DOWNPLAY_PATTERN


def guarded_explanation(
    gw: ToolGateway,
    llm: LLMClient,
    prompt: Prompt,
    findings: list[Claim],
    fallback: str,
    *,
    calcs: Iterable[object] = (),
    rule_fired: bool = False,
    **fields: str,
) -> tuple[str, Usage, bool]:
    """Ask the model to explain rule-derived findings. The text is used only if every number it states is
    one of the findings' numbers, it does not contradict a calc output, it does not say or imply that an
    action was taken or a diagnosis made (corsia_agents.safety), and (when a rule fired) it does not play
    the alert down; otherwise, or if the model is down, the deterministic fallback is used.

    Returns (text, usage, model_text_used).
    """
    calcs = list(calcs)
    allowed = [n.value for claim in findings for n in numbers_in(claim.text)]
    try:
        response = llm.complete(
            prompt.messages(findings=render_findings(findings), **fields), temperature=0.0
        )
    except Exception as exc:  # model down: the rules still work (plan §4 fallbacks)
        gw.note("llm_unavailable", {"prompt": prompt.tag, "error": type(exc).__name__})
        return fallback, Usage(), False
    text = response.text.strip()
    if not text:
        gw.note("llm_empty", {"prompt": prompt.tag})
        return fallback, response.usage, False
    reason = None
    if not numbers_supported(text, allowed):
        reason = "states numbers not in the findings"
    elif (contradiction := calc_contradiction(text, calcs)) is not None:
        reason = f"contradicts a calculation: {contradiction}"
    elif (unsafe := unsafe_wording(text, allow_doses=False)) is not None:
        reason = unsafe
    elif rule_fired and DOWNPLAY.search(text):
        reason = "plays down an alert the rules raised"
    if reason is not None:
        gw.note("llm_text_rejected", {"prompt": prompt.tag, "reason": reason})
        return fallback, response.usage, False
    return text, response.usage, True


def try_draft(gw: ToolGateway, action: ProposedAction, notes: list[str]) -> ProposedAction | None:
    """Draft an action; when policy says the principal is read-only for this patient, record why instead."""
    try:
        return gw.draft(action)
    except PermissionError:
        notes.append(f"not drafted (read-only access): {action.title}")
        return None
