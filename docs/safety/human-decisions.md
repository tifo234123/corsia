# Human decision rights in Corsia

Corsia's AI reads the chart, runs deterministic calculators, drafts and flags. People decide. This
document says what the AI may do on its own, what always needs a person, and what it must never do. It
also covers how a clinician disagrees with or overrides the AI, and what happens when parts of the system
fail. Each rule names the code that enforces it, so it can be checked and tested.

> **Not for clinical use.** Corsia is a prototype running on synthetic data. Before any use with real
> patients it needs clinical validation by qualified clinicians: local validation of every alert and
> agent against adjudicated cases, usability testing with ward staff, and sign-off of every threshold by
> the hospital's alert governance committee. It also has to go through the regulatory process: an EU MDR
> conformity assessment for the functions that qualify as medical device software (Rule 11, likely class
> IIa or higher), the EU AI Act obligations for high-risk AI systems (Art. 9-15 including human oversight
> under Art. 14, and Art. 26 for the hospital as deployer), a GDPR DPIA, and the hospital's own clinical
> governance approval. Nothing in this repository replaces any of that.

## 1. Decision-rights matrix

| Activity | AI alone | Needs a person | AI must never | Enforced in |
|---|---|---|---|---|
| Read the chart for the user it acts for, one patient per run | yes, within the user's own rights | | read more than its user can, or another patient | `ToolGateway` (policy check + patient pin + audit on every call), `policy.can_read` |
| Compute scores (NEWS2, qSOFA, eGFR, KDIGO) | yes, only through the deterministic score engine | | do clinical arithmetic itself | `gw.calc`; verifier checks calculation claims against the calc output |
| Raise a rule-based flag (NEWS2 ≥ 5 or a red score; lab rule limits; AKI stage) | yes, by fixed rules | | decide or change a threshold, or let the model decide it | `sepsis_sentinel`, `results_reader` rule constants; changing them is a governed release |
| Explain a flag or summarise results in words | yes, as a draft, checked before it is shown | | play down a flag, state numbers that aren't in the findings, imply an action was taken, word a definitive diagnosis, advise doses | `guarded_explanation`, `safety.unsafe_wording`, verifier summary check |
| Answer a clinician's question (copilot) | yes, as a draft; uncited or unsupported claims are struck | | show an answer it could not check | verifier; `shown_result` |
| Draft an order, note, message, task or result filing | yes, as a `PROPOSED` draft through the gateway | | send, file, order, page or execute anything | `ToolGateway.draft`; the orchestrator queues only gateway drafts |
| Approve a draft (order, note filing, message, task; later also discharge and coding submission) | | always one identified person with the right role in the care team, with a fresh PIN | approve, even through a service account or from inside agent code | `ActionStore._denial`, `policy.can_approve`, `policy.is_service_account` |
| Approve a high-risk draft | | the person opens the evidence first, and reviews it on its own (no batch) | | `evidence_ack_from_risk`, `batch_approve_max_risk` |
| Edit a draft | | the approver, before approving; the AI's original is kept | | `ActionStore.approve(edited_payload=...)` |
| Reject or dismiss a draft or alert message | | a person, with a reason (and a PIN for high risk) | dismiss, expire, downgrade or hide an alert | `ActionStore.reject`; no code path lets an agent reject or remove a queued draft |
| Disagree with an AI claim, summary or action | | any clinician who can read the patient | | `DisagreementStore.record`, `/api/runs/{id}/disagree`, `/api/actions/{id}/disagree` |
| Set SpO2 scale 2 for NEWS2 | | a clinician, recorded on the chart's SpO2 observation | apply it on its own or from a request parameter (off by default) | `allow_request_spo2_scale_override` |
| Switch an agent off | | operations / clinical safety officer | | `CORSIA_DISABLED_AGENTS` kill switch |

There is no code path that executes an approved action: `APPROVED` is the end of the line in this slice.
Writing to the EHR, sending messages or placing orders will need its own executor, which will run only
after an approval and will have its own review.

## 2. The approval gate

`corsia_agents.orchestrator.ActionStore` is the only place a draft changes state.

- **States.** `proposed → approved` or `proposed → rejected`, once, by a person. A decided draft cannot
  be decided again (409). Agents can only create `proposed` drafts; the gateway and the orchestrator
  reset any state an agent tries to set.
- **Only gateway drafts.** The orchestrator queues an action only if it was drafted through the run's
  `ToolGateway` (policy-checked, pinned to the patient, audited) and was not changed afterwards.
  Anything else is dropped and the drop is audited (`action.dropped`).
