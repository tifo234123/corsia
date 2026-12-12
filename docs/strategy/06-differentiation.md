# 06 — Differentiation: what makes Corsia new (v0.2, 12 Dec 2026)

> Where this comes from: five Opus research agents in parallel (hospital workflow and voice; agents and verification; federated/edge/simulation; forecasting, flow and safety nets; operations, admin and patient pain points). They used only sources they could open. Three more agents (competitors, regulation moat, nursing and pharmacy pain points) were cut off by a network block, so those gaps are listed in §7. The numbers are as the sources report them; check the full papers before quoting them outside the team.

## 1. The thesis in one line

**Corsia is the AI layer that closes loops nobody owns: it runs in the background, proves every word it writes, catches what got left out, and gets better per hospital without leaving the building.**

Most clinical AI today is a chat box or a scribe that waits for a clinician to ask. The evidence points somewhere else:

- **Omissions, not inventions, are the main error.** This holds for AI scribes, plain-language rewriting and medication reconciliation alike (UCLA scribe RCT; Zaretsky, JAMA Netw Open 2024: 52% of errors were omissions; arXiv 2604.21076).
- **Clinicians given a chat assistant didn't diagnose better** (Goh, JAMA Netw Open 2024: 76% vs 74%), but **background safety nets that act on their own did help**. Penda Health's AI second reader cut diagnostic errors 16% across 39,849 visits. The VA's "abnormal test not followed up" trigger has a PPV of 52%. Northwestern's radiology follow-up loop closed more than 2,400 follow-ups.
- **What worked in deterioration care was the workflow around the model**, not the model itself. Kaiser AAM had a remote nurse team and an adjusted 30-day mortality RR of 0.84. TREWS required provider confirmation and cut mortality 18.7% relative. The vendor sepsis model, used as shipped, had AUROC 0.63 and missed 67% of cases.
- **Automation bias is real.** A systematically wrong model cut clinician accuracy by about 11 points, and explanations didn't fix it (Jabbour, JAMA 2023). With wrong suggestions, mammography accuracy fell from 80% to 20% (Dratsch, Radiology 2023).

So the product rules are: **background first, verify instead of suggest, look for omissions, and own the workflow after the alert.**

## 2. Ten signature capabilities (the "exclusive" part)

Each capability follows the house rules: deterministic backbone, cited claims, the AI never sees more than the user, humans commit.

