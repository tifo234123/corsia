# infra/compose: local dev stack

Synthetic data only. Not hardened: no TLS, dev header auth on, passwords in a local `.env`.
The test suite needs none of this; `pytest` runs entirely in memory.

| Service | Image | Port (127.0.0.1) | Purpose |
|---|---|---|---|
| `postgres` | `timescale/timescaledb:*-pg16` | 5432 | Platform DB (`corsia`, Timescale), plus `hapi` and `keycloak` databases |
| `hapi` | `hapiproject/hapi` | 8080 | HAPI FHIR R4 server (`/fhir`), the canonical clinical store |
| `keycloak` | `quay.io/keycloak/keycloak` | 8081 | OIDC. Imports the dev realm placeholder `keycloak/corsia-realm.json` |
| `bff` | built from `services/bff/Dockerfile` | 8000 | Corsia API (`corsia_bff.app:app`), in-memory store, empty unless `CORSIA_DATA_DIR` is set (`/fixtures` = the synthetic test ward) |
| `vllm` | `vllm/vllm-openai` | 8001 | MedGemma 2 behind an OpenAI-compatible API. Profile `gpu` only |

```
cp infra/compose/.env.example infra/compose/.env     # edit the passwords
docker compose -f infra/compose/docker-compose.yml up -d --build
curl -H "X-Corsia-User: dr.ferri" http://127.0.0.1:8000/api/me

# with an NVIDIA GPU, after accepting the MedGemma terms on Hugging Face and setting HF_TOKEN:
#   set CORSIA_LLM_BASE_URL=http://vllm:8000/v1 in .env, then
docker compose -f infra/compose/docker-compose.yml --profile gpu up -d
```

Notes
- **MedGemma weights are gated.** Accept the terms on the model page with the Hugging Face account behind
  `HF_TOKEN`. `MEDGEMMA_MODEL` in `.env.example` is a placeholder: set the exact MedGemma 2 checkpoint and
  pin its revision. vLLM runs with request logging off because prompts contain patient data.
- Without the `gpu` profile the BFF uses the built-in dev model (`corsia_agents.llm.client_from_env`), which
  answers from the context pack and labels itself "dev model".
- The realm file has users and roles only, no credentials. Set passwords in the Keycloak admin console
  (http://127.0.0.1:8081). The BFF still uses dev header auth (`CORSIA_AUTH_MODE=dev`); the OIDC path is a
  stub (`corsia_bff.auth.OidcAuthenticator`) to be finished against this realm.
- HAPI starts empty. Loading `tests/fixtures/synthetic/*.json` into it (as transaction bundles) and a HAPI-backed
  `FhirStore` are next steps; the BFF reads the bundles directly for now.
- `postgres/init.sql` runs only on an empty volume. `docker compose down -v` resets everything.
