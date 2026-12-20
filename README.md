# Corsia

**A hospital AI workspace where the AI does the reading and people make the decisions.**

Corsia gives doctors, nurses, pharmacists and ward managers one calm place for everything that needs attention. AI agents read new results and notes, compute early-warning scores with plain rules, draft summaries and orders with a source for every number, and then stop. A person approves, edits or rejects every step, and the audit log records who decided what.

> [!WARNING]
> **Not for clinical use.** Corsia is an open prototype. It is not a medical device and has had no clinical validation, MDR / EU AI Act conformity assessment or DPIA. Do not use it to make decisions about real patients.

<p align="center">
  <img src="docs/screenshots/dark-summary.png" alt="Corsia summary screen in dark mode" width="49%">
  <img src="docs/screenshots/light-patient.png" alt="Corsia patient screen in light mode" width="49%">
</p>

<sub>The screenshots use an invented demo ward ("Maria Rossi, Bed 7" and colleagues). These people do not exist. The app itself ships with no patient data.</sub>

## Screens

| | |
| --- | --- |
| ![Agents hub](docs/screenshots/dark-agents.png) | ![Agent at work](docs/screenshots/light-agent-at-work.png) |
| **Agents.** Each agent says what it reads, what it may draft and who signs. Each one has its own kill switch. | **Agent at work.** Every step is visible live. The agent stops at the approval gate. |
| ![Results reader](docs/screenshots/light-results-reader.png) | ![Review draft orders](docs/screenshots/dark-dialog-orders.png) |
| **Results reader.** New results are ranked by how much they matter, with the reason and source. | **Review drafts.** High-risk items need the evidence opened, one-by-one approval and a PIN. |
| ![Vitals](docs/screenshots/dark-vitals.png) | ![Messages](docs/screenshots/light-messages.png) |
| **Vitals and scores.** NEWS2, CKD-EPI 2021, KDIGO AKI and qSOFA come from deterministic code, not the model. | **Messages.** The team chat, with an AI copilot that cites the chart or says it doesn't know. |

Every screen comes in heavy frosted glass, in light and dark mode. It follows the system setting, and you can switch it under Account → Appearance.

## Try it

### 1. The app (no install)

Open `apps/web/index.html` in a browser.

To use the AI chat, open **Account → Settings → AI provider**:

1. Pick your provider.
2. Paste your API key.
3. Click **Check & load models**, choose a model and click **Save**.

The key stays in your browser and is sent only to the provider you picked. Remove it any time with **Remove key**.

| Provider | Base URL (filled in for you) | Get a key |
| --- | --- | --- |
| OpenAI | `https://api.openai.com/v1` | [platform.openai.com](https://platform.openai.com/api-keys) |
| Anthropic | `https://api.anthropic.com/v1` | [console.anthropic.com](https://console.anthropic.com/) |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai` | [aistudio.google.com](https://aistudio.google.com/apikey) |
| Mistral | `https://api.mistral.ai/v1` | [console.mistral.ai](https://console.mistral.ai/) |
| Groq | `https://api.groq.com/openai/v1` | [console.groq.com](https://console.groq.com/keys) |
| OpenRouter | `https://openrouter.ai/api/v1` | [openrouter.ai](https://openrouter.ai/keys) |
| xAI | `https://api.x.ai/v1` | [console.x.ai](https://console.x.ai/) |
| DeepSeek | `https://api.deepseek.com/v1` | [platform.deepseek.com](https://platform.deepseek.com/) |
| NVIDIA NIM | `https://integrate.api.nvidia.com/v1` | [build.nvidia.com](https://build.nvidia.com/) |
| Ollama (your computer) | `http://localhost:11434/v1` | No key. Start Ollama with `OLLAMA_ORIGINS=*` |
| LM Studio | `http://localhost:1234/v1` | No key |
| Custom | Any OpenAI-compatible server, for example vLLM serving MedGemma | Depends on the server |

No patient record is connected yet, so the chat cannot see patient data and will not invent any.

### 2. The backend (Python 3.12)

```sh
python -m venv .venv
.venv/Scripts/pip install -e packages/schemas -e services/score-engine -e agents/runtime -e services/bff pytest ruff   # Windows
# .venv/bin/pip ... on macOS / Linux
.venv/Scripts/python -m pytest          # the full test suite
.venv/Scripts/python -m uvicorn corsia_bff.app:app --reload
```

To pick the backend's model, set three environment variables. Any OpenAI-compatible provider from the table above works:

```sh
CORSIA_LLM_BASE_URL=https://api.openai.com/v1
CORSIA_LLM_MODEL=<model id>
CORSIA_LLM_API_KEY=<your key>
```

With these left empty, the backend uses a built-in rule-based dev model and needs no key. For the full local stack (Postgres, HAPI FHIR, Keycloak, and MedGemma on vLLM with a GPU), copy `infra/compose/.env.example` to `infra/compose/.env`, fill it in and run `docker compose up`. See [infra/compose/README.md](infra/compose/README.md). `.env` is git-ignored, so never commit keys.

The API starts with **no patient data**. The tests use an invented ward in `tests/fixtures/synthetic`. To try it locally, set `CORSIA_DATA_DIR` to that folder.

## How decisions stay human

- **Scores are code, not AI.** NEWS2 (RCP 2017), CKD-EPI 2021, KDIGO 2012 AKI and qSOFA are deterministic and unit-tested at every band boundary.
- **Every claim needs a source.** A verifier removes AI sentences and numbers that the record does not support.
- **An approval gate.** Agents only *propose*. Approve and reject are human actions, and a reject needs a reason. Orders are always high risk. High-risk items need the evidence opened, individual approval and a PIN. Batch approval is for low-risk items only.
- **Disagreement is kept.** "I disagree, here's why" is saved next to the AI output and shown to the next reader.
- **Failing safe.** Stale vitals and missing inputs are disclosed, never shown as reassuring. If the model is slow or down, the rule-based alerts still fire. Each agent has a kill switch.
- **Hash-chained audit log** of every read, draft and decision.

Full rules: [docs/safety/human-decisions.md](docs/safety/human-decisions.md).

## Repository

| Path | What it is |
| --- | --- |
| `apps/web` | The app: a single-file glass UI (vanilla JS), with AI provider settings |
| `services/bff` | FastAPI backend: patients, agents, approvals, audit, server-sent events |
| `agents/runtime` | Agent runtime: tools, verifier, approval gate, audit chain, model client |
| `services/score-engine` | NEWS2, CKD-EPI 2021, KDIGO AKI, qSOFA |
| `packages/schemas` | Shared pydantic models (FHIR R4, LOINC, UCUM, SNOMED, ATC) |
| `infra/compose` | Local stack: Postgres, HAPI FHIR, Keycloak, vLLM |
| `tests/fixtures` | Invented test ward, used by the tests only |
| `docs` | Architecture, safety rules, product strategy |

## Status

This is an early prototype. Working now: the score engine, agent runtime, backend API, approval and audit flow, and the app UI with a real AI chat. Not built yet: reading from a live FHIR server, writing back to hospital systems, SSO, and clinical validation.

Contributions are welcome through pull requests. Please keep all test data synthetic.