| # | Capability | What it does | Why it's new / defensible | Evidence | Regulatory read |
|---|---|---|---|---|---|
| S1 | **Loop Closer** | Reads every radiology, pathology, lab and discharge text for recommendations ("CT in 3 months", "repeat potassium", "refer to haematology"), then checks the order or appointment exists. Unclosed loops go to the owner's inbox with the draft order attached | Runs in the background with clear process metrics (loops closed, days to follow-up). Nobody in Italy sells it | VA e-triggers (PPV 52.4%); Northwestern (PPV 90% lung); 30% of significant nodules not followed (PubMed 39803962) | Process support, not diagnosis: low class |
| S2 | **Omission Guard** | A verifier step on every draft (note, discharge letter, handover, med list) that compares the output with its sources and flags anything not carried over, such as an active drug, an abnormal result or a pending test | Turns the field's #1 failure mode into a feature: no scribe or chat tool shows what it *left out* | Omission is the dominant error in scribes, rewriting and reconciliation | Part of the safety backbone |
| S3 | **Outside-document medication reconciliation** | Scanned letters, discharge summaries and handwritten lists → Docling / PaddleOCR-VL → MedGemma structures them → cross-checked with FSE 2.0 and e-prescriptions → pharmacist approves a diff | The best wedge: 27–54% of admissions have a medication-history error, and FSE 2.0 now holds structured data | Open 70B model F1 0.996 on synthetic patients; ≤8B models plateau at 7–10 meds, so route by med count | Decision support (IIa likely); pharmacist in the loop |
| S4 | **Guidelines compiled, not prompted** | MedGemma drafts guideline logic offline as CQL / FHIR PlanDefinition. A clinician validates it against vignette test suites, and it then runs deterministically at the bedside | Fits MDR and the AI Act: what runs is code you can audit, not a prompt | NICE guidelines → executable models F1 82.5%, misses mostly omissions (arXiv 2608.30022); HL7 CPG-on-FHIR; WHO SMART | Rules are versioned and tested like code |
| S5 | **Calibrated "I don't know"** | Uncertainty from self-consistency and semantic entropy, calibrated with conformal prediction on *this hospital's* data and recalibrated per drift window. The UI says "not enough to say" instead of guessing | Self-rated LLM confidence is overconfident; per-site conformal calibration runs cheaply on 4–27B models | Farquhar, Nature 2024; MedAbstain (EACL 2026): conformal prediction was the most robust | Feeds the clinical evaluation file |
| S6 | **Night Shift Reconciler** | Overnight: checks notes against structured data (a "no allergies" note when an allergy is recorded, a dose in the note different from the order, copied text that is no longer true) and flags items for the morning round | 50% of note text is copied and 1 in 5 patients find an error in their notes. No Italian benchmark exists, so we build one, and that becomes a moat | MEDEC, EHRCon, EHR-Inspector benchmarks; Penn copy-paste study | Flags for review, never edits |
| S7 | **Deterioration with a response loop** | Locally trained early warning (vitals, labs, NEWS2) that alerts a named responder, who must confirm or dismiss within a set time. MedGemma drafts the SBAR (situation, background, assessment, recommendation). Ships with a silent-mode validation report | Sells the workflow that worked (Kaiser, TREWS), not just a score | AAM RR 0.84; TREWS −18.7% relative; CHARTWatch | IIb; prospective study needed (R3) |
| S8 | **Italy transition copilots** | (a) **ICD-10-IM / CIPI coding copilot**: the switch is mandatory on 1 Jan 2027, so dual-code during the trial year. (b) **SDO pre-auditor** that checks each region's control rules before submission. (c) **Dimissioni difficili screener**: flags frailty and social risk on day 1 and pre-fills COT/ADI referral packs | A market-wide forcing event with a deadline; US vendors such as CodaMetrix, Fathom and Qventus aren't in Italy | Regional audits change ~20% of audited SDOs (Piemonte, Emilia-Romagna); 15% of general medicine beds are blocked by difficult discharges | Administrative: outside MDR |
| S9 | **Ward Flow Twin** | Discharge-in-24/48h predictions + a SimPy ward simulation + an ED boarding forecast + a deterioration watchlist for patients boarding in the ED, with bed-manager questions in plain language ("which medicine bed frees up by 14:00?") | Italian boarding is extreme: in 62% of EDs someone waited >24h. Each extra 4h of boarding → +8.4% odds of 30-day death (England) | Bertsimas: −0.67 days length of stay; UCLH bed forecasts | Planning support: outside MDR |
| S10 | **Learns the hospital, keeps it inside** | Workflow memory built from audit logs and approved runs (Agent Workflow Memory pattern): the agent *proposes* the hospital's own routine and a person runs it. Per-hospital LoRA adapters, with optional federated learning across hospitals under a pre-agreed change plan | Gets better per site without sending data out. The change plan follows MDCG 2025-6, the EU equivalent of an FDA PCCP | AWM (ICML 2025); Fed-MedLoRA; FDA PCCP guidance (Dec 2024) | Adapters versioned in the agent bundle |

## 3. Supporting capabilities (strong, less unique)

- **Italian clinical voice**: a Whisper-class model fine-tuned on Italian clinical audio. Google's MedASR is English-only and we found no Italian clinical ASR benchmark, so the data becomes the moat. For nurses, extract into flowsheet *fields*, not prose. Pitch burnout relief (trials show −0.44 on a 5-point exhaustion scale) rather than minutes saved, which are modest.
- **Plain-language discharge explainer in Italian, with teach-back.** 58% of Italians have limited health literacy, and only 42–60% of patients can name their own diagnosis. For migrant languages, AI translation carries a human interpreter and a back-translation check, because error rates are high in low-resource languages (Somali 92% vs 13% for professionals). SeamlessM4T is non-commercial, so we use an ASR → LLM → TTS cascade instead.
- **Downtime mode**: a 4B model on ward tablets (8-bit, or a validated 4-bit build) with a read-only cache of the last snapshot, for ransomware or network loss. Re-run safety benchmarks on the exact quantized build, because 4-bit can lose safety refusals even when accuracy holds.
- **Quality and risk radar**: finds adverse events in notes (incident reporting systems catch only 14% of harm), drafts SIMES forms and root-cause analyses, and recomputes PNE indicators internally every month.
- **Alarm burden dashboard**: *measures* alarms per bed, the share that weren't actionable, and the worst offenders, then suggests threshold changes for nurses to approve. It never suppresses alarms itself, which would be Class IIb/III.
- **Simulation trainer**: Synthea plus a MedGemma patient actor for Italian ward scenarios. It's education, so it sits outside MDR and makes a low-risk first sale to teaching hospitals.
- **ECG first in multimodal**: ECG-FM (signal) and PULSE (image) are open. Late fusion with vitals and labs.

## 4. What we deliberately do *not* do

