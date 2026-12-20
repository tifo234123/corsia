# Corsia build contracts (Phase 0 / Foundation slice)

Repo: `this repository` (its own git repo, branch `main`).
Design source of truth: `..\plan\01-architecture.md`, `..\plan\02-security-compliance.md`, `..\plan\04-data-integrations.md`.
UI reference (mock-up, behaviour and copy): `..\prototype\index.html`.

Python 3.12+, uv workspace (root `pyproject.toml`), pydantic v2, pytest. Each package uses a `src/` layout and hatchling.

**This machine's environment (important):** an application-control policy blocks the interpreter that `uv venv`/`uv run`/`uv sync` create, and the network needs system TLS certificates. So:
- The repo venv already exists: `.venv` (made with `python -m venv`). Use `.venv/Scripts/python.exe` for everything.
- Install packages with `uv pip install --system-certs --python .venv/Scripts/python.exe -e <path> [extra deps]` (editable, from the repo root). Do not run `uv sync`, `uv run` or `uv venv`.
- Tests: `.venv/Scripts/python.exe -m pytest <path>`. Lint: `.venv/Scripts/python.exe -m ruff check <path>`. Both must pass for your package.
- Declare every dependency in your package's `pyproject.toml` too, so the workspace stays correct for CI.
No real patient data anywhere. Synthetic data only, all names invented.

## Ownership (do not edit packages you do not own; report contract problems in your final reply instead)
| Path | Package / import | Owner |
|---|---|---|
| `packages/schemas` | `corsia_schemas` | lead (done; read it) |
| `services/score-engine` | `corsia_scores` | builder A |
| `agents/runtime` | `corsia_agents` | builder B |
| `services/bff`, `tests/fixtures/synthetic`, `infra/compose`, `README.md` | `corsia_bff` | builder C |

The three builders work at the same time. Code against the signatures below. If a dependency is not written yet, write your code and tests against the contract and run the cross-package tests at the end (poll the files; the others will finish).

## A. `corsia_scores` — deterministic clinical calculations (no LLM, ever)
`services/score-engine/pyproject.toml`: name `corsia-scores`, depends on `corsia-schemas`.

```python
class CalcRun(BaseModel):            # frozen
    name: str                        # "news2", "egfr_ckd_epi_2021", "kdigo_aki", "qsofa"
    version: str                     # semver of the calc implementation, e.g. "1.0.0"
    inputs: dict[str, Any]
    output: dict[str, Any]
    input_refs: list[SourceRef]      # where each input came from (may be empty for manual input)
    run_id: str                      # "calc:<name>:<sha256(name|version|canonical-json(inputs))[:16]>"
    def ref(self) -> SourceRef       # SourceRef(kind=CALC, ref=run_id, label="<name> <short result>")

def news2(*, resp_rate: int, spo2: int, spo2_scale: Literal[1, 2] = 1, on_oxygen: bool, sys_bp: int,
          heart_rate: int, consciousness: Literal["A", "C", "V", "P", "U"], temp_c: float,
          input_refs: Sequence[SourceRef] = ()) -> CalcRun
    # output: {"total": int, "components": {"resp_rate": int, "spo2": int, "air_or_oxygen": int,
    #          "sys_bp": int, "heart_rate": int, "consciousness": int, "temperature": int},
    #          "risk": "low" | "low-medium" | "medium" | "high", "red_score": bool}
    # RCP NEWS2 (2017) tables incl. SpO2 scale 2; red_score = any single parameter scoring 3;
    # risk: 0-4 low (low-medium if red_score), 5-6 medium, >=7 high. A temperature between two chart
    # rows takes the higher-risk row; scoring_integer(param, value, ...) turns a fractional reading of a
    # whole-number parameter into the neighbouring whole number in the higher-risk row (v1.1.0).
def egfr_ckd_epi_2021(*, creatinine_mg_dl: float, age: int, sex: Literal["female", "male"],
                      input_refs=()) -> CalcRun     # output {"egfr": float (1 dp), "unit": "mL/min/1.73m2"}
def kdigo_aki(*, baseline_creatinine_mg_dl: float, current_creatinine_mg_dl: float,
              rise_48h_mg_dl: float | None = None, urine_ml_kg_h: float | None = None,
              urine_hours: float | None = None, on_rrt: bool | None = None, input_refs=()) -> CalcRun
    # output {"stage": 0|1|2|3, "criteria": [str, ...], "ratio": float (truncated to 2 dp),
    #         "not_assessed": [str, ...]}  (v1.1.0; stage 0 with not_assessed is not "no AKI")
def creatinine_umol_l_to_mg_dl(umol_l: float) -> float   # divide by 88.4 (KDIGO 2012 factor)
def qsofa(*, resp_rate: int, sys_bp: int, altered_mentation: bool, input_refs=()) -> CalcRun
    # output {"score": int, "positive": bool}  (positive = score >= 2)
CALCS: dict[str, Callable[..., CalcRun]]   # registry by name
def run(name: str, **inputs) -> CalcRun    # dispatch through CALCS; unknown name -> KeyError
```
Validate inputs (physiological ranges, types) and raise `ValueError` with a clear message. Unit tests must cover every NEWS2 band edge, scale 2, CKD-EPI 2021 reference values, each KDIGO criterion, and that run_id is stable and input-order independent.

