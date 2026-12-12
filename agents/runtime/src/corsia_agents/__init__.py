"""Corsia agent runtime (contract B in docs/architecture/CONTRACTS.md).

- store         FHIR R4 store with version history (InMemoryFhirStore for dev/tests)
- audit         append-only, hash-chained audit log (memory or JSONL)
- policy        explicit access rules (read / draft / approve / reject)
- tools         ToolGateway: every data access policy-checked, budgeted and audited
- context       citation-tagged context packs
- llm           OpenAI-compatible client (vLLM serving MedGemma 2), fake and dev clients
- prompts       versioned prompt constants
- verifier      citation and number checks -> PASS / PARTIAL / FAIL
- agents        sepsis_sentinel, results_reader, copilot (rules decide, the model explains)
- orchestrator  run_task with budgets and audit; ActionStore approval gate
"""

from corsia_agents.audit import AuditLog
from corsia_agents.context import ContextLine, ContextPack, build_context_pack
from corsia_agents.llm import FakeLLMClient, LLMClient, LLMResponse, OpenAICompatibleClient, client_from_env
from corsia_agents.orchestrator import ActionStore, Budget, run_task
from corsia_agents.store import FhirStore, InMemoryFhirStore, version_ref
from corsia_agents.tools import BudgetExceeded, ToolGateway
from corsia_agents.verifier import verify

__all__ = [
    "ActionStore",
    "AuditLog",
    "Budget",
    "BudgetExceeded",
    "ContextLine",
    "ContextPack",
    "FakeLLMClient",
    "FhirStore",
    "InMemoryFhirStore",
    "LLMClient",
    "LLMResponse",
    "OpenAICompatibleClient",
    "ToolGateway",
    "build_context_pack",
    "client_from_env",
    "run_task",
    "verify",
    "version_ref",
]