| Not doing | Why |
|---|---|
| Free-form multi-agent "debate" | Agents kept their opening view in 98% of discussions, and 29% of final answers rested on authority or majority vote (MedAgentAudit). Gains over one strong model are inconsistent (MedAgentBoard). We use structured verification: a checklist critic and a contradiction search against the record |
| "What if we give X" counterfactual twins as clinical claims | TWICE: an *opposite* treatment moved forecasts about as much as the right one. Forecasting yes, counterfactual advice no |
| Autonomous agents clicking through screens to write to the EHR | Best open computer-use model scores 45% on OSWorld-Verified. API actions only, and a person confirms every write |
| Shipping a vendor model unvalidated | The Epic sepsis lesson. Every predictive model runs silently on site first |
| Non-commercial weights in the product | Delphi-2M, MOTOR and Seamless are NC-licensed. We train our own or use Apache/MIT tools such as TwinWeaver and Docling |

## 5. Trust as product: shadow mode and post-market monitoring built in

Every model and agent bundle runs in **shadow first**. It produces outputs nobody sees, which a local judge model scores against physician rubrics (HealthBench style), with drift dashboards (Seismometer style) and a go/no-go report. This is the clinical evidence for go-live, and it doubles as the **AI Act Art. 72 post-market monitoring plan**, folded into the MDR technical file.

Dates (Digital Omnibus, Reg. (EU) 2026/1744):
- AI-content marking under Art. 50(2) for systems already on the market: **2 Dec 2026**
- Annex III high-risk: **2 Dec 2027**
- MDR-device AI (Annex I): **2 Aug 2028**

MDR certification and a pre-agreed change plan per MDCG 2025-6 govern a 2027 launch.

## 6. Updated release order

| Release | Ships to users | Silent / shadow |
|---|---|---|
| **R1** (non-device, M9–14) | S8 coding copilot and SDO pre-auditor, S9 Ward Flow Twin, discharge and handover drafts with S2 Omission Guard, S6 Night Shift Reconciler (flags only), simulation trainer, quality radar | S1 Loop Closer, S3 med reconciliation, S7 deterioration |
| **R2** (IIa, M18–24) | S1 Loop Closer, S3 med reconciliation, copilot-on-patient with S5 abstention | S7 |
| **R3** (IIb, M24–36) | S7 deterioration with response loop, ECG fusion | federated adapters (S10) as research until EHDS secondary use in 2029 |

S4 (compiled guidelines), S5 (calibration) and the shadow/monitoring pipeline are **platform features** that every release uses.

## 7. Gaps to close (research was cut off)

- Competitor map for Italy and the EU: who sells what (Dedalus, GPI, Exprivia, Solventum Italia, Nuance/Microsoft, Tandem, Corti). Only US vendors were confirmed absent.
- Pain-point studies for nursing, pharmacy and the lab, plus Italian nurse-handover practice.
- Business moat and pricing benchmarks; Italian ransomware case costs (ACN, Clusit).
- Italian clinical ASR benchmarks; the Alessandria stroke-conformance study.

## 8. What changes in the build

1. **Verifier v2**: add an omission check (S2) next to the citation and number checks.
2. **New agents**: `loop_closer` (S1), `med_reconciler` (S3), `night_reconciler` (S6), `discharge_screener` (S8c).
3. **Rules engine**: a CQL/PlanDefinition runtime with vignette test suites (S4). It replaces hard-coded thresholds over time.
4. **Uncertainty service**: self-consistency sampling plus conformal calibration per site (S5).
5. **Shadow pipeline**: run bundles silently, judge-score them, show drift dashboards.
6. **Synthetic data**: add outside letters (PDF and scans), radiology reports with follow-up recommendations, and copied notes with contradictions, so each signature capability has a demo story.
7. **Mock-up**: add screens for Loop Closer, Omission Guard (a "left out" diff), the med reconciliation diff, the flow twin and the coding copilot, in the heavy-glass light and dark themes.

## 9. Addendum: frontier-capabilities report (`research/02-frontier-capabilities.md`)

This report arrived after the rest of the synthesis. It ranks ideas on impact × feasibility × exclusivity; Loop Closer comes top at 100/125, then med reconciliation, the contradiction radar and the pathway compiler at 80. It agrees with §2 and adds five points:

- **Model licence risk (new, high).** MedGemma 2 is gated under Google's HAI-DEF terms. Those terms forbid uses that could make Google a device "manufacturer" and let Google restrict use remotely. **Every certified module must also be validated on a fallback base model** (Gemma 4 or another permissively licensed open model; counsel to confirm the licence). Add it to the agent bundle as a second validated model.
- **The 26B server model takes no audio or waveforms.** Speech goes through MedASR or the on-device E4B model. For Italian, fine-tune an openly licensed ASR base: Canary-1b-v2 (CC-BY-4.0) or Voxtral (Apache 2.0).
- **S4 framed for Italy:** compile the hospital's own **PDTA** (care pathways) as well as guidelines. Under Italy's medical liability law (Gelli-Bianco), provable adherence to a pathway may have medico-legal value; counsel to confirm.
- **New R1 module: quality-indicator and registry abstractor.** Fills national outcome indicators (PNE) and registries from the chart, with linked evidence. An open LLM matched manual abstraction 90% of the time on a sepsis measure. Not a device, so it's quick revenue.
- **Ward simulator inside the real Corsia interface:** scripted deteriorating synthetic patients, with a debrief scored against the compiled pathway rules.

