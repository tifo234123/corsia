# 02 — Frontier capabilities: what could make Corsia exclusive

*Research note, 12 Dec 2026. Scope: capabilities beyond "scribe + chat with the chart" and beyond what the mock-up already shows (agents hub, delegate-a-task, approval gate, computer-use agent on legacy apps, results reader, team chat with in-thread Copilot, connected apps). Every paper or product linked below was found in a web search or opened during this research. Where something could not be verified it says so. Numbers come from abstracts, model cards or summaries. Check the full texts before quoting them to investors or a notified body.*

*Fact-check pass, 12 Dec 2026 (docs/fact-check PR): the claims that 06-differentiation relies on were re-opened. Corrections are inline and marked "Fact-check:". Everything here is decision support research; no capability is validated for clinical use.*

*Method and limits: four parallel literature sweeps plus a direct check of the MedGemma model cards and licence. The shared web-search budget ran out partway through. These areas are therefore thinner than the rest: alarm-fatigue AI trials, clinician personalisation, learning gains from virtual patients, translation quality for Italy's migrant languages, nurse handover, and hospital RPA. Each gap is flagged where it applies.*

---

## 0. Bottom line

1. **The best near-term edge is not a smarter chatbot. It is background agents that catch what humans drop.** That means unclosed result loops, missing medicines, contradictions in the chart, and guideline steps that never happened. Across scribes, plain-language rewriting and medication reconciliation the dominant LLM error is **omission**, not invention ([Zaretsky 2024](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2815868), [UCLA scribe RCT](https://www.uclahealth.org/news/release/ucla-study-finds-ai-scribes-may-reduce-documentation-time), [med-rec preprint](https://arxiv.org/abs/2604.21076)). Corsia can make "what is missing" its core competence.
2. **Chat tools that wait to be asked do not reliably improve doctors.** In an RCT, giving physicians GPT-4 did not improve diagnostic reasoning (76% vs 74%) even though GPT-4 alone scored higher ([Goh 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/)). The deployments with outcome gains were proactive and wired into a response workflow: Kaiser AAM, TREWS, COMPOSER and Penda's AI Consult. They are cited in §3.
3. **Italian is the gap and the moat.** MedASR is English-only (model card: "All training data is in English"). MedGemma 2 was evaluated "primarily" in English. No Italian clinical-speech benchmark or Italian chart-error benchmark was found. Whoever builds the Italian clinical evaluation sets and fine-tunes owns the market.
4. **The licence is a strategic risk.** The HAI-DEF terms forbid uses that would make Google a device "manufacturer". They let Google terminate if a regulator might see it that way, and Google can restrict usage remotely (§1.3). Keep the model gateway swappable and keep an Apache-licensed fallback (Gemma 4) validated.
5. **Regulatory timing moved.** Per the Digital Omnibus ([Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj), [summary](https://artificialintelligenceact.eu/ai-act-explorer/digital-omnibus/)), AI Act high-risk obligations for MDR devices (Annex I) now apply from **2 Aug 2028**. For Annex III systems the date is **2 Dec 2027**. MDR certification governs a 2027 launch. MDCG 2025-6 lets pre-specified model changes avoid counting as "substantial modification" ([Emergo summary](https://www.emergobyul.com/news/decoding-mdcg-2025-6-interplay-between-mdrivdr-and-aia)). That makes a continual-learning roadmap legally plannable.

### Ranked top 12

Score = Impact × Feasibility × Exclusivity, each 1–5 (max 125).
- **Impact:** clinical or operational value times how many staff it touches.
- **Feasibility:** MedGemma-class open models on-prem in 2027. 5 means buildable now from open parts. High = 4–5, Medium = 3, Low = 1–2.
- **Exclusivity:** how hard it is for an EHR vendor or scribe company to copy, especially in Italy.

| # | Capability | I | F | E | Score | Likely regulatory route |
|---|---|---|---|---|---|---|
| 1 | **Loop Closer**: autonomous safety net for unfollowed results and incidental findings | 5 | 5 | 4 | **100** | Arguable non-device as a process/workflow tool; IIa if it ranks clinical urgency |
| 2 | **Outside-meds reconciler**: scanned letters + FSE 2.0 + e-prescriptions → one verified list | 5 | 4 | 4 | **80** | IIa (information used for therapy decisions) |
| 3 | **Chart contradiction radar**: continuous reconciliation of the record | 4 | 4 | 5 | **80** | Non-device if documentation-quality only; IIa if it suggests clinical facts |
| 4 | **PDTA compiler**: guidelines and local pathways compiled to executable, testable logic | 4 | 4 | 5 | **80** | Authoring tool non-device; the deterministic runtime is IIa/IIb per pathway |
| 5 | **Italian voice-first rounds and hands-free nursing flowsheets** | 4 | 4 | 4 | **64** | Mostly non-device (documentation); flowsheet values need human confirmation |
| 6 | **Calibrated abstention layer**: conformal / semantic-entropy confidence surfaced in the UI | 4 | 4 | 4 | **64** | Part of each device's risk controls (ISO 14971); no separate class |
| 7 | **Quality-indicator and registry abstractor** (SEP-1-style, PNE/registry feeds) | 4 | 4 | 4 | **64** | Non-device (quality/administrative) |
| 8 | **Workflow learner**: process mining of audit logs + demonstrations → reusable agent skills | 4 | 3 | 5 | **60** | Non-device while it only proposes steps; class rises if it writes clinical data |
| 9 | **Ward flow twin**: discharge forecasting + discrete-event "what-if" for beds | 4 | 5 | 3 | **60** | Non-device (operational planning) |
| 10 | **Shadow lab**: evaluation in production, drift, AI Act Art. 72 evidence engine | 4 | 5 | 3 | **60** | QMS / post-market surveillance infrastructure |
| 11 | **Ward simulator**: synthetic deteriorating patients for staff training, in Italian | 3 | 5 | 4 | **60** | Non-device (education) |
| 12 | **Corsia Network**: federated LoRA across hospitals under a pre-specified change plan | 4 | 3 | 5 | **60** | Covered by each device's PCCP-equivalent (MDCG 2025-6) |

Just outside the top 12: patient trajectory twin (50, the moonshot, §4.1), multilingual family communication (48), in-hospital trial matching (48), quiet second reader (45), alarm-burden analytics (36), pre-admission intake agent (36), multi-agent case conference (27), ECG-first multimodal fusion (27), clinician-personalised assistant (24).

---

## 1. What the MedGemma family actually offers (checked 12 Dec 2026)

### 1.1 Models

| Model | Released | Base | Sizes / modalities | Notes |
|---|---|---|---|---|
| **MedGemma 2 26B-A4B-it** | 3 Dec 2026 ([Google blog](https://blog.google/innovation-and-ai/technology/health/medgemma-2/), [Research blog](https://research.google/blog/introducing-medgemma-2-our-most-capable-open-model-for-health-ai-developers/)) | Gemma 4 | MoE, 25.2B total / 3.8B active, 30 layers; **text + vision (images, volumes, video), no audio**; text out; 256K input spec, **validated to 128K**; ~58 GB bf16 on one 80 GB GPU ([model card](https://huggingface.co/google/medgemma-2-26b-a4b-it)) | Native tool calling, FHIR/SQL query generation, Python for clinical scores (sandboxed), grounded answers with citations |
| **MedGemma 2 E4B-it** | 3 Dec 2026 | Gemma 4 | ~8B total incl. per-layer embeddings, 4.5B effective; **text + vision + audio (16 kHz, ≤30 s clips)**; ~18 GB bf16; 4–5 GB LiteRT build for phones/tablets ([model card](https://huggingface.co/google/medgemma-2-E4B-it)) | Document extraction (PDF→JSON) evaluated on this size only |
| MedGemma 1.5 4B | 13 Jan 2026 ([blog](https://research.google/blog/next-generation-medical-image-interpretation-with-medgemma-15-and-medical-speech-to-text-with-medasr/), [tech report](https://arxiv.org/abs/2604.05081)) | Gemma 3 | 3D CT/MRI (multi-slice), whole-slide pathology patches, longitudinal CXR, CXR localisation, EHR text, lab-report extraction | CT 58→61%, MRI 51→65% internal accuracy; EHRQA 68→90% |
| MedGemma 1 (4B MM, 27B text, 27B MM) | Jul 2025 ([tech report](https://arxiv.org/abs/2507.05201)) | Gemma 3 | 4B MedQA 64.4 vs Gemma 3 4B 50.7 ([card](https://huggingface.co/google/medgemma-4b-it)) | Google says the research appeared in *Nature Medicine*. The primary journal page was not found in this research. |
| MedSigLIP | Jul 2025 | SigLIP-400M | ~400M vision + 400M text encoder, 448×448 images ([card](https://huggingface.co/google/medsiglip-448)) | Zero-shot CXR AUC 0.844; retrieval and classification, not generation |
| MedASR | Jan 2026 ([card](https://developers.google.com/health-ai-developer-foundations/medasr/model-card)) | Conformer | 105M params, ~5,000 h of physician dictation | WER 4.6–6.9% with LM vs 25–33% for Whisper v3 Large on Google's sets. **English-only: the card's limitations section says all training data is in English.** HAI-DEF terms apply. |
| TxGemma 2B/9B/27B | 2025 ([card](https://huggingface.co/google/txgemma-27b-predict)) | Gemma 2 | Therapeutic property prediction (66 TDC tasks) | Drug-development R&D; low relevance for wards |

**MedGemma 2 benchmarks (26B vs Gemma 4 26B, from the card):**

| Benchmark | MedGemma 2 26B | Gemma 4 26B |
|---|---|---|
| MedAgentBench success | 86.3 | 81.3 |
| MedCalc-Bench Verified | 72.8 | 66.2 |
| AgentEHR common / rare F1 | 30.7 / 26.5 | 23.5 / 22.5 |
| ClinSeek-Bench F1 | 49.1 | 47.2 |
| Grounded clinical QA (internal) | 95.6 | 90.8 |
| MIMIC-CXR macro-F1 | 89.8 | 84.9 |
| Chest ImaGenome IoU | 54.2 | 34.1 |
| DischargeMe discharge summary | 7.58 | 7.49 |

**E4B:**
- MedQA 82.3, against 69.1 for MedGemma 1.5 4B.
- MedAgentBench 53.3.
- Its own audio WER is 10.6–17.6% on dictation sets. **MedASR beats it on every set** (5.2–10.2%).

**What this means for the plan**
- **Agent backbone: good.** MedAgentBench at 86% is strong. AgentEHR F1 around 30 shows that open-ended EHR search remains hard.
- **No waveform input.** The 26B card lists CT, MRI, ECG and ultrasound as outside its evaluations.
- **Italian speech is uncovered by Google's stack.** That needs a complementary model (§1.2).
- **Long context is real but bounded.** 128K is validated. Keep the existing 6–32K context-pack design and use long context for discharge and outside-document bundles.
- **Benchmarks are mostly English and mostly US data.** Every capability below needs Italian evaluation sets, and building those is itself part of the moat.

### 1.2 Open models that complement MedGemma (licence checked where linked)

| Need | Candidate | Licence / status |
|---|---|---|
| Italian clinical ASR | [NVIDIA Canary-1b-v2](https://huggingface.co/nvidia/canary-1b-v2): 25 EU languages incl. Italian, ASR + EN↔24 translation, ~1B params, Fleurs WER 8.4% (25 languages) | CC-BY-4.0, commercial use allowed |
| Italian speech understanding / voice commands | [Mistral Voxtral Small 24B](https://huggingface.co/mistralai/Voxtral-Small-24B-2507): 8 languages incl. Italian, transcription, translation, audio Q&A, voice function calling, ~30 min audio | Apache 2.0 |
| Speech-to-speech translation | SeamlessM4T v2 ([Nature 2025](https://doi.org/10.1038/s41586-024-08359-z)) | **Non-commercial, excluded** |
| Scanned documents / OCR | [PaddleOCR-VL](https://arxiv.org/abs/2510.14528) (0.9B, 109 languages), [olmOCR](https://arxiv.org/abs/2502.18443) (7B), [Docling](https://arxiv.org/abs/2408.09869) | Docling MIT; others open (check each) |
| Computer-use (screen) agent | [OpenCUA-72B](https://arxiv.org/abs/2508.09123): 45.0% on OSWorld-Verified, best open result at the time | Open release |
| ECG | [ECG-FM](https://arxiv.org/abs/2408.05178) (signal), [PULSE-7B](https://huggingface.co/PULSE-ECG/PULSE-7B) (ECG image), [HeartLang](https://arxiv.org/abs/2502.10707) | Fact-check: ECG-FM code and weights are MIT (GitHub, Hugging Face; the arXiv CC BY-NC-SA licence covers only the paper). PULSE-7B card says Apache 2.0; its base model (LLaVA/Vicuna) and training-data licences were not checked |
| ICU waveforms | [QualityFM](https://arxiv.org/abs/2509.06516v2) (signal quality), [UNIPHY+](https://arxiv.org/pdf/2509.16348) (PPG) | Research |
| Patient timeline models | [TwinWeaver](https://arxiv.org/abs/2601.20906) framework | Apache 2.0. Fact-check: [Delphi-2M](https://github.com/gerstung-lab/delphi) code is MIT but the weights are CC BY-NC-ND 4.0, distributed only via UK Biobank, research-only and "must not be used for clinical decision-making" (patent filed). [MOTOR](https://huggingface.co/StanfordShahLab/motor-t-base) is CC BY-NC 4.0, research-only and gated (CITI certificate plus EHRSHOT licence). Neither is usable commercially |
| Fallback LLM free of HAI-DEF terms | [Gemma 4](https://gemma.ai/models/gemma-4/): five sizes, E2B, E4B, 12B, 26B A4B and 31B; text + image (+ audio on small models); 128–256K | Fact-check: Apache 2.0 per the Hugging Face card (google/gemma-4-31B-it) and the gemma.ai licence link (confirm with counsel) |
| Small medical LM alternative | [MedPsy-4B](https://arxiv.org/abs/2611.02011) (Qwen3-based, NeurIPS 2026): claims +19.3 points over MedGemma 1.5 4B across seven benchmarks; 4-bit within 1 point | Weight release not confirmed |

### 1.3 Licence red flags (HAI-DEF Terms of Use)

From the [terms page](https://developers.google.com/health-ai-developer-foundations/terms) (not legal advice):
- You must "seek Health Regulatory Authorization" where applicable (§3.1(3)).
- You may not use the models in a way that could make Google a device "manufacturer" (§3.2(2)).
- Google may terminate if a regulator might deem Google a manufacturer, and you must then delete all copies (§4.6).
- Google "reserves the right to restrict (remotely or otherwise)" usage (§3.2).
- California law governs.
- The use restrictions must be passed on to customers (§3.1(1)).

**Action:** get a written opinion before building CE-marked modules on MedGemma weights. Keep every device-class module validated on at least one Apache-licensed fallback, Gemma 4 plus Corsia's own LoRA. Treat MedGemma as a performance accelerator, not a single point of failure.

---

## 2. The top 12 in detail

### #1 Loop Closer: autonomous safety net for unfollowed results and incidental findings (score 100)

**What it is.** A background agent reads every finalised radiology, pathology, microbiology and discharge report. It extracts each recommendation or incidental finding ("6-mm nodule, CT in 6–12 months", "culture pending at discharge", "repeat potassium tomorrow"). It then checks deterministically whether a matching order, appointment, referral or acknowledgement exists. Open loops go to the responsible clinician's queue, escalate on a timer, and can trigger a patient letter. It never makes a diagnosis. It tracks promises the record already made.

**Why it matters.**
- Among the VA's rules-based e-triggers, "abnormal test not followed up" had the best positive predictive value for missed diagnostic opportunities: 52.4% ([Vaghani, JAMA Intern Med 2024](https://jamanetwork.com/journals/jamainternalmedicine/article-abstract/2827341)). It underpins VHA Directive 1088.
- Northwestern's NLP programme screened 570k+ reports, flagged 29k, and tracked 2,400+ follow-ups to completion. Lung findings had sensitivity 77% and PPV 90% ([NEJM Catalyst summary](https://www.ctisus.com/learning/journalclub/328987)).
- An NLP safety net found that **30% of clinically significant incidental lung nodules (117/389) had not been followed appropriately** ([PubMed 39803962](https://pubmed.ncbi.nlm.nih.gov/39803962/)).
- An estimated 5.7% of US ED visits involve a misdiagnosis ([AHRQ 2022](https://www.ncbi.nlm.nih.gov/books/NBK588118/)). ACEP disputes the figure.

**State of the art.**
- Rules-based e-triggers ([Safer Dx](https://bcm.edu/departments/medicine/sections/health-services-research/research/safer-dx)).
- LLM extraction of incidental findings from ED reports ([JAMIA 2024](https://academic.oup.com/jamia/article/31/9/1983/7680046)) and a lesion-level benchmark ([arXiv 2512.05537](https://arxiv.org/abs/2512.05537)).
- No published system closes loops across all report types in Italian.

**Feasibility: High (5).** Extraction is a strength of MedGemma 2 26B: grounded QA 95.6, EHRQA 95+. Matching against orders and appointments is deterministic. It runs as a nightly batch plus event triggers on new reports, so it is cheap on GPUs.

**Data needed.**
- Report text: RIS/LIS/AP via HL7 ORU/MDM.
- Orders and appointments: ORM, CUP booking system.
- Discharge letters and the responsible-clinician mapping.
- About 500 annotated Italian reports for evaluation.

**Regulation.**
- If positioned as tracking what reports recommend, with no clinical prioritisation, a non-device argument is plausible because it is a workflow tool. Get a scoping opinion.
- Ranking by clinical urgency likely makes it **MDR Rule 11 class IIa**.
- AI Act: high-risk only if it is a notified-body device, and then from Aug 2028.

**Risks.** Alert overload: the Northwestern flag rate was about 5% of reports. Misattributing responsibility after transfer. False reassurance when extraction misses a recommendation, so measure recall, not just PPV.

**First demo.** Load 200 synthetic Italian radiology reports into the mock-up's Results reader. Ten carry follow-up recommendations, and three have no matching order. A "Loops" tab shows: *"CT torace 14/09: nodulo 7 mm, follow-up TC a 6 mesi raccomandato. Nessun ordine trovato. Responsabile: Dr. Ferri."* with a one-click "Create order (draft)" that goes through the existing approval gate. Report metrics for the loop closure rate and median days to close.

---

### #2 Outside-meds reconciler: scanned documents + FSE 2.0 + e-prescriptions (score 80)

**What it is.** At admission the agent ingests everything about the patient's medicines:
- Scanned GP letters, discharge letters from other hospitals, photos of pill boxes and handwritten notes (OCR + vision-language model).
- The Fascicolo Sanitario Elettronico (FSE) documents and dispensing history from dematerialised prescriptions.
- Structured orders.

It builds a single best-possible medication history in which every line links to its source image region. It flags discrepancies: omitted, duplicated, changed dose, or stopped without a reason. Every source medicine that did not reach the final list is flagged, which is the anti-omission design. The pharmacist or physician confirms line by line through the approval gate.

**Why it matters.**
- 27–54% of patients have at least one medication-history error at admission ([Tam, CMAJ 2005 systematic review, PMID 16129874](https://pubmed.ncbi.nlm.nih.gov/16129874/)). In a separate prospective study of 151 patients, 53.6% had at least one unintended discrepancy, 46.4% of errors were omissions, and 38.6% of discrepancies could have caused moderate to severe discomfort or clinical deterioration ([Cornish, Arch Intern Med 2005, PMID 15738372](https://pubmed.ncbi.nlm.nih.gov/15738372/)). Fact-check: v0.2 attributed all of these to one "CMAJ review"; 38.6% is a share of discrepancies, not of patients.
- Electronic reconciliation cut unintentional discrepancies by 45% in a meta-analysis ([PMC7235049](https://pmc.ncbi.nlm.nih.gov/articles/PMC7235049)).
- A pharmacist working with an LLM improved medication chart review ([Cell Rep Med 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12629785)).

**State of the art.**
- Open-model reconciliation from FHIR reached F1 0.996 with Llama-3.3-70B. However, **models of 8B or smaller level off at about 7–10 active medications**, and missing a drug is the main failure ([arXiv 2604.21076](https://arxiv.org/abs/2604.21076)).
- Only 2 of 94 AI med-rec studies address discrepancy detection ([JMIR 2026 scoping review](https://www.jmir.org/2026/1/e86760)).
- Handwritten prescriptions are hard. No VLM wins on all four RxScribe axes ([arXiv 2609.13280](https://arxiv.org/abs/2609.13280)). MIRAGE reached about 82% on drug names ([arXiv 2410.09729](https://arxiv.org/abs/2410.09729)).
- MedGemma 2 E4B scores prescription extraction macro-F1 83.3 and EHR PDF→JSON 85–94 ([card](https://huggingface.co/google/medgemma-2-E4B-it)).

**Feasibility: High (4).**
- Pipeline: Docling or PaddleOCR-VL for layout and text, then E4B or 26B to structure the list, then a deterministic match against the AIFA drug database (ATC/AIC codes).
- Polypharmacy is handled by chunking per source and merging deterministically, never by one big prompt (because of the 7–10 drug ceiling).
- Handwriting goes to "needs human read" unless confidence is high (§#6).

**Data needed.**
- FSE 2.0 access. The 7 Sept 2023 decree moves FSE from documents to data ([Garante opinion](https://www.garanteprivacy.it/garante/doc.jsp?ID=10062302), [Umbria FSE→EDS overview](https://insalute.regione.umbria.it/wp-content/uploads/2025/06/Levoluzione-dal-Fascicolo-Sanitario-Elettronico-2.0-all-Ecosistema-Dati-Sanitari-in-Regione-Umbria-23-giugno-2025.pdf)).
- The AIFA drug database.
- Using dematerialised-prescription dispensing data as a feed was **not verified** and needs regional confirmation.
- About 300 real scanned outside-document bundles annotated by pharmacists.

**Regulation.** Information used for therapy decisions, so likely **class IIa**. Keep it as "presents sources and discrepancies" and never "recommends a dose change". Dose logic stays in the deterministic backbone.

**Risks.** OCR misreads of dose or units (mg vs mcg). Look-alike drug names. Overtrust in a clean-looking list, so show the source thumbnail beside each line.

**First demo.** Drag three scanned PDFs onto Maria Rossi's patient page: a GP letter, a discharge letter from another hospital, and a photographed handwritten list. The result is a reconciled table with source crops. Two discrepancies show: ramipril is missing from the current orders, and the outside letter says furosemide 25 mg while the ward has 50 mg. A "Not carried over" panel lists one item. The pharmacist role confirms the lines.

---

### #3 Chart contradiction radar: continuous record reconciliation (score 80)

**What it is.** A nightly job, plus one on each new note, compares the record with itself and flags:
- Narrative vs structured data ("no allergies" in the note vs a penicillin allergy coded).
- Note vs note (side of surgery, ejection fraction, smoking status).
- Problem list vs evidence (a diabetes code without HbA1c, glucose-lowering drugs or a mention).
- Stale copy-forward text that the current data contradicts ("afebrile" pasted while 38.9 °C is charted).
- Timeline impossibilities.

Findings go to a documentation-quality queue with both sources side by side. The author fixes or dismisses each one.

**Why it matters.**
- **50.1% of all note text was duplicated** across about 104M notes at Penn. 45.9% of the duplicated text came from a different author ([PubMed 36156143](https://pubmed.ncbi.nlm.nih.gov/36156143/)).
- About **1 in 5 patients reading their notes found an error**, and about half of those were rated serious ([OpenNotes, PMC7284300](https://pmc.ncbi.nlm.nih.gov/articles/PMC7284300/)).
- Every downstream AI, Corsia's own Copilot included, inherits these contradictions. Cleaning the record improves every other agent.

**State of the art.**
- [MEDEC](https://arxiv.org/abs/2412.19260) (ACL Findings 2025): 3,848 texts, 5 error types. LLMs did fairly well but doctors still beat them. Open data and code.
- [EHRCon](https://arxiv.org/abs/2406.16341): note vs table consistency on MIMIC-III, with the CheckEHR agent.
- [EHR-ReasonCon](https://arxiv.org/abs/2605.26463): temporal checks done by a tool-using agent.
- Fact-checking summaries against the EHR ([arXiv 2512.16189](https://arxiv.org/abs/2512.16189)).
- A rule-based allergy-list module reached F1 0.86–1.0 ([JAMIA 2025](https://academic.oup.com/jamia/article/32/4/648/8024251)).
- **No Italian benchmark and no prospective deployment found.** This is an open field.

**Feasibility: High (4).** Pairwise claim extraction plus a deterministic comparison of values, units and dates, with the LLM used for entailment. This is the existing Verifier pointed at the record instead of at AI output, so most of the machinery is already in the architecture.

**Data needed.** Notes plus structured data from the Context Engine. An Italian MEDEC-style set of about 400 notes with injected and real errors, built with the clinical lead.

**Regulation.** Framed as documentation quality, it is plausibly non-device. If it asserts a clinical fact ("patient is actually allergic"), class IIa. Keep the output as "these two sources disagree".

**Risks.** Nuisance flags on legitimate change over time (an EF that really did improve). Flagging clinicians' notes may feel like surveillance, so make it the author's private queue first and aggregate only at unit level.

**First demo.** On bed 7, the radar shows three cards. The admission note says "NKDA" while there is a coded amoxicillin allergy from 2023. Today's progress note says "afebrile" while 38.4 °C was charted at 06:00. The problem list has "CKD 3a" while eGFR is 21 (stage 4). Each card has both citations and "Fix in note (draft)" / "Not an error".

---

### #4 PDTA compiler: guidelines and local pathways as executable code (score 80)

**What it is.** Italian hospitals run on PDTA (percorsi diagnostico-terapeutici assistenziali) and regional or SNLG guidelines. Corsia uses MedGemma **offline as an author**. It turns a PDTA PDF into computable logic (HL7 CPG-on-FHIR PlanDefinition + CQL), with a generated test-vignette suite. Clinicians review the diff, sign it, and it runs **deterministically** in the safety backbone. The runtime then answers "which steps of the sepsis/stroke/hip-fracture pathway are done, overdue or skipped for this patient" with no LLM in the loop. When the guideline changes, re-compile, re-test and re-sign.

**Why it matters.**
- LLMs at runtime adhere to guidelines poorly. One benchmark seen only in a search snippet reported 21.8–63.2%, unverified.
- Deterministic logic is auditable, testable and fits Corsia's "deterministic backbone, LLM on top" rule.
- Italy's medical liability law (Legge 24/2017, Gelli-Bianco, Arts. 5–6) ties professional liability to recommendations in guidelines published in the national SNLG system or, failing those, good clinical-care practice, as long as they fit the specific case. Fact-check: the law does not mention hospital PDTA. Whether provable adherence to a local pathway has medico-legal value is a hypothesis for counsel, not a statement of law.

**State of the art.**
- Standards: [HL7 CPG-on-FHIR](https://hl7.org/fhir/uv/cpg/) and [WHO SMART Guidelines](https://smart.who.int/) (L2 DAK → L3 FHIR IG).
- LLM conversion of NICE cancer guidelines into executable models: F1 82.5% on 20 vignettes, with **errors mostly omissions** ([arXiv 2608.30022](https://arxiv.org/abs/2608.30022)).
- Neuro-symbolic checks: a knowledge graph that can veto unsafe outputs ([arXiv 2603.08321](https://arxiv.org/abs/2603.08321)) and Z3 formal verification against LLM-drafted rules audited by clinicians ([arXiv 2602.24111](https://arxiv.org/abs/2602.24111)).
- Guideline-adherence checkers ([GuidelineGuard](https://arxiv.org/abs/2411.06264), [MedCheckLLM](https://formative.jmir.org/2025/1/e53335)).
- No accuracy benchmark exists for LLM-generated CQL. LLMs invent concept codes, so every code must be validated against the terminology server.

**Feasibility: High (4) for author mode; Low as a runtime reasoner.** MedGemma 2 already generates code and FHIR queries. Use HAPI CQL engine plus CDS Hooks.

**Data needed.** The hospital's PDTA documents, SNOMED/LOINC/ATC value sets, and vignette cases written by clinicians (20–50 per pathway).

**Regulation.**
- The authoring tool is arguably non-device because it is used by the manufacturer or hospital under QMS change control.
- Each deployed pathway is a CDS function: IIa, or IIb for time-critical pathways such as sepsis or stroke.
- One certified engine plus per-pathway content validated under a PCCP-style plan (MDCG 2025-6) scales better than certifying each pathway separately.

**Risks.**
- The compiler omits rules, which is why there is a test suite and two-person sign-off.
- Logic falls out of sync with a guideline update, so version-pin and monitor the SNLG.
- Local adaptations that contradict national guidance need explicit rationale fields.

**First demo.** Upload the hospital's sepsis PDTA PDF. The compiler shows extracted decision points next to the generated PlanDefinition, then 25 vignettes with pass/fail. One fails, revealing an omitted lactate re-check. After a fix and sign-off, bed 7's pathway tracker shows: blood cultures before antibiotic ✓, lactate repeat overdue by 40 min ✗, fluid 30 mL/kg calculated by the backbone.

---

### #5 Italian voice-first rounds and hands-free nursing flowsheets (score 64)

**What it is.** Two products on one speech stack.
- **(a) Rounds mode:** the team talks at the bedside. Corsia separates speakers, drafts the progress note and orders-to-confirm, and answers spoken questions ("Corsia, ultimo potassio?") from the chart.
- **(b) Nursing mode:** nurses narrate as they work ("PA 135/80, dolore 3, medicazione cambiata, drenaggio 50 ml sieroso"). Corsia fills the **structured flowsheet fields** for confirmation, not a free-text note.

It is hands-free with a wake word on the E4B tablet. A fine-tuned Italian clinical ASR model is the proprietary asset.

**Why it matters.**
- UCLA RCT, 238 physicians: burnout about 7% better. Nabla gave a significant 9.5% time saving and DAX was not significant. Occasional clinically significant omissions ([UCLA](https://www.uclahealth.org/news/release/ucla-study-finds-ai-scribes-may-reduce-documentation-time)).
- Stepped-wedge RCT: −0.36 h/day of note time and less work exhaustion ([PMC12858090](https://pmc.ncbi.nlm.nih.gov/articles/PMC12858090)).
- Kaiser: 2.58M encounters, about 15,791 h saved ([NEJM Catalyst](https://catalyst.nejm.org/doi/full/10.1056/CAT.25.0040)).
- **Nursing:** Corewell's Epic Rover pilot saved 28 min per shift, and top users cut flowsheet time by 52%. This is self-reported ([Healthcare IT News](https://www.healthcareitnews.com/news/corewell-healths-ambient-ai-cuts-nursing-documentation-time-52)). [Dragon Copilot for nurses](https://techcommunity.microsoft.com/blog/healthcareandlifesciencesblog/introducing-the-dragon-copilot-experience-for-nurses/4474034) reached general availability in Dec 2025.

**State of the art and gap.**
- MedASR: English-only per its model card. MedGemma 2 E4B audio is limited to 30 s clips and trails MedASR.
- **No peer-reviewed Italian clinical ASR benchmark was found** (one [Ital-IA 2025 paper](https://ceur-ws.org/Vol-4121/Ital-IA_2025_paper_33.pdf) could not be read).
- Open Italian-capable options: [Canary-1b-v2](https://huggingface.co/nvidia/canary-1b-v2) (CC-BY-4.0) and [Voxtral](https://huggingface.co/mistralai/Voxtral-Small-24B-2507) (Apache 2.0, voice function calling).
- Wake-word use in sterile settings, nurse handover and vocal biomarkers were **not verified**.

**Feasibility: High (4) for physician notes; Medium for nursing** (flowsheet mapping per hospital, noisy wards).

**Data needed.**
- 200–500 h of consented Italian ward speech for fine-tuning and evaluation, including dialect and accent coverage.
- Flowsheet schemas from the EHR.
- Speaker consent workflows.

**Regulation.** Documentation is mostly outside the MDR. Spoken chart Q&A about a patient behaves like Copilot (IIa when certified). Under GDPR and the Garante, ward audio is health data, so consent, retention and no-storage-by-default policies are needed.

**Risks.** Omissions, voices of patients or visitors being captured, mis-assigned values (a BP charted to the wrong bed: bind the session to the scanned wristband).

**First demo.** On the nurse role in the mock-up, press-and-hold or say "Corsia". A 40-second Italian narration fills six flowsheet fields, each with its audio snippet. One ambiguous value ("cinquanta" without units) is highlighted for confirmation. A WER comparison on 30 test clips (Canary fine-tuned vs Whisper vs MedASR) is shown on a slide.

---

### #6 Calibrated abstention layer: confidence you can audit (score 64)

**What it is.** A platform service every agent calls. For each claim it estimates reliability using:
- sampling consistency or semantic entropy;
- token-probability features;
- verifier agreement;
- a **conformal calibration** step fitted on Corsia's own Italian golden sets, per site and per agent version.

The UI then does three things:
- shows only claims above the guarantee;
- states abstentions plainly ("I can't answer reliably: the last echo is not in the record");
- marks the reason for uncertainty (missing data, conflicting sources, out-of-distribution input).

Under drift (§#10) the abstention thresholds re-fit automatically.

**Why it matters.**
- Automation bias is large. A systematically biased AI cut clinician accuracy by about 11 points, and explanations did not prevent the harm ([Jabbour, JAMA 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10731487)).
- In mammography, incorrect AI suggestions dropped very experienced readers from 82% to 46% and inexperienced readers from 80% to 20% ([RSNA / Dratsch 2023](https://www.rsna.org/news/2023/may/ai-bias-may-impair-accuracy)).
- LLM self-rated confidence is overconfident ([JMIR Med Inform 2025](https://medinform.jmir.org/2025/1/e66917), [JMIR 2025](https://www.jmir.org/2025/1/e64348)).

**State of the art.**
- Semantic entropy detects confabulations, including biomedical ones ([Farquhar, Nature 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11186750)).
- Conformal methods for medical QA ([arXiv 2503.05505](https://arxiv.org/abs/2503.05505)).
- [MedAbstain](https://arxiv.org/abs/2601.12471) (EACL 2026): scale and prompting barely help abstention, and an explicit abstain option helps. Fact-check: the claim that conformal prediction was the most robust approach is not in the abstract **(unverified)**.
- **Caveat:** at 90% coverage, conformal answer sets can hold 63–78% of options, which is barely informative ([arXiv 2611.16821](https://arxiv.org/abs/2611.16821)).
- UI evidence is thin. Clinicians trusted spatial encodings and wanted to see the source of uncertainty ([arXiv 2210.12220](https://arxiv.org/abs/2210.12220)). A UCSF RCT on showing confidence intervals is running ([NCT07457840](https://clinicaltrials.gov/study/NCT07457840)).

**Feasibility: High (4).** Sampling 5–10 answers is affordable on the 26B MoE for p1/p2 tasks. Calibration needs only labelled local sets, which the plan already budgets as golden cases.

**Data needed.** 300–500 adjudicated cases per agent (already planned), refreshed quarterly. Logged clinician accept/edit/reject decisions as a weak label stream.

**Regulation.** No separate class. This is a risk control under ISO 14971 and evidence for the AI Act's accuracy and robustness requirements and transparency to deployers. It strengthens every technical file.

**Risks.** A false sense of precision. Guarantees break under shift. Too much abstention annoys users, so track the abstention rate per agent as a product KPI.

**First demo.** In the bed 7 thread, ask "@Copilot is the AKI pre-renal?" Copilot answers two sub-claims with high confidence and abstains on the third: "Sources conflict: urine Na not measured; FeNa unavailable. Suggested: order urine electrolytes (draft)." A small "why uncertain" chip shows the missing data. A side panel shows the calibration curve for this agent version on the hospital's golden set.

---

### #7 Quality-indicator and registry abstractor (score 64)

**What it is.** Agents that read the chart and fill quality measures and registries. The output is evidence-linked, a human abstractor confirms it, and the metric logic itself is deterministic, ideally reusing #4's CQL. Targets:
- Italy's national outcomes programme indicators (AGENAS PNE): hip-fracture surgery within 48 h, AMI, stroke.
- Sepsis bundles and regional infection surveillance.
- Clinical registries: stroke, arthroplasty, cancer, trauma.
- Annual accreditation audits.

**Why it matters.** Manual abstraction is expensive and slow. Hospitals are ranked and funded on these indicators, and abstraction error distorts them. In a UCSD pilot, an open-source LLM abstracted the SEP-1 sepsis measure from FHIR with 90% agreement with manual abstraction (snippet via [EurekAlert](https://www.eurekalert.org/news-releases/1062019); NEJM AI page not opened).

**State of the art.** LLM abstraction for SEP-1 (above). The Stanford [FURM](https://arxiv.org/abs/2403.07911) framework for assessing usefulness and value. A Guideline-conformance-checking study at Alessandria hospital (Italy) appeared in a search snippet but **could not be verified**.

**Feasibility: High (4).** Extraction with citations plus deterministic metric logic, run as a batch. Low latency pressure.

**Data needed.** Indicator specifications (PNE, regional), registry data dictionaries, and 100–200 dual-abstracted charts per indicator for validation.

**Regulation.** Non-device (administrative and quality). Under GDPR this is secondary use, which needs a legal basis and DPIA coverage; it is likely covered as healthcare-management purpose, so confirm.

**Risks.** Gaming. Confusing "documented" with "done". Indicator definitions changing year to year.

**First demo.** The director role in Analytics shows a "Femur fracture <48 h" indicator recomputed for 40 synthetic cases. Each case has an evidence timeline, and three cases are flagged where the AI and the coded data disagree, for the abstractor to resolve.

---

### #8 Workflow learner: agents that learn this hospital's way of working (score 60)

**What it is.** Corsia observes how work is actually done:
- **Process mining** on EHR audit logs and Corsia's own event stream discovers real pathways: how a transfer, discharge or blood-product request really flows, where it waits, which screens people visit.
- **Demonstrations:** a clerk or nurse records doing a task once on a legacy app.

Agent Workflow Memory-style induction turns these into a **library of reusable, versioned skills**. The existing computer-use agent replays the skills step by step under the approval gate. Discovered bottlenecks also feed #9. The result is an agent that knows "how we do it here", which no vendor can ship pre-built.

**Why it matters.** Italian hospitals run many non-FHIR legacy apps: CUP booking, regional portals, ADT terminals. Integration cost is the top risk in the overview. Learning from observation turns integration from projects into recordings.

**State of the art.**
- [Agent Workflow Memory](https://arxiv.org/abs/2409.07429) (ICML 2025): reusable routines induced from past runs gave higher success with fewer steps.
- [WorkflowLLM](https://arxiv.org/abs/2411.05451).
- [OpenCUA](https://arxiv.org/abs/2508.09123): open computer-use data and models, 45% on OSWorld-Verified. Humans score about 72% ([OSWorld-Verified](https://xlang.ai/blog/osworld-verified)).
- Mining clinician tasks from audit logs ([JAMIA 2021, DOI 10.1093/jamia/ocaa338](https://api.crossref.org/works/10.1093%2FJAMIA%2FOCAA338)) and a call for audit-log foundation models ([arXiv 2607.15397](https://arxiv.org/abs/2607.15397)).
- EHR agents: [MedAgentBench](https://arxiv.org/abs/2501.14654) (best model about 70% in v2; MedGemma 2 26B reports 86.3%) and [EHRAgent](https://arxiv.org/abs/2401.07128).
- Hospital RPA evidence: **not verified**.

**Feasibility: Medium (3).**
- Skill induction and API-level agents work.
- Open screen agents at about 45% cannot run unsupervised, so each step needs propose-and-confirm or a deterministic replay with checkpoints (screen-state assertions).
- MedGemma handles clinical reasoning; a separate GUI model handles clicks.

**Data needed.** Audit-log exports (often available only on request from the EHR vendor), screen recordings with consent (blur PHI at capture), and skill test cases.

**Regulation.** Non-device while it automates administrative steps and only proposes clinical ones. Autonomous writes to clinical records would raise the class and the risk. Under the AI Act, workplace monitoring of employees raises GDPR and labour-law issues (Italy's Statuto dei lavoratori art. 4 on remote monitoring; confirm with counsel). Mine processes, not people: aggregate and pseudonymise.

**Risks.** UI changes break skills, so detect drift and fall back to a human. Learning bad habits. Union and works-council concerns.

**First demo.** A nurse records booking a follow-up on a mock "CUP" legacy screen once. Corsia shows the induced 7-step skill with parameters (patient, exam, urgency). It then replays the skill for Loop Closer's open loop from #1, pausing at the final "Conferma" for approval. A process map shows the discharge pathway's median wait at "pharmacy letter".

---

### #9 Ward flow twin: discharge forecasting and bed what-if (score 60)

**What it is.** Per-patient predictions of discharge in 24/48 h and of ICU transfer, from a gradient-boosted model on local data. MedGemma reads notes for **discharge barriers** (awaiting a care home, a pending echo, no transport), and these feed a discrete-event simulation of the ward and hospital. Bed managers ask "what if we open 4 surge beds", "what if radiology does Saturday echoes", or "what if 3 elective admissions move to Tuesday" and see the predicted occupancy, ED boarding hours and outliers.

**Why it matters.**
- In a 7-hospital US network, discharge and transfer models with doctors gave 10–28.7% more discharges, fewer readmissions and length of stay −0.67 days, with 200+ daily users ([Bertsimas, arXiv 2305.15629](https://arxiv.org/abs/2305.15629)).
- An earlier pre/post deployment cut LOS by 12+ h on medicine units, with no change on surgery ([BMJ Innovations 2020](https://innovations.bmj.com/content/early/2020/12/20/bmjinnov-2020-000420.abstract)).
- UCLH live bed forecasts were built with planners ([npj Digit Med 2022](https://discovery.ucl.ac.uk/10153027/1/s41746-022-00649-y.pdf)).
- An ICU bed-wait simulation was done in a European hospital group ([Konios 2025](https://irep.ntu.ac.uk/id/eprint/53949)).

**State of the art.** Much is simulation-only ([JMIR 2025 scoping review, 86 papers](https://www.jmir.org/2025//e55015/)). Command-centre results such as [Johns Hopkins](https://www.hopkinsmedicine.org/news/articles/capacity-command-center-celebrates-5-years-of-improving-patient-safety-access) are self-reported. The design paper [BedreFlyt](https://arxiv.org/abs/2505.06287) has no outcomes. The evidence says the gains come from model plus workflow change and are unit-dependent.

**Feasibility: High (5).** GBM plus SimPy needs no foundation model. MedGemma adds barrier extraction. Runs on CPU.

**Data needed.** 2–3 years of ADT history, elective schedule, discharge-barrier documentation, and staffing rosters.

**Regulation.** Operational planning with no patient-level clinical claim is likely outside the MDR and is a good early revenue wedge. It is already in R1 as the "bed board". The simulation is the new part.

**Risks.** Pressure to discharge early. Make readmission a co-reported metric. The model learns current bottlenecks as if they were normal.

**First demo.** The mock-up's Summary census gets a "Tomorrow" view: predicted discharges 6 (±2), with 3 barriers extracted ("in attesa RSA", "eco pendente"). A what-if slider ("+1 Saturday echo slot") moves predicted ED boarding from 14 h to 9 h.

---

### #10 Shadow lab: evaluation in production and drift (score 60)

**What it is.** A first-class product surface, not just ops tooling. It has five parts:
1. **Silent mode.** Every new agent or bundle runs silently next to clinicians.
2. **Outcome joins.** Its outputs are joined later to what actually happened (labels from later codes, orders, outcomes and human edits).
3. **Local judging.** A local judge model scores outputs against physician rubrics in the HealthBench style.
4. **Drift monitors** on inputs (case mix, lab assay changes, new note templates) and outputs (abstention, verifier fail rate, alert PPV).
5. **Exported evidence.** The results feed the **AI Act Art. 72 post-market monitoring plan and the MDR PMS/PSUR**.

Hospitals see a per-ward "model health" page. Regulators see a dossier.

**Why it matters.**
- Models decay and vendor claims fail locally. The Epic Sepsis Model had external AUROC 0.63, missed 67% of sepsis cases and alerted on 18% of patients ([Wong, JAMA IM 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307)).
- Stanford's silent deployment of 12 models showed prospective results differing from retrospective ones ([DEPLOYR](https://arxiv.org/abs/2303.06269)).
- A model that failed its silent trial was fixed before harm ([Frontiers 2022](https://www.frontiersin.org/articles/10.3389/fdgth.2022.929508)).

**State of the art.**
- [HealthBench](https://arxiv.org/abs/2505.08775): 5,000 rubric conversations; model–physician agreement similar to physician–physician.
- [HealthBench Professional](https://arxiv.org/abs/2604.27470).
- [MedHELM](https://arxiv.org/abs/2505.23802): the LLM jury had ICC 0.47 with clinicians, against 0.43 between clinicians.
- [Epic Seismometer](https://epic-open-source.github.io/seismometer) (open source).
- [FURM](https://arxiv.org/abs/2403.07911).
- [AI Act Art. 72](https://artificialintelligenceact.eu/article/72/). Its application date for MDR devices follows the Omnibus delay.

**Feasibility: High (5).** Already sketched in the architecture (eval-service, Langfuse, shadow ≥ 2 weeks). The new part is outcome-linked labels and a regulator-ready export.

**Data needed.** Outcome feeds (codes, readmissions, mortality, orders), logged human decisions, and Italian rubric sets.

**Regulation.** QMS infrastructure (ISO 13485 §8, MDR Art. 83–86 PMS, AI Act Art. 72). It shortens the time to certify each new module, which is a moat built on speed.

**Risks.** Label leakage (the AI's suggestion caused the outcome). Judge-model bias. PHI in evaluation stores, so treat Langfuse as PHI, as already planned.

**First demo.** An Admin "Model health" page: the Lab interpreter v3 shadow run, 14 days, 1,240 cases. Clinician-agreement 91%, abstention 6%, verifier fail 1.8%. A drift alert reads "new creatinine assay from 03 Dec, calibration shifted", with a one-click PSUR export (PDF).

---

### #11 Ward simulator: synthetic patients for training staff (score 60)

**What it is.** A training mode that spins up synthetic patients with realistic, evolving data:
- Synthea-generated histories, adapted to Italian practice.
- Vitals that deteriorate on a script with branching.
- An LLM "patient" and "relative" that talk in Italian or in a migrant language.

Nurses and residents practise recognising deterioration, SBAR calls, discharge conversations, sepsis bundles and reconciliation, **in the same Corsia UI** they use for real work. A debrief agent scores them against the PDTA logic from #4. It doubles as onboarding for Corsia itself and as a sandbox for testing new agents.

**Why it matters.** Failure to rescue and handover errors are trainable. Hospitals pay for simulation centres and continuing-education credits (ECM in Italy). Training in the real interface teaches the AI's limits, which counters automation bias.

**State of the art.**
- [AgentClinic](https://arxiv.org/abs/2405.07960): 9 specialties, 7 languages. Accuracy drops sharply in sequential, interactive format, which is good for training realism.
- The gatekeeper design of [MAI-DxO / SDBench](https://arxiv.org/abs/2506.22405), where findings are revealed only when asked, is reusable for simulators.
- [Synthea](https://github.com/synthetichealth/synthea) (Apache 2.0, FHIR R4).
- [Agent Hospital](https://arxiv.org/abs/2405.02957): agents improving inside a simulated hospital.
- **Learning-gain RCTs for LLM virtual patients and CRAFT-MD's numbers were not verified.** Treat the education benefit as plausible, not proven.

**Feasibility: High (5).** Synthea is already in the dev plan (500 patients). The scenario engine is deterministic and MedGemma voices the actors.

**Data needed.** Scenario scripts from nurse educators and PDTA logic. No real patient data is needed.

**Regulation.** Education, so outside the MDR if clearly labelled and isolated from patient care (separate tenant and watermark). The AI Act Art. 50 transparency duty applies to conversational agents.

**Risks.** Synthetic data leaking into real views, so isolate hard. Scenarios teaching wrong local practice. Over-scripted cases.

**First demo.** A "Simulazione" switch: synthetic patient "Paolo B., bed S2" starts at NEWS2 3 and drifts to 7 over 12 simulated minutes. The trainee nurse must notice, call (the LLM doctor answers), and complete the SBAR. The debrief shows the timeline with missed cues and time-to-escalation.

---

### #12 Corsia Network: federated learning across hospitals (score 60)

**What it is.**
- Each Corsia hospital fine-tunes **LoRA adapters** locally on its own accepted, edited and rejected outputs. These cover style, coding, tool reliability, abstention calibration and Italian ASR.
- Only adapter updates are aggregated in a federation with secure aggregation. Data never moves.
- The base model is frozen. Adapters are versioned per task, which also limits forgetting.
- Every merge goes through the Shadow lab (#10) and a **pre-specified change plan** written into each device's technical file.

The network effect is that each new hospital makes every hospital's models better. That is the long-term moat against single-site competitors.

**Why it matters.**
- The [EXAM study](https://www.doi.org/10.1038/S41591-021-01506-3) (20 institutes) improved generalisability by about 38% over single sites.
- Federated LoRA comes close to centralised training and beats single-institution training on non-IID medical text ([arXiv 2605.13936](https://arxiv.org/html/2605.13936v1), [Flow of Knowledge](https://arxiv.org/html/2510.00543v1)).
- [Fed-MedLoRA](https://arxiv.org/abs/2601.22124) brought up a new site with little data at Yale.

**State of the art.**
- Frameworks: NVIDIA FLARE is the most production-ready, Flower the most flexible, Substra the most compliance-oriented ([comparison](https://arxiv.org/pdf/2511.00037)). Benchmark: [FlowerTune](https://arxiv.org/abs/2506.02961).
- Continual learning: [MedCL-Bench](https://arxiv.org/abs/2603.16738) favours one adapter per task.
- Italian precedent: [MUSA NVFlare prostate MRI](https://ceur-ws.org/Vol-4152/paper47.pdf).
- Regulation: FDA [PCCP final guidance](https://www.govinfo.gov/content/pkg/FR-2024-12-04/html/2024-28361.htm) (Dec 2024); in the EU, MDCG 2025-6 ([Hogan Lovells](https://www.hoganlovells.com/en/publications/mdcg-published-new-guidance-on-the-interplay-between-the-mdr-ivdr-and-the-ai-act)); EHDS secondary use from Mar 2029 ([EC](https://health.ec.europa.eu/ehealth-digital-health-and-care/european-health-data-space-regulation-ehds_en)).

**Feasibility: Medium (3).** Technically mature. The constraints are governance (data-processing agreements per hospital), the HAI-DEF derivative terms, and certification of the change plan.

**Data needed.** None leaves the site. Each node needs about 1 GPU-day per round, plus local golden sets.

**Regulation.**
- An adapter update to a certified module is a change. It is allowed without new conformity assessment only if pre-specified and assessed (MDCG 2025-6).
- GDPR: model updates can leak data, so add secure aggregation and differential privacy for the text adapters.

**Risks.** Poisoning by one site. Non-IID degradation for small hospitals. HAI-DEF derivative-distribution clauses. A notified body that is uncomfortable with any learning loop.

**First demo.** Two simulated hospitals, Synthea cohorts with different coding habits, each fine-tune a coding adapter. A FLARE round merges them. The dashboard shows each site's local F1 before and after, plus the change-plan checklist the merge passed.

---

## 3. Evidence on what actually changes outcomes (design lessons for all 12)

| Deployment | Result | Lesson |
|---|---|---|
| Kaiser Advance Alert Monitor ([NEJM 2020](https://www.nejm.org/doi/full/10.1056/NEJMsa2001090)) | 19 hospitals, 548,838 stays; among the 43,949 stays reaching the alert threshold, 30-day mortality adjusted RR 0.84 (95% CI 0.78–0.90). Staggered, non-randomised rollout | Alerts went to a **remote nurse team**, not straight to the bedside |
| TREWS ([Nature Med 2022](https://www.nature.com/articles/s41591-022-01894-0)) | −3.3 pp absolute (−18.7% relative) in-hospital mortality for sepsis patients whose alert was confirmed within 3 h vs not. Prospective observational: association, not proof of effect | The **provider-confirmation step** linked the alert to action |
| COMPOSER ([npj Digit Med 2024](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1038/s41746-023-00986-6)) | −1.9 pp mortality (−17% relative), bundle compliance +5 pp (pre/post) | Local model, ED workflow |
| CHARTWatch ([CMAJ 2024](https://www.cmaj.ca/content/196/30/E1027)) | Non-palliative deaths 2.1% → 1.6% (adj RR 0.74, CI 0.55–1.00), borderline | Honest pre/post design worth copying |
| Penda AI Consult ([arXiv 2507.16947](https://arxiv.org/abs/2507.16947)) | 39,849 visits; diagnostic errors −16%, treatment errors −13% (relative). Clinicians randomised to access in 15 clinics; preprint funded and co-analysed by OpenAI; no significant difference in patient-reported outcomes | A **background traffic-light second reader** beats a chat window |
| Epic Sepsis Model ([JAMA IM 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307)) | AUROC 0.63, missed 67% | Shipped without local validation |
| GPT-4 for physicians ([Goh 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/)) | No improvement (76% vs 74%) | On-demand tools don't change behaviour by themselves |

Corsia's deterioration watcher is already in the plan, so it is not ranked here. It should copy the Kaiser and TREWS pattern: local GBM, silent validation, a response team, and a confirmation step.

---

## 4. Ideas outside the top 12 (same fields, shorter)

### 4.1 Patient trajectory twin with counterfactual "what if" (score 50: I5 F2 E5). The moonshot.

- **What.** A generative timeline model trained on the hospital's own history forecasts each patient's next 72 h to 30 days as sampled futures: AKI, transfer, death, readmission. MedGemma narrates them. A "what if we start X" mode re-samples with the intervention inserted.
- **Evidence.**
  - [Delphi-2M](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12589094/) (Nature 2025) forecasts 1,000+ diseases and transferred to 1.9M Danes with no retraining.
  - [CoMET](https://arxiv.org/abs/2508.12104): 118M patients, Monte Carlo futures.
  - [ETHOS](https://arxiv.org/abs/2407.21124), [MOTOR](https://arxiv.org/abs/2301.03150), [Foresight](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11220626/) (precision@10 0.80–0.91).
  - [TwinWeaver](https://arxiv.org/abs/2601.20906) (Apache 2.0, C-index 0.672 vs 0.648).
  - [G-Transformer](https://arxiv.org/pdf/2406.05504.pdf) for counterfactual sepsis outcomes.
  - **The decisive caution is [TWICE](https://arxiv.org/abs/2611.27028).** AUROC was 0.836 across 19 ICU outcomes. But an *opposite* treatment moved its forecasts about as much as the correct one. The models learn who gets a treatment, not what the treatment does.
  - There is no prospective outcome evidence.
- **Feasibility.** Medium for forecasting: a ≤100M model on 1–2 GPUs trained on local OMOP/FHIR. **Low for counterfactuals as a clinical claim.**
- **Data.** 5+ years of local timelines. Strong pretrained weights are non-commercial, so train your own.
- **Regulation.** Risk ranking is IIa/IIb. Treatment counterfactuals are IIb or higher and would need causal validation that does not exist yet.
- **Risk.** Confident nonsense on interventions.
- **Demo.** A research-only "Traiettoria" panel on bed 7: 100 sampled 7-day futures for eGFR and the probability of dialysis, with a red "research, not for care" ribbon. The counterfactual toggle is disabled and the TWICE caveat shown. Revisit in 2028 with a causal validation study.

### 4.2 Multilingual patient and family communication (score 48: I4 F3 E4)

- **What.** Plain-Italian rewrite of discharge letters and consent explanations. Translation into the family's language with automatic back-translation. A per-language risk tier decides when a human mediator is mandatory. Live bedside speech translation (Canary for EU languages, LLM for the rest, text-to-speech).
- **Evidence.**
  - Plain-language rewriting moved reading level from grade 11 to 6.2 and understandability from 13% to 81%, but 39% of non-top ratings flagged a safety risk, mostly omissions ([Zaretsky 2024](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2815868)).
  - Machine-translated discharge sections with clinically significant errors, AI vs professional translators ([Martos 2025](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2839035)): Spanish 7% vs 7%, Chinese 52% vs 20%, Vietnamese 41% vs 14%, Somali 92% vs 13%.
  - Interpreters at admission and discharge were associated with 30-day readmission of 14.9% vs 24.3% in one study ([review](https://pmc.ncbi.nlm.nih.gov/articles/PMC10048935/)).
  - Quality for Arabic, Romanian, Albanian, Bengali and Wolof was **not verified**. Expect low-resource languages to be risky.
- **Feasibility.** Medium. SeamlessM4T is non-commercial and excluded.
- **Regulation.** Patient-facing, so Art. 50 transparency applies. Rewriting is likely non-device. Translating clinical instructions without review could be judged to influence treatment, so keep a human sign-off.
- **Demo.** Bed 7 discharge letter → plain Italian → Romanian, with a back-translation diff that highlights one dosing sentence whose meaning changed.

### 4.3 In-hospital trial matching (score 48: I3 F4 E4)

- **What.** Nightly screening of admitted patients against the hospital's open trials. Most relevant for IRCCS research hospitals.
- **Evidence.** [TrialGPT](https://arxiv.org/abs/2307.15051): >90% recall while screening <6% of the collection, 87.3% criterion accuracy, 42.6% less screening time.
- **Feasibility.** High.
- **Data.** Trial criteria from CTIS/ClinicalTrials.gov plus the record.
- **Regulation.** Research support, non-device. Ethics-committee and GDPR basis needed.
- **Demo.** "2 patients on Medicina 2 may be eligible for trial X", with criterion-by-criterion evidence.

### 4.4 Quiet second reader (score 45: I5 F3 E3)

- **What.** A Penda-style traffic light on every note or order set: green is silent, yellow is passive, red is interruptive. Red is allowed only if a deterministic rule co-fires.
- **Evidence.** [Penda AI Consult](https://arxiv.org/abs/2507.16947): −16% diagnostic and −13% treatment errors. [Goh 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11519755/) shows why it must be proactive rather than on-demand.
- **Feasibility.** Medium (GPU load on every note).
- **Regulation.** IIa/IIb.
- **Risk.** Alert fatigue.
- **Demo.** A note is signed with an unexplained hyponatraemia, and a yellow chip appears.

### 4.5 Alarm-burden analytics (score 36: I3 F3 E4)

- **What.** Measure monitor alarm burden per bed and per setting. Suggest per-patient threshold or lead changes for nurses to approve. **Do not suppress alarms automatically.**
- **Evidence.**
  - 88.8% of arrhythmia alarms were false positives, and most would have been resolved by viewing all 7 leads ([Drew 2014](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0110274)).
  - [PhysioNet 2015 challenge](https://physionet.org/content/challenge-2015/1.0.0/) (false-alarm rates up to 86%) and the [VTaC dataset](https://physionet.org/content/vtac/1.0/) (about 71% of VT alarms false).
  - Prospective 2024–26 AI suppression trials were **not verified**.
- **Feasibility.** Medium. Monitor gateway access is the bottleneck.
- **Regulation.** Analytics is non-device. Suppression would be IIb/III.
- **Demo.** A heat-map of alarms per bed per day, with "SpO2 probe-off alarms on bed 4: 63% of the unit's alarms".

### 4.6 Pre-admission intake agent with physician handoff (score 36: I4 F3 E3)

- **What.** A g-AMIE-style guardrailed agent takes history before elective admission or in an outpatient clinic. It gives no advice and hands a summary to a physician.
- **Evidence.**
  - [g-AMIE](https://arxiv.org/abs/2507.15743) beat NP/PA and PCP groups on history-taking and summaries across 60 scenarios.
  - [AMIE disease management](https://arxiv.org/abs/2503.06074): non-inferior to PCPs on management reasoning ([Google](https://research.google/blog/from-diagnosis-to-treatment-advancing-amie-for-longitudinal-disease-management/)).
  - [Multimodal AMIE](https://arxiv.org/abs/2505.04653).
  - These rely on frontier Gemini models, so open 26B performance will lag.
- **Regulation.** Patient-facing, so Art. 50 applies. If used for urgency triage, check AI Act Annex III (emergency triage) and MDR IIa/IIb.
- **Demo.** A pre-op questionnaire conversation in Italian → summary with red flags for the anaesthetist.

### 4.7 Multi-agent case conference with structured verification (score 27: I3 F3 E3)

- **What.** For hard cases only, a moderator escalates to 2–3 role agents (pharmacist, infectious disease, nephrology) plus a "devil's advocate" that must cite record evidence against the leading hypothesis.
- **Evidence.**
  - [MDAgents](https://arxiv.org/abs/2404.15155): adaptive routing, best on 7 of 10 benchmarks.
  - [MAI-DxO](https://arxiv.org/abs/2506.22405): 80–85.5% vs about 20% for generalist physicians on NEJM cases, with cost-aware test ordering.
  - Against: [MedAgentBoard](https://arxiv.org/abs/2505.12371) found no reliable gain over a strong single model.
  - [MedAgentAudit](https://arxiv.org/abs/2510.10185): agents restated their opening views in 98.4% of discussions, 28.8% of final answers rested on authority or majority vote, and a correct minority view was overridden in 5.1% of cases.
  - [Optimization Paradox](https://arxiv.org/abs/2506.06574): validate the whole system, not components.
- **Feasibility.** Medium, with 3–10× compute per case. Debate on small models amplifies false consensus.
- **Regulation.** IIb if it proposes diagnoses.
- **Demo.** The bed 7 "Second opinion" button produces a structured disagreement table, not a chat.

### 4.8 ECG-first multimodal fusion (score 27: I3 F3 E3)

- **What.** Late fusion of 12-lead ECG embeddings (ECG-FM signal or PULSE image), vitals and lab time series, MedGemma note and image features.
- **Evidence.**
  - Fused models beat single-source ones by 6–33% across 12 tasks ([HAIM](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9489871/)).
  - But time series carry most of the signal ([Heliyon 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10918115)).
  - ECG-FM: AUROC 0.996 for AF and 0.929 for LVEF ≤40%.
  - [PPG-GPT cardiac arrest](https://arxiv.org/abs/2502.08612): AUROC 0.79.
- **Feasibility.** Medium. Waveform access through Philips/GE/Dräger gateways is the bottleneck.
- **Regulation.** IIa–IIb. Prefer CE-cleared third-party ECG algorithms, as the plan says.
- **Demo.** A results-reader ECG card: "possible LV dysfunction (ECG-FM 0.81); no echo on record in 2 years → suggest echo (draft)". This links naturally to Loop Closer.

### 4.9 Clinician-personalised assistant (score 24: I3 F4 E2)

- **What.** Learns each clinician's note style and preferences from their own approved drafts, through retrieval few-shot examples or tiny per-user adapters, plus explicit preference memory ("I want potassium trends first").
- **Evidence.** Adapted LLM summaries were judged equivalent (45%) or superior (36%) to experts' ([Van Veen, Nature Med 2024](https://arxiv.org/abs/2309.07430)), but that is not per-clinician. **Per-clinician personalisation studies were not verified.**
- **Feasibility.** High.
- **Exclusivity.** Low: scribe vendors already do this.
- **Regulation.** Non-device for style. Preference memory must never change clinical thresholds.
- **Demo.** The same note drafted for Dr. Ferri (terse) and Prof. Rinaldi (narrative).

### Already in the plan (not re-ranked)

- Offline E4B tablets: confirmed feasible. Gemma 4 E4B runs at about 22–25 tok/s on 2026 flagship phones ([LiteRT-LM](https://developers.google.com/edge/litert-lm/models/gemma-4.md.txt)).
- **Re-validate the quantised build for safety.** In one study, 4-bit cut accuracy by up to 27% and safety refusals by 18–28% on some 7–8B models, while 8-bit stayed within about ±2% ([arXiv 2609.22216](https://arxiv.org/abs/2609.22216)).
- Edge evaluations of small medical LMs: [arXiv 2502.08954](https://arxiv.org/abs/2502.08954).
- Ambient physician scribe, deterioration watcher and portal-reply drafting are already planned. For portal replies, burden goes down but time saved is unproven ([Stanford](https://med.stanford.edu/news/all-news/2024/03/ai-patient-messages.html), [UCSD](https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2817615)).

---

## 5. Cross-cutting implications for the plan

1. **Make "omission" a first-class verifier check.** Every draft (scribe, discharge, med list, plain-language letter) is diffed against its sources for content that did not carry over. This is the single most repeated failure in the evidence.
2. **Background beats on-demand.** Prioritise #1–#4 and #7 over more chat features. They are proactive, evidence-backed and mostly low-class.
3. **Build Italian evaluation assets now.** They are the moat, and every module needs them:
   - Italian MEDEC-style chart-error set
   - Italian med-rec scans set
   - Italian ward speech set
   - PDTA vignette suites
   - Italian rubric set for the judge model
4. **Keep a second model validated.** Because of the HAI-DEF termination and remote-restriction clauses, every device module should pass its gates on Gemma 4 + LoRA too.
5. **Write the change-control plan into the first technical file.** MDCG 2025-6 makes continual learning (#12) and pathway updates (#4) possible without re-certification, but only if pre-specified.
6. **Revised regulatory clock.** MDR devices: AI Act high-risk duties from 2 Aug 2028. Annex III systems (e.g. triage): 2 Dec 2027. Use the Omnibus's extension of real-world testing (Art. 60) to MDR products for prospective shadow studies.

## 6. Known gaps in this research (follow-up search needed)

- Prospective AI alarm-suppression trials, 2024–26.
- Learning-gain RCTs for LLM virtual patients; CRAFT-MD figures.
- Per-clinician personalisation studies.
- Translation quality for Arabic, Romanian, Albanian, Bengali, Wolof and Ukrainian.
- Italian clinical ASR benchmarks.
- Nurse handover AI; bedside patient companions.
- Hospital RPA outcomes.
- Infection-control and antimicrobial-stewardship AI; fall and pressure-ulcer ambient sensing.
- Epic and Google agent announcements; DRG coding in Europe.
- The primary journal pages for MedGemma (*Nature Medicine*), AMIE (*Nature*), MAI-DxO (*Science*) and MedAgentBench (*NEJM AI*), all reported only by secondary sources.
- The Alessandria (Italy) guideline-conformance study.
- Whether dematerialised prescriptions are available as a data feed.