## B. `corsia_agents` — agent runtime
`agents/runtime/pyproject.toml`: name `corsia-agents`, depends on `corsia-schemas`, `corsia-scores`, `httpx`.

```python
# corsia_agents.store — FHIR R4 store (dev: in memory)
class FhirStore(Protocol):
    def get(self, ref: str) -> dict | None            # "Observation/abc" or "Observation/abc/_history/2"
    def search(self, resource_type: str, *, patient: str | None = None, code: str | None = None,
               since: datetime | None = None) -> list[dict]   # code = LOINC code; newest first
    def put(self, resource: dict) -> dict             # bumps meta.versionId, keeps history
class InMemoryFhirStore(FhirStore):
    @classmethod
    def from_bundles(cls, paths: Iterable[Path]) -> "InMemoryFhirStore"   # FHIR Bundle type "collection"
def version_ref(resource: dict) -> str               # "Observation/abc/_history/3"

# corsia_agents.audit — append-only, hash-chained
class AuditLog:
    def __init__(self, path: Path | None = None)      # JSONL file if path, else memory
    def append(self, *, actor: str, action: str, patient_key: str | None = None,
               detail: dict | None = None) -> AuditEvent  # hash = sha256(prev_hash + canonical json)
    def events(self, *, patient_key: str | None = None) -> list[AuditEvent]
    def verify(self) -> bool                          # False if any record was altered

# corsia_agents.policy — every check is explicit and tested
def can_read(p: Principal, patient_key: str) -> bool        # own care team; director: never patient level
def can_draft(p: Principal, patient_key: str) -> bool       # own care team only
def can_approve(p: Principal, action: ProposedAction) -> bool   # orders: doctor only; notes: doctor/nurse;
                                                            # messages: any clinical role; own care team only

# corsia_agents.tools — the only way an agent touches data; checks policy + audits every call
class ToolGateway:
    def __init__(self, store: FhirStore, principal: Principal, audit: AuditLog, agent: str)
    def fhir_search(self, resource_type, *, patient, code=None, since=None) -> list[dict]
    def fhir_get(self, ref: str) -> dict | None
    def calc(self, name: str, **inputs) -> CalcRun
    def draft(self, action: ProposedAction) -> ProposedAction   # stored as PROPOSED; never executed
    # raises PermissionError when policy denies; the denial is audited too

# corsia_agents.context — citation-tagged context for one patient and intent
class ContextLine(BaseModel): section: str; text: str; refs: list[SourceRef]
class ContextPack(BaseModel): patient_key: str; intent: str; lines: list[ContextLine]
    def render(self) -> str      # each line ends with ⟦ref⟧ tags, sections HEADER/PROBLEMS/MEDS/VITALS/LABS/GAPS
def build_context_pack(gw: ToolGateway, patient_key: str, intent: str) -> ContextPack

# corsia_agents.llm — model access (MedGemma 2 served by vLLM, OpenAI-compatible API)
class LLMResponse(BaseModel): text: str; usage: Usage
class LLMClient(Protocol):
    def complete(self, messages: list[dict], *, json_schema: dict | None = None,
                 temperature: float = 0.0) -> LLMResponse
class OpenAICompatibleClient(LLMClient): __init__(base_url: str, model: str, api_key: str = "none", timeout=30)
class FakeLLMClient(LLMClient): __init__(responder: Callable[[list[dict]], str])   # deterministic dev/tests
def client_from_env() -> LLMClient    # CORSIA_LLM_BASE_URL + CORSIA_LLM_MODEL, else a FakeLLMClient
                                      # that answers from the context pack (clearly labelled "dev model")

# corsia_agents.verifier — plan §3.6 steps 1–3 (+ optional judge hook)
def verify(result: AgentResult, gw: ToolGateway) -> Verdict
    # 1 schema/citations present  2 every citation resolves and is visible to the principal
    # 3 numbers in fact/calculation claims appear in the cited source (value match with unit tolerance),
    #   calculation claims equal the calc output.  PARTIAL strikes unsupported claims; FAIL if none survive.

# corsia_agents.agents — first two domain agents + registry
class Agent(Protocol):
    name: str; version: str
    def run(self, task: AgentTask, gw: ToolGateway, llm: LLMClient) -> AgentResult
AGENTS: dict[str, Agent]     # at least "sepsis_sentinel", "results_reader", "copilot"
# sepsis_sentinel: reads latest vitals, computes NEWS2 + qSOFA via gw.calc (rules decide), and when
#   NEWS2 >= 5 or red_score, asks the LLM only to write the explanation; proposes a MESSAGE to the doctor
#   and, if NEWS2 >= 7, a draft sepsis-review ORDER set. Never decides the threshold with the model.
# results_reader: newest lab results vs the patient's own baseline (computes eGFR/KDIGO via calc),
#   claims with citations, proposes TASK/MESSAGE actions.
# copilot: answers a question (task.inputs["question"]) from the context pack, JSON claims with refs.

# corsia_agents.orchestrator
def run_task(task: AgentTask, *, store: FhirStore, audit: AuditLog, llm: LLMClient) -> tuple[AgentResult, Verdict]
    # builds the gateway for task.principal, runs the agent with budgets (max tool calls, wall time),
    # verifies, audits start/end/verdict, returns both. Exceptions -> status "error", audited.
class ActionStore:                    # the approval gate
    def add(self, a: ProposedAction) -> None
    def list(self, *, principal: Principal, state: ActionState | None = None) -> list[ProposedAction]
    def approve(self, action_id: UUID, *, principal: Principal, pin_ok: bool, audit: AuditLog) -> ProposedAction
    def reject(self, action_id: UUID, *, principal: Principal, reason: str, audit: AuditLog) -> ProposedAction
    # approve requires can_approve and pin_ok when requires_pin; agents can never call approve
    # Human decision rights (risk floors, evidence review, edit-before-approve, batch limits, reasons,
    # disagreement, fail-safe outputs): docs/safety/human-decisions.md and corsia_agents.safety.
```