## 10. Addendum: physician pain-point map (hospitalist, surgeon, anaesthetist, ED, radiology)

**Crowded:** outpatient ambient scribes, where trials show about 10% time saved, and narrow radiology detection (Aidoc, Lunit, Gleamer, Annalise). **Don't lead with either.**

**Open in all five roles:**
- handovers
- discharge letters
- medication reconciliation
- closing loops (only 39% of recommended imaging follow-ups get done)

This confirms S1–S3. Four additions:

| Add | Evidence | Fit |
|---|---|---|
| **I-PASS handover generator**: structured night and weekend handover lists for wards, plus OR→PACU→ICU handovers from the anaesthesia record | I-PASS cut medical errors 23% and preventable adverse events 30%. Complete anaesthesia handover was linked to +6.8% absolute risk of death, readmission or major complication (JAMA 2018) | R1: drafts with Omission Guard (S2) |
| **Pre-op readiness agent**: checks labs, consent, anticoagulation, fasting and imaging laterality against the list; drafts the anaesthesia assessment; flags cancellation risk | Same-day cancellations: 13–16% without a pre-op clinic vs 5–8% with one. OR time costs about $36/min. Wrong-site surgery: 62% preventable by protocol | R1/R2: shared surgery and anaesthesia workflow |
| **Triage co-pilot for the Italian 5-code system**: re-triages patients who are waiting or boarding, with sepsis and stroke flags | ESI mistriage 32%; triage sensitivity for sepsis 36–74%. Italy is short about 3,500 ED doctors | R3 (IIb), shadow first |
| **"Where was I" resumption plus imaging appropriateness check at order time** | 7.9 interruptions per hour in the ED; an interruption raises clinical error risk 2.8x. Low-value imaging lengthens waiting lists | Small, sticky UX features |

## 11. Addendum: nursing, pharmacy, lab and infection control

Main source: the ECDC point prevalence survey (PPS) 2022–23, read in full; other sources are cited in the research note. **Italy is an outlier**, and that is a wedge:

- 9.8% of inpatients in Italy have a hospital-acquired infection, against 7.1% for the EU/EEA. That is about 429k patients a year.
- About a third of the EU's deaths from antimicrobial resistance are in Italy (Cassini, Lancet ID).
- 44.7% of Italian inpatients are on antimicrobials (estimate).
- Across the EU, only 3.9% of antimicrobial prescriptions are de-escalated, and stewardship staffing is a median 0.18 FTE per 250 beds.

| Add | Evidence | Fit |
|---|---|---|
| **S11 Infection Radar**: semi-automated HAI case-finding. MedGemma reads notes and microbiology, the ECDC definitions are compiled as rules (S4), and an IPC nurse confirms. Also detects carbapenemase-producing Enterobacterales (CPE/CRE) clusters from microbiology plus bed movements | 41% of EU hospitals have *any* automated surveillance, and SSI surveillance is fully manual in 54%. Median IPC staffing is 1.25 FTE per 250 beds | **New signature candidate.** Surveillance, so a low device class. Strongest fit for MedGemma on text |
| **Stewardship review queue**: surgical prophylaxis running past 24h, IV-to-oral switch, de-escalation after the antibiogram, each with a draft advice note | Prophylaxis runs more than 1 day in 48% of cases, and 82% of prescriptions are never changed | R1/R2, for pharmacist and infectious-disease review |
| **Drug-shortage copilot**: therapeutic alternatives and conversions, drafts for ward notices and import requests, watches AIFA lists | 95% of EU hospital pharmacists call shortages a major problem, and 55% spend up to 5 h a week sourcing | Administrative, outside MDR. Quick win |
| **Interruption absorber for nurses**: answers routine questions (protocol, where something is, lab status) so they don't interrupt a nurse giving medication. Also an Italian ambient nursing note that fills flowsheet fields | Each interruption: +12.7% clinical errors. Documentation takes 35% of nursing time. Italy has about 9.5 patients per nurse, and >40% of required care is missed | R1. Pairs with the Italian ASR work |
| **Pressure-injury risk plus wound staging** (MedGemma image) | 26.6% prevalence in ICUs (DecubICUs) | R2 |
| **Lab quality loop**: haemolysis and blood-culture contamination feedback per ward or collector, plus closed-loop escalation of critical values | ED haemolysis 12–17% against a 2% benchmark. Contamination adds about 2 days of stay. Italy draws >50 blood cultures per 1,000 patient-days | Operational. Low risk |