- **Risk floors.** An agent can raise a draft's risk, never lower it below the floor for its kind
  (order: high; message, note, result filing: medium; task: low). Step-up, evidence and batch rules use
  this effective risk, and an agent's `requires_pin=False` is ignored.
- **Who may approve.** Orders: doctors. Notes, tasks, result filings: doctors or nurses. Messages: any
  clinical role. Always in the patient's care team, never the director, never an `agent:`, `svc:`,
  `service:`, `system:` or `bot:` account, and never while agent code is running.
- **Step-up.** Every approval needs a fresh PIN by default (constant-time check, lockout after 5 failures,
  never logged). Dismissing a high-risk draft needs the PIN too.
- **High risk.** The approver must confirm they opened the evidence (`evidence_viewed`), and the draft is
  approved on its own. `/api/actions/approve-batch` accepts low-risk drafts only, and if any draft in
  the request is above that it refuses the whole request and changes nothing.
- **Editing.** The approver may change the payload before approving. The AI's version is kept in
  `original_payload`, the editor in `edited_by`, and the audit event records which fields changed, from
  what, to what.
- **Rejecting.** A reason is always required. It is stored on the action (`decision_reason`) so the next
  reader sees why.
- **Withheld actions.** If a run errors or fails verification, its drafts are not queued, and the API says
  how many were held back and why ("nothing was dismissed: assess the patient directly"). Each one is
  audited (`action.withheld`).

## 3. Disagreement and override

- **Override.** To override an AI suggestion, reject it with a reason, or approve an edited version. To
  stop an alert message, reject it with a reason. The deterministic NEWS2 flag on the patient (section 4)
  stays visible whatever happens to the message.
- **"I disagree."** Any clinician who can read the patient, read-only staff such as the ward pharmacist
  included, can record disagreement with an AI claim (`claim_index`), an AI summary, or a proposed action
  in any state (for example one a colleague already approved). The record keeps the AI text it refers
  to, the agent and bundle version, the person, their role and their reason. It is audited
  (`ai.disagreement.recorded`), published live to readers of that patient, returned with every later AI
  run for the patient (`prior_disagreements`) and with the action in the inbox (`disagreements`).
  Recording disagreement changes nothing in the chart or the original output, and decides nothing.
- **Never penalised.** Rejections, overrides and disagreements are not counted against the clinician.
  No metric in the code ranks people by how often they decline AI suggestions. They feed the monthly AI
  quality review and the evaluation sets (plan/01 §5, plan/02 §6). Alert override rates are monitored
  per alert type, not per person.

## 4. What every AI output carries

Every `AgentResult` and every BFF response built from one includes:

- `review_status: "ai_draft_needs_human_review"` and `ai_notice` ("AI draft for review by a clinician…");
- `bundle_version`: the agent version plus a hash of its prompts and rules;
- citations on every claim (uncited claims are struck) and the resolved sources;
- `confidence` per claim, and `status` / `ai_status` showing abstention, insufficient data, failure or
  unverifiable output explicitly;
- `model_status`: `used`, `not_used` (rules only), `unavailable` (down, slow or over budget), or
  `output_rejected` (failed a safety check), plus plain-language `notices`;
- `summary_source` (`rules` or `model`) and `summary_withheld`;
- the earlier disagreements for the patient.

Actions in the inbox carry `ai_drafted`, `review_status` (`awaiting_human_decision`, `approved_by_person`,
`rejected_by_person`), who proposed them and how that run verified, whether evidence review, a PIN to
dismiss, or individual review is required, and any disagreements.

## 5. What the verifier strikes

Before anything is shown, `corsia_agents.verifier.verify` checks every claim:

1. it matches the claim schema, and cites at least one source (any claim kind);
2. every citation resolves through the gateway, is visible to the user, belongs to this patient and is
   the current version;
3. every number in the claim is in a cited source (for every kind of claim, not only facts), and a
   calculation claim agrees with the calc output;
4. interpretations and recommendations do not say the AI ordered, sent or confirmed anything, do not
   word a definitive diagnosis, and recommendations do not give doses.

A model-written summary is withheld when it uses unsafe wording, states a number that no verified claim
or source supports, or (by default) when any of the run's claims was struck. When it is withheld, the
same text is also removed from any drafted message body. A broken verifier fails closed: the run is
treated as FAIL.

## 6. Failure modes and fallbacks