## C. `corsia_bff` + synthetic data + compose
- `tests/fixtures/synthetic/*.json`: FHIR R4 Bundles (type collection) for the mock-up's ward: at least Maria Rossi (Bed 7, full 24 h vitals so NEWS2 is computed, labs incl. creatinine baseline 1.0 → 2.4, lactate 1.4 → 4.1 → 2.3, CRP, potassium 4.9, allergy, meds, conditions), Giorgio Bianchi (Bed 12, other team, potassium 4.6 → 5.6), Paolo Ricci (Bed 4), A. Conti (Bed 3), S. Greco (Bed 15). Patient.id = patient key (e.g. "rossi-maria"). Observations use LOINC codes, UCUM units, `effectiveDateTime` on 2026-12-10/11, `subject.reference = "Patient/<key>"`, `meta.versionId`. Location/Encounter for bed. A small `tests/fixtures/synthetic/README.md` lists every code used.
- `services/bff` FastAPI app `corsia_bff.app:app`:
  - dev auth: header `X-Corsia-User` ∈ {`dr.ferri`, `rn.esposito`, `pharm.colombo`, `dir.vitale`} → Principal (care team = beds 1–8 + 15 for Ferri/Esposito; pharmacist reads all, approves none; director has no patient-level access). 401 without it. Keycloak/OIDC hook left as a clear TODO with interface.
  - `GET /api/me`, `GET /api/patients`, `GET /api/patients/{key}`, `GET /api/patients/{key}/observations?code=`,
    `GET /api/patients/{key}/scores/news2` (series computed with corsia_scores from the stored vitals),
    `POST /api/patients/{key}/copilot {"question"}` → orchestrator `copilot` → `{result, verdict}`,
    `GET /api/agents`, `POST /api/agents/{name}/run {"patient_key"}`,
    `GET /api/actions?state=`, `POST /api/actions/{id}/approve {"pin"}`, `POST /api/actions/{id}/reject {"reason"}`,
    `GET /api/audit?patient=` (+ `chain_ok`), `GET /api/events` (SSE: action.proposed, action.decided, agent.run).
  - Dev PIN check per user (configurable, never logged). Every endpoint goes through corsia_agents.policy; 403 on denial.
  - Tests with FastAPI TestClient covering auth, every policy edge (other team read-only, director no patient data, pharmacist cannot approve orders), copilot verify path, approve/reject + audit chain.
- `infra/compose/docker-compose.yml`: postgres 16 (+timescale image ok), HAPI FHIR, Keycloak (dev realm placeholder), bff, and a `vllm` service under profile `gpu` serving MedGemma 2 with an OpenAI-compatible API (env-configurable model id; note in comments that weights are gated and must be accepted on Hugging Face). Nothing in compose may be required for `uv run pytest`.
- Root `README.md`: what this is, quick start (uv sync, pytest, `uv run uvicorn corsia_bff.app:app --reload`, curl examples), and the safety rules.