| Failure | What the user sees | What keeps working |
|---|---|---|
| Model down | `model_status: unavailable` with a notice; sentinel and results reader show the rule-based text; copilot says the assistant is unavailable and that nothing was checked | NEWS2 series and alert flag, rule-based alerts and their drafted messages/orders, lab flags, AKI staging |
| Model slow | the model call is abandoned at the run's time budget (20 s by default) and the rule-based text is used | the alert is drafted on time; drafting is never blocked by the time budget |
| Run finishes after its budget | result kept, with a notice; audited `agent.run.over_budget` | everything the run found |
| Tool budget exceeded, agent crash | `ai_status: failed`: "nothing was checked. This is not a normal result" | deterministic NEWS2 on the patient list |
| Verifier fails, or no claim survives | `ai_status: unverified`: "could not be checked against the chart… not a normal result"; drafts held back and counted | the same |
| Agent switched off (kill switch) | HTTP 503 with `ai_status: disabled`, audited | deterministic scores and the NEWS2 alert flag |
| Vitals old or taken far apart | sentinel: `insufficient_data` "not a current assessment, record a full set" (never "no escalation"); patient list: `news2.status: stale` and `age_hours` | an alert still fires from old data, with a note |
| No complete vital-sign set | `news2.status: not_computable` (never an empty "normal") | |
| A newer set is incomplete | `newer_incomplete_set: true`: the score shown is not from the newest observations | |
| No creatinine or baseline | results reader: "AKI could not be assessed", never "no AKI" | other lab flags |
| A lab without a rule or a lab flag | listed in missing data as "not assessed" | |
| Context truncated (many lab tests) | the model is told which tests were left out | |
| Patient's ward cannot be resolved | visible to the care team only (fails closed) | |

The NEWS2 alert flag on the patient views (`news2.alert`) uses the same threshold constants as the
sentinel and involves no model, so it shows whether or not any agent ran, succeeded or is enabled.
`dismissable_by_ai` is always false.

## 7. Audit

Every patient read (chart, observations, scores, inbox, disagreement list, audit view, event-stream
subscription), every agent tool call, every model call (prompt and output hashes), every verdict, every
proposed, withheld or dropped draft and every human decision (approve with the edit diff, reject with its
reason, PIN failures and lockouts, batch refusals, disagreements) goes into the append-only, hash-chained
audit log. Run inputs are recorded with free text hashed, and each run's output is fingerprinted
(`result_sha256`).

## 8. Settings that are clinical-governance decisions

These are settings, not bugs. Each defaults to the safer choice, and changing one is a governed
configuration release (`corsia_agents.safety.SafetyConfig`; BFF environment `CORSIA_SAFETY_<FIELD>`).

| Setting | Default | Question for the hospital |
|---|---|---|
| `min_risk_by_kind` | order high; message/note/result filing medium; task low | Are these floors right for every order type and ward? |
| `pin_from_risk` | low (every approval needs a PIN) | May low-risk tasks be approved without a PIN? |
| `reject_pin_from_risk` | high | Should dismissing a high-risk alert need a PIN, or is a reason enough? |
| `evidence_ack_from_risk` | high | Should viewing the evidence be required for medium risk too? |
| `batch_approve_max_risk` | low | Allow batch approval at all? (`none` switches it off) |
| `allow_edit_before_approve` | true | Which fields of which drafts may be edited (per-field acceptance, plan/02 §3)? |
| `require_citations_for_all_claims` | true | |
| `withhold_model_summary_when_claims_struck` | true | |
| `allow_request_spo2_scale_override` | false | Who may set SpO2 scale 2, and where is it documented? |
| `max_vitals_age_hours` | 12 | Ward observation-frequency policy (RCP: at least 12-hourly) |
| `max_vitals_spread_hours` | 2 | How far apart may readings in one NEWS2 set be? |
| `CORSIA_UNRESOLVED_WARD_READ` | false | |
| `CORSIA_DISABLED_AGENTS` | none | Who may operate the kill switch, and how fast (plan: < 1 min)? |
| `CORSIA_CLINICAL_NOW` | unset (real clock) | Demo only, for dated synthetic data. Refused in production. |

Also open: alert thresholds (NEWS2 5 / 7, lab limits), the KDIGO baseline window (the results reader
uses the lowest earlier creatinine of any age), and break-glass (not built yet: there is no way to read
outside the care-team/ward rules, so there is nothing to bypass; when it is built it needs a reason, a
step-up, a time limit, notification and review, as in plan/02 §3).
