# 03 — Where hospital staff lose time and where harm happens: a role-by-role evidence map

*Research note, 12 Dec 2026. Goal: find the highest-value features that nobody serves well, for every staff role Corsia targets, with an Italy-first lens. Companion to [02-frontier-capabilities.md](02-frontier-capabilities.md). Features here that overlap with 02 are cross-referenced.*

*Method and limits: one direct sweep of Italian and EU sources, plus three parallel literature sweeps (physicians; nursing, pharmacy, lab and infection control; operations, admin and patients). The shared web-search budget ran out partway through. For the rest of the work only known URLs could be opened (Europe PMC, PMC, ECDC, ministry and regional PDFs). How to read it:*
- *Every number has a link that was seen in a search result or opened during this research.*
- ***(unverified)*** *means the claim could not be confirmed from a source in this session.*
- ***(estimate)*** *means it is our own reasoning or arithmetic.*
- ***(from memory)*** *means general knowledge that should be checked before external use.*
- *The "Existing products" column is mostly market knowledge, not checked against vendor pages. Treat it as (unverified) unless it carries a link.*
- *Pilot targets in §4 ("Pilot KPI and proposed target") are our proposals, not results anyone has achieved.*
- *Fact-check pass, 12 Dec 2026 (docs/fact-check PR): the decree DM 23/10/2025 (GU n. 286 of 10/12/2025), the PoliMi shadow-AI figures, the SIMEU–SIMI 15% figure and the 39.1% follow-up figure were re-opened and corrected where needed. Inline notes marked "Fact-check:" record what changed.*
- *Check full texts before quoting any figure to investors, customers or a notified body.*

---

## 0. Bottom line

1. **Italy has a hard deadline that nobody is tooled for: SDO coding moves from ICD-9-CM 2007 to ICD-10-IM + CIPI for every discharge from 1 Jan 2027** ([DM Salute 23/10/2025, GU 286 of 10/12/2025](https://www.mefop.it/cms/doc/29766/dm-salute-23-ottobre-2025.pdf)). That is 20 days away. Fact-check: the decree text (Art. 1) confirms ICD-10-IM and CIPI (2025 versions) from 1 Jan 2027 for the SDO and the other national health information flows, replacing ICD-9-CM; Art. 3 set a first trial phase in 2025 on a sample of facilities and a second phase from 1 Jan to 31 Dec 2026 extending to all public and accredited private facilities; Art. 4 provides bidirectional ICD-9-CM ↔ ICD-10-IM/CIPI transcoding tables for compatibility with DRG v24. Today, regional audits already change roughly 1 in 5 audited SDOs ([Piemonte 2023: 15,348 of 80,888](https://www.regione.piemonte.it/governo/bollettino/abbonati/2023/29/attach/dda1410001456_11200.pdf); [Emilia-Romagna: 20.28% of checks](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/presentazione-incontro-15-dicembre-2025-controlli-sanitari-lf-pub.pdf)). That is before anyone has to learn a new classification. **This is the most time-boxed, non-device, revenue-linked wedge in the whole plan.**
2. **The Italian ED crisis is really a discharge crisis.** In a Nov 2026 snapshot, 62% of EDs had patients waiting more than 24 h for a bed and 43% more than 48 h. In the same one-day snapshot (noon, 16 Nov 2026), 15% of patients admitted to general-medicine wards were still occupying a bed because no suitable community placement could be found ([SIMEU–SIMI via Sole 24 Ore](https://en.ilsole24ore.com/radiocor/nRC_19.11.2026_12.58_374)). Features that start "dimissione protetta" paperwork on day 1 pay back in the ED.
3. **Nurses are the scarcest resource, and AI vendors mostly ignore them.** Italy is short about 65,000 nurses. It has 6.5 nurses per 1,000 inhabitants against an EU average of 8.4, and a nurse-to-doctor ratio of 1.5 against the OECD's 2.7 ([OCPI Cattolica](https://osservatoriocpi.unicatt.it/pubblicazioni/2025/infermieri-l-anello-critico-della-sanita.html), [FNOPI–Sant'Anna report](https://www.sanitainformazione.it/wp-content/uploads/2025/05/Rapporto-FNOPI-S.ANNA-ok.pdf)). Each extra patient per nurse raises the odds of death by 7% ([Aiken, Lancet 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4035380/)). Documentation takes 35% of nursing time ([Hendrich 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC3037121/)).
4. **Ambient scribes for doctors are crowded and their measured gains are modest.** In an RCT, Nabla cut time-in-note about 9.5% more than control, DAX's effect was not significant, and burnout improved about 7% ([UCLA / NEJM AI](https://www.uclahealth.org/news/release/ucla-study-finds-ai-scribes-may-reduce-documentation-time)). A scribe is table stakes, not the wedge. The empty space is **multi-patient inpatient work in Italian**: handover, discharge letters, reconciliation, SDO coding and loop-closing.
5. **Shadow AI is already in Italian hospitals.** In the last year 61% of specialists and 37% of nurses used generative AI, "almost always generalist platforms not designed for healthcare" ([Osservatorio Sanità Digitale PoliMi, May 2026](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf)). A governed, on-prem alternative is a pitch to the DPO and CISO, not only to clinicians.
6. **Infection and AMR are an Italian outlier with almost no automation.** HAI prevalence in Italy is an estimated 9.8%, against 7.1% across the EU/EEA. 44.7% of Italian inpatients are on antimicrobials, against 35.5%. Italy did not even report automated-surveillance variables to the ECDC survey ([ECDC PPS 2022–23](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)). About a third of EU deaths attributable to AMR occur in Italy ([Cassini, Lancet ID](https://pmc.ncbi.nlm.nih.gov/articles/PMC6300481/)).
7. **US flow, coding and patient-engagement vendors appear absent from Italy.** No Italian presence was found for Qventus, LeanTaaS, CodaMetrix, Fathom, Nym or Hippocratic AI (search-based, **(unverified)** beyond their own sites). Detection AI in radiology (Aidoc, Lunit, Gleamer, Annalise) is the one crowded clinical-AI segment in the EU.

---

## 1. Italy/EU facts that change the priority order

| Fact | Evidence | Why it matters for Corsia |
|---|---|---|
| **ICD-9-CM 2007 → ICD-10-IM + CIPI becomes mandatory for every SDO from 1 Jan 2027**, and for all national flows (SDO, EMUR-PS, SISM, SIND, ADI, hospice and others). It has been the same classification "after 18 years". The DRG v24 grouper stays valid through 2027 via the ministry's bidirectional transcoding tables. A new It.DRG system follows: "2029 (?)" on a regional slide, no official date. | Decree [DM 23/10/2025](https://www.mefop.it/cms/doc/29766/dm-salute-23-ottobre-2025.pdf), art. 1–4. [Emilia-Romagna SDO briefing, 3 Mar 2026](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/progetto-nsis-class-per-flusso-sdo-marzo-2026.pdf) ("dai dimessi del 1 gennaio 2027 … tutte le SDO in ICD-10-IM e CIPI"; the DRG 24 grouper is valid all of 2027). [RER regulatory context deck](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/1-contesto-normativo-barbagallo.pdf). [RER ICD-10-IM training deck](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/3-introduzione-icd10-im-cipi-guerzoni.pdf): about 12,031 codifying codes, plus dagger/asterisk rules (3,735 "possible dagger" codes and 431 asterisk codes). [RER SDO 2026-27 slides](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/4-sdo-2026-2027-lanciotti.pdf). | Every coding office and every discharging physician must learn two new classifications at once. Training is cascade-style webinars (at most 150 people per edition), and even a leading region is building its own coding app during the trial. No Italian AI coding product was found **(unverified)**. |
| **Regional SDO audits already change about 20% of the records they check.** By law at least 10% of records must be checked. | [Piemonte 2023](https://www.regione.piemonte.it/governo/bollettino/abbonati/2023/29/attach/dda1410001456_11200.pdf): 15,348 of 80,888 audited SDOs changed (about 19%). [Emilia-Romagna](https://salute.regione.emilia-romagna.it/siseps/sanita/sdo/files/presentazione-incontro-15-dicembre-2025-controlli-sanitari-lf-pub.pdf): ICD-9-CM codes changed in 20.28% of 2021 checks; in 2025, 21% of admissions were checked (15% public, 33% private). | Audit changes are money, either clawbacks or under-coding. Private accredited hospitals, which are Corsia's planned first customers, face the heaviest checks. |
| **ED boarding is extreme.** May 2026 SIMEU survey (about 3M visits): 70% of EDs board patients daily; the average wait for a medical bed is about 23 h. Only 11% of EDs have enough doctors without outside help, and 29% still use agency doctors. Nov 2026 SIMEU–SIMI snapshot (about 2M visits a year): 62% of EDs had patients waiting more than 24 h, 43% more than 48 h, and 44% had 10 or more boarders. | [Quotidiano Sanità, 7 May 2026](https://www.quotidianosanita.it/uncategorized/ps-al-limite-solo-l11-ha-un-organico-medico-sufficiente-lindagine-istantanea-simeu/); [Sole 24 Ore Radiocor, 19 Nov 2026](https://en.ilsole24ore.com/radiocor/nRC_19.11.2026_12.58_374). About 3,500 of roughly 9,000 needed ED doctors are missing ([SIMEU 2025 via QS](https://www.quotidianosanita.it/lavoro-e-professioni/emergenza-pronto-soccorso-in-italia-mancano-almeno-medici-il-dei-turni-scoperto-l-indagine-della-simeu/)). Harm: in three EDs in South West England, each extra 4 h of boarding for admitted medical patients was associated with 8.4% higher odds of 30-day death ([Bath/EMJ](https://researchportal.bath.ac.uk/en/publications/medical-patient-boarding-in-the-emergency-department-as-a-source-/); observational, relative odds. Fact-check: the Bath page returned 403; attribution to Howlett et al., EMJ, comes from search summaries, and one commentary links the figure to a national ONS analysis instead, so check the paper before quoting). Italy: boarder mortality reportedly rises from 2.5% to 4.5% beyond 12 h ([Unione Sarda](https://www.unionesarda.it/news/italia/pazienti-fermi-al-pronto-soccorso-aumentano-complicanze-e-mortalita-f3i4vqhg); primary study not named, **(unverified)**). | Boarders are inpatients with nobody clearly watching them. Upstream, the cause is ward beds blocked by difficult discharges. |
| **Nurse shortage.** About 65,000 nurses are missing (attributed variously to Ragioneria dello Stato, AGENAS and Corte dei conti). Applications per nursing-degree place fell to 1.04 in 2024–25. RN4CAST Italy found about 9.5 patients per nurse and more than 40% of required care left undone. | [OCPI Cattolica 2025](https://osservatoriocpi.unicatt.it/pubblicazioni/2025/infermieri-l-anello-critico-della-sanita.html); [Camera hearing memo](https://documenti.camera.it/leg19/documentiAcquisiti/COM12/Audizioni/leg19.com12.Audizioni.Memoria.PUBBLICO.ideGes.53306.09-01-2025-16-07-24.878.pdf); [Sasso et al. 2017, RN4CAST Italy](https://hull-repository.worktribe.com/output/441013/the-general-results-of-the-rn4cast-survey-in-italy) (which ward types the 9.5 ratio covers is unconfirmed). Hospitals are hiring more foreign nurses ([Il Fatto Quotidiano](https://www.ilfattoquotidiano.it/2025/05/12/italia-mancano-65mila-infermieri-stranieri-aumentati-dimissioni-volontarie-expat/7984585/)). | Italy has proportionally more doctors and fewer nurses than its peers. Nurse time is what to save. Foreign-trained nurses also need Italian-language protocol support. |
| **Doctors are leaving the SSN.** 2025 saw 3,767 voluntary resignations against 2,876 retirements: 43 resignations per 100 permanent hires. In a Feb 2025 Anaao survey in Lombardy (n=1,369), 26% intended to leave within 12 months. In the Anaao–SWG national survey, 96.5% report excessive workload (year unconfirmed). "Carichi burocratici insostenibili" (unbearable paperwork) is among the stated causes. FADOI: 58% of internal-medicine wards are overbooked, and about half of doctors and nurses are burned out. | [LaPresse, 2 Oct 2026](https://www.lapresse.it/salute/sanita/2026/10/02/lesodo-dei-medici-ospedalieri-nel-2025-piu-dimissioni-volontarie-che-pensionamenti/); [Il Giorno](https://www.ilgiorno.it/cronaca/sanita-medici-lombardia-ubt45v75); [QS Anaao congress](https://www.quotidianosanita.it/lavoro-e-professioni/congresso-anaao-faticosa-peggiorata-e-mal-retribuita-la-survey-del-sindacato-sulla-vita-in-corsia-dei-medici/); [Avvenire on FADOI](https://www.avvenire.it/attualita/medicina-interna-sovraccarico-nel-58-dei-reparti_92120); [QS on FADOI](https://www.quotidianosanita.it/lavoro-e-professioni/congresso-fadoi-met-di-medici-e-infermieri-in-burnout-e-uno-su-due-pensa-di-licenziarsi/) | Retention is a board-level KPI. Relief from paperwork is a retention argument, not only a productivity one. |
| **Shadow AI.** Generative AI was used in the last year by 61% of specialists (+35 points), 61% of GPs and 37% of nurses, almost always on generalist platforms. Diagnostic-support AI is deployed in 11% of organisations but used by 34% of specialists. Only 17% of doctors can recognise AI-generated content. 63% of specialists see regulation and liability as critical. AI is now a strategic priority for 71% of health organisations (+8). | [PoliMi press release, 26 May 2026](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf). Fact-check: figures confirmed in the press release ("il 61% dei medici specialisti (35 punti in più rispetto al 2025), il 61% dei Medici di Medicina Generale (+15 punti) e il 37% degli infermieri (+18 punti)"; "piattaforme generaliste, non progettate per l'uso sanitario"). The 17% refers to recognising content "manipolati o generati tramite AI". The release does not say what was typed into these tools. | Patient data may already be going into consumer chatbots **(estimate, not stated by the source)**. "Replace shadow AI with a governed on-prem assistant" is a DPO-friendly opening line. |
| **Electronic records exist, but are not used or integrated.** 82% of organisations have an active electronic clinical record (CCE), yet only 63% of specialists use it (77% in public hospitals) and 47% of nurses. 48% of specialists and 30% of nurses have accessed the FSE (Italy's national electronic health record), but only 30% and 20% respectively through hospital tools. Lack of CCE–FSE integration is a main barrier. No region exposes all 20 FSE document types required by DM 7/9/2023 (Gimbe, per [Domani](https://www.editorialedomani.it/fatti/fascicolo-sanitario-elettronico-scadenza-dopo-20-anni-ancora-incompiuto-y0prytg3)). Digital-health spend was €2.7bn in 2025 (+9%). 33% of public organisations fear cuts after the PNRR (EU recovery-fund) money ends. | [PoliMi 2026](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf) | The outside history (GP letters, prior discharges, outpatient reports) is still not in front of the admitting doctor. Post-PNRR budget anxiety means pricing has to be tied to measurable savings. |
| **Patients: low health literacy.** HLS19 found 58% of Italians with limited health literacy (23% inadequate + 35% problematic), against 45% across 17 countries. | [Quotidiano Sanità](https://www.quotidianosanita.it/?p=112189) | Discharge instructions need rewriting at a simpler reading level and in patients' own languages. |
| **Quality and safety reporting is manual and thin.** 2024: 1,126 sentinel events reported and 986 validated, 94% from spontaneous reports. That is against roughly 8M admissions **(estimate)**, which suggests heavy under-reporting. An Italian record review found adverse events in 5.2% of admissions, 56.7% of them preventable. PNE 2026 covers 233 indicators across 1,066 hospitals. | [Ministero della Salute, Report Eventi Sentinella 2024](https://www.salute.gov.it/new/sites/default/files/2025-08/Report%20ES%202024%20%281%29%20%281%29%20%281%29.pdf); [Tartaglia et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC4155122/); [Teleborsa on PNE 2026](https://www.teleborsa.it/News/2026/12/02/sanita-nel-2025-migliora-la-qualita-delle-cure-negli-ospedali-italiani-245.html); [Lazio SIRES manual (manual forms)](https://www.regione.lazio.it/sites/default/files/2025-11/Manuale-Classificazione-Eventi-Alimentazione-SIRES-Eventi-13-11-2025.pdf) | Risk managers have legal duties under the Gelli-Bianco law (24/2017, **(from memory)**) but no detection tooling. |

**Other Italy specifics, less well sourced:**
- **Handover culture.** Nursing *consegne* are usually verbal, in the nurses' station or at the bedside, sometimes backed by a paper or Word notebook. Medical handover is mostly unstructured. No Italian time-motion data on handover length was found **(unverified)**. Ward experience puts it at roughly 20–45 min per shift change per ward **(estimate)**. Structured handover works: I-PASS cut medical errors 23% and preventable adverse events 30% ([PSNet](https://psnet.ahrq.gov/issue/changes-medical-errors-after-implementation-handoff-program)).
- **Language.**
  - Clinical text and speech must be in Italian. Regional dialect, Italian-English code-switching and Latin abbreviations ("die", "bid", "sec. schema") are common **(from memory)**.
  - Many patients do not speak Italian well; Arabic, Romanian, Albanian and Chinese are common.
  - The foreign-trained nursing workforce is growing, so staff need language support too.
  - 02-frontier found no Italian clinical-speech benchmark, and MedASR appears English-only.
- **Triage.** The 2019 national guidelines replaced colour codes with a **numeric 5-level code** (1–5) and require periodic re-triage of waiting patients. Regions are implementing them at different speeds **(from memory, verify)**. No triage decision-support tool has been validated for the Italian system. ESI mistriage in the US is 32.2% (3.3% under-triage, 28.9% over-triage) ([Sax 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10024207/)).
- **Regional differences.**
  - SDO audit intensity varies by region, as does how much of the FSE each region exposes.
  - The South is losing doctors fastest ([Sole 24 Ore headline](https://en.ilsole24ore.com/art/la-grande-fuga-medici-sanita-pubblica-piu-dimissioni-che-pensionamento-e-sud-si-svuota-AJF6OXWB)).
  - Plan for region-specific rule packs: SDO controls, COT referral forms, regional FSE gateways and regional incident forms.
- **Procurement.**
  - Public hospitals buy through regional central purchasing bodies, Consip and MePA.
  - Under the 2023 procurement code (D.Lgs. 36/2023), services below about €140k can be awarded directly **(from memory, verify with counsel)**.
  - Cloud services sold to public bodies need national cybersecurity agency (ACN) qualification **(from memory)**. That is a point in favour of on-prem.
  - Private accredited groups decide faster and face the heaviest SDO audits (33% of their admissions checked in Emilia-Romagna), which supports private hospitals as the first customers.

---

## 2. Role-by-role map

Columns: **Evidence** is quantified, with source. **AI** is what AI could do. **Covered by** is existing products. **Unmet** answers whether the need is unserved in Italy or the EU.

### 2.1 Hospitalist / internist (ward physician)

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Indirect work crowds out the bedside | 17% of the day in direct patient contact, 64% in indirect care ([Tipping 2010](https://www.mdedge.com/content/hospitalist-time-motion-study)). About 4 h a day (33%) in the electronic record at about 17 patients ([SHM abstract](https://shmabstracts.org/abstract/hospitalists-and-the-electronic-medical-record/)). Outpatient comparison: 2 h of record work per 1 h of face time ([Sinsky 2016](https://pubmed.ncbi.nlm.nih.gov/27595430/)) | Multi-patient ward-round capture into Italian progress notes | DAX/Dragon Copilot, Abridge, Nabla, Tandem, Heidi: outpatient-first, modest RCT gains ([UCLA RCT](https://www.uclahealth.org/news/release/ucla-study-finds-ai-scribes-may-reduce-documentation-time)) | Partly. The inpatient, Italian, on-prem version is thin |
| Discharge letters late or incomplete | Summary available at the first follow-up visit in only 12–34% of cases; pending test results missing in 33–63% ([Kripalani 2007](https://psnet.ahrq.gov/issue/deficits-communication-and-information-transfer-between-hospital-based-and-primary-care)) | Draft the *lettera di dimissione* from the whole stay, with a pending-results section | Epic generative drafting is US-centric; little in Italian systems **(unverified)** | **Yes** |
| Medication history errors at admission | Errors in up to 67% of admissions, 11–59% of them clinically important ([Tam 2005](https://europepmc.org/article/MED/16129874)) | Assemble outside medications from FSE, GP letters and pill-box photos | Reconciliation modules in US EHRs; nothing for Italian sources | **Yes** |
| Diagnostic error and missed deterioration | 23% of inpatients who were transferred to ICU or died had a diagnostic error ([Auerbach 2024](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2813854)). Epic Sepsis Model missed 67% of sepsis cases (AUROC 0.63) ([Wong 2021](https://europepmc.org/article/MED/34152373)) | Pending-test tracker, "what changed" brief, deterministic NEWS2 | Vendor sepsis alerts, poorly validated | **Yes** (needs certification) |
| Handover to night and weekend cover; overload | I-PASS: −23% errors, −30% preventable adverse events ([PSNet](https://psnet.ahrq.gov/issue/changes-medical-errors-after-implementation-handoff-program)). 58% of Italian internal-medicine wards overbooked ([Avvenire/FADOI](https://www.avvenire.it/attualita/medicina-interna-sovraccarico-nel-58-dei-reparti_92120)) | I-PASS sheet auto-built from the chart | No Italian product found **(unverified)** | **Yes** |

### 2.2 Surgeon

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Same-day cancellations and lost OR time | Cancellations 13.0–16.2% without a pre-op clinic vs 5.3–8.4% with one ([Ferschl 2005](https://europepmc.org/article/MED/16192779)). OR time costs about $36–37 per minute ([Childers 2018](https://europepmc.org/article/MED/29490366)) | Pre-op readiness agent covering consent, labs, anticoagulant stop and fasting | LeanTaaS iQueue and Qventus (US scheduling) **(unverified)** | **Yes** in Italy |
| Never events (wrong site, retained items) | Wrong-site surgery in 1 in 112,994 operations; the Universal Protocol would have prevented 62% ([Kwaan 2006](https://europepmc.org/article/MED/16618892)). Retained items: risk 8.8× higher in emergency surgery ([Gawande 2003](https://europepmc.org/article/MED/12529464)) | Cross-check consent, imaging laterality and the operating list | RFID sponge counting (hardware) | Partly |
| WHO checklist done as a formality | The checklist cut deaths from 1.5% to 0.8% and complications from 11% to 7% ([Haynes 2009](https://europepmc.org/article/MED/19144931)). Real-world compliance figures not sourced **(unverified)** | Voice-led, pre-filled checklist with logging | Few **(unverified)** | **Yes** |
| Perioperative adverse events | 39.6% of in-hospital adverse events are operation-related ([de Vries 2008](https://europepmc.org/article/MED/18519629)) | Post-op deterioration watch; failure-to-rescue review drafts | Generic early-warning scores | **Yes** |
| Operative notes, letters, burnout | 40% of surgeons burned out, median 60 h a week ([Shanafelt 2009](https://europepmc.org/article/MED/19730177)). Time spent on operative notes **(unverified)** | Dictation to structured operative note, then discharge letter, then CIPI codes | General scribes, little built for the OR | **Yes** |

### 2.3 Anaesthetist

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Perioperative medication errors | 5.3% of drug administrations involve an error or adverse drug event; 79.3% preventable ([Nanji 2016](https://europepmc.org/article/MED/26501385)) | Dose, allergy and label cross-check | Barcode syringe systems, anaesthesia information systems | Partly |
| Pre-op assessment workload | A pre-op clinic roughly halves cancellations ([Ferschl](https://europepmc.org/article/MED/16192779)). Minutes per assessment **(unverified)** | Chart summary, draft ASA class, triage of who needs a visit | US patient questionnaires | **Yes** |
| Intraoperative handover | Complete handover of anaesthesia care: +6.8% absolute risk of death, readmission or major complication ([Jones, JAMA 2018](https://europepmc.org/article/MED/29318277)) | Structured OR → PACU → ICU handover drafted from the anaesthesia record | Little found | **Yes** |
| Burnout and staffing | 59.2% at high risk of burnout ([Afonso 2021](https://europepmc.org/article/MED/33667293)). Italian shortage figures (SIAARTI/AAROI) **(unverified)** | Strip out clerical load | None specific | **Yes** |
| Anaesthesia record keeping | No source **(unverified)** | Auto-charting from monitors plus voice | Dräger, Philips, Epic Anesthesia | Partly |

### 2.4 ED doctor and triage nurse

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Boarding: inpatients held in the ED | See §1: 70% of EDs board daily, average 23 h, 43% with waits over 48 h. Boarding consumes 30–40% of ED resources ([SIMEU via QS](https://www.quotidianosanita.it/lavoro-e-professioni/emergenza-pronto-soccorso-in-italia-mancano-almeno-medici-il-dei-turni-scoperto-l-indagine-della-simeu/)). One extra death per 82 admitted patients delayed beyond 6–8 h ([Jones, EMJ 2022](https://europepmc.org/article/MED/35042695)) | Deterministic re-checks on boarders; admission-ready summary for the ward | Command centres show capacity, not how sick each boarder is | **Yes** |
| Record-keeping burden | 43% of time on data entry vs 28% on direct care; about 4,000 clicks per 10 h shift (extrapolated) ([Hill 2013](https://ajemjournal.com/article/S0735-67571300405-1/fulltext)) | ED scribe plus discharge drafting | DAX and Abridge ED modes; Heidi and Tandem (EU) | Partly |
| Interruptions | ED physicians: 7.9 interruptions per hour; the prescribing-error rate was 2.82× higher when interrupted while prescribing (rate ratio, 95% CI 1.23–6.49; 36 physicians, Australia; fact-check: v0.1 said "clinical error risk") ([Westbrook 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6204927/)) | "Where was I" resumption; instant patient recap | None | **Yes** |
| Mistriage, waiting-room deterioration (triage nurse) | ESI mistriage 32.2% ([Sax 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10024207/)). Triage sensitivity for sepsis 36–74% ([Hinson 2019](https://europepmc.org/article/MED/30470513)) | Acuity suggestion for the Italian 5-code system; re-triage timers | Corti, Infermedica, KATE (US ESI). Nothing validated for Italian triage | **Yes**, but likely MDR class IIb |
| Diagnostic error; violence | Misdiagnosis in 5.7% of ED visits, harm in 1 in 350 patients ([AHRQ via PSNet](https://psnet.ahrq.gov/issue/diagnostic-errors-emergency-department-systematic-review); method disputed by [ACEP](https://acepnow.com/article/an-incorrect-report-on-emergency-department-diagnostic-errors)). Assaults named a top problem by 19% of EDs ([Sky TG24/SIMEU](https://tg24.sky.it/salute-e-benessere/2024/11/08/pronto-soccorso-italia-report-simeu-2024)) | Safety-netting at discharge; status updates to families (see 2.16) | Isabel and others, not integrated | **Yes** |

### 2.5 Ward nurse

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Documentation | 35.3% of nursing time (147.5 min per shift) vs 7.2% on assessment and vitals; 3 miles walked per day shift ([Hendrich 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC3037121/)). Most health IT *increased* nursing documentation time ([review](https://pubmed.ncbi.nlm.nih.gov/32159770/)) | Italian voice to structured nursing notes, care plan and handover | Flowsheet templates; DAX is physician-first and English-first | **Yes** |
| Understaffing leading to missed care | +7% odds of death per extra patient per nurse ([Aiken 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4035380/)). Italy: about 9.5 patients per nurse; more than 40% of required care missed ([Sasso 2017](https://hull-repository.worktribe.com/output/441013/the-general-results-of-the-rn4cast-survey-in-italy)) | Risk-ordered worklist; flag care left undone | Rostering tools (UKG, Allocate) do not cover missed care | **Yes** |
| Interruptions during medication rounds | Each interruption: +12.7% clinical errors ([Westbrook 2010](https://pubmed.ncbi.nlm.nih.gov/20421552/)). 99% of medication events interrupted, mostly by other nurses ([Johnson 2017](https://pubmed.ncbi.nlm.nih.gov/28544351/)) | "Ask the ward" assistant for protocols, dilutions, "where is X" and lab status | None | **Yes** |
| Medication administration errors | Median 20.1% of doses; 53.3% for IV doses ([Keers 2013](https://psnet.ahrq.gov/issue/prevalence-and-nature-medication-administration-errors-health-care-settings-systematic-review)) | Bedside rights check, dilution and compatibility help | Barcode administration, cabinets, smart pumps; low uptake in Italy **(unverified)** | Partly |
| Handover (*consegne*); burnout | Duration **(estimate, §1)**. 60% at risk of burnout (FNOPI headline, method **(unverified)**, [QS](https://www.quotidianosanita.it/?p=137984)) | Auto-drafted *consegne* | None in Italian | **Yes** |

### 2.6 ICU nurse

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Alarm fatigue | 72–99% of alarms false or non-actionable ([NCBI](https://www.ncbi.nlm.nih.gov/books/NBK555522/)). 187 audible alarms per bed per day; 88.8% of arrhythmia alarms false ([Drew 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4206416/)) | Contextual alarm triage that works across monitor vendors | Philips, GE, Masimo; Ascom and Capsule middleware. Each tied to its own vendor and costly | Partly |
| Flowsheet burden | 633–689 manual flowsheet entries per 12 h shift; devices stream only 5–20% ([AMIA 2018](https://pubmed.ncbi.nlm.nih.gov/30815074/)). About 17.5% of the shift in the electronic record ([Khan](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi.dedup.....63fbb97e51d6f890bf3b2b80f2fcf512)) | Device auto-charting with validation; draft shift summary | ICU information systems (Philips ICCA, GE, Dräger, Dedalus/GPI); integration patchy | **Yes** for narrative |
| Pressure injuries | 26.6% prevalence, 16.2% acquired in the ICU ([DecubICUs](https://www.doi.org/10.1007/s00134-020-06234-9)) | Dynamic risk scoring; wound photo staging (MedGemma imaging) | Swift, Tissue Analytics (North America) | **Yes** in the EU |
| ICU infections and antimicrobial pressure | 20.5% of ICU patients have an HAI; 59.5% are on antimicrobials ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Line and ventilator bundle compliance watch | Vendor dashboards | Partly |
| Burnout | 44% high burnout ([Papazian 2023](https://www.doi.org/10.1007/s00134-023-07025-8)) | Relief across alarms, documentation and handover | None | **Yes** |

### 2.7 Hospital pharmacist

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Admission medication reconciliation | 27–54% of patients have at least one history error ([Tam, CMAJ](https://www.cmaj.ca/content/173/5/510)). Electronic reconciliation cut unintentional discrepancies 45% ([Mekonnen 2016](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4994239/)) | Best possible medication history from FSE, letters and photos | US EHR modules, DrFirst; nothing for Italian sources | **Yes** |
| Antimicrobial stewardship | 44.7% of Italian inpatients on antimicrobials (EU 35.5%). Surgical prophylaxis runs more than a day in 48.3% of cases. 81.7% of prescriptions never changed. Median stewardship staffing 0.18 FTE per 250 beds ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Review queue (prophylaxis over 24 h, IV-to-oral switch, de-escalation) with draft advice notes | TheraDoc, Sentri7, VigiLanz, Epic: US-centric | **Yes** |
| Drug shortages | 95% of 1,497 EU hospital pharmacists call shortages a major problem ([EAHP via Pharm J](https://pharmaceutical-journal.com/article/news/medicines-shortages-experienced-by-95-of-hospital-pharmacists-across-europe-survey-finds)). Median 109 min per pharmacist per week ([Belgium](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5370124/)). AIFA calls shortages a "stable component" ([AIFA 2026](https://www.aifa.gov.it/documents/20142/3346516/Dossier_AIFA_carenze_medicinali_28.09.2026.pdf)) | Alternatives, dose conversions, ward notices, monitoring AIFA lists | Spreadsheets and email | **Yes** |
| Order verification load | Verification errors rise from 2.58 to 11.11 per 100 shifts as orders go from 100–200 to more than 400 per shift ([PSNet](https://psnet.ahrq.gov/issue/frequency-and-risk-factors-medication-errors-pharmacists-during-order-verification-tertiary)) | Risk-ranked verification queue | Sentri7, VigiLanz | Partly |
| IV preparation and administration errors | Wrong rate accounts for 57.9% of IV administration errors ([EJHP](https://ejhp.bmj.com/content/27/1/3.info)) | Rate and compatibility checks | Smart pumps (BD, Baxter, ICU Medical) | Partly |

### 2.8 Radiologist

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Missed findings | 3–5% day-to-day error rate ([Brady 2017](https://insightsimaging.springeropen.com/counter/pdf/10.1007/s13244-016-0534-1.pdf)) | Second-reader detection | Aidoc, Annalise, Lunit, Qure.ai, Gleamer (fracture sensitivity 64.8% → 75.2%, [Radiology](https://pubs.rsna.org/doi/10.1148/radiol.210937)) | **Well covered** |
| Volume outpacing staff | Images per minute rose from 2.9 to 16.1 ([Applied Radiology](https://appliedradiology.com/articles/the-radiologist-s-gerbil-wheel-interpreting-images-every-3-4-seconds-eight-hours-a-day-at-mayo-clinic)). UK shortfall 30% ([RCR 2024](https://www.rcr.ac.uk/news-policy/latest-updates/2024-workforce-census-reports-lay-bare-the-challenges-facing-radiology-and-clinical-oncology/)). Italian figures **(unverified)** | Worklist triage | MASAI: −44% screen-reading workload ([Lancet Digit Health](https://pubmed.ncbi.nlm.nih.gov/39904652/)) | Covered for screening and urgent findings |
| Incidental findings never followed up | In one US tertiary centre (Hansra et al., J Am Coll Radiol 2021;18:233–239; CT reports over 6 months with recommendations for additional imaging of incidental findings), adherence was 39.1% overall and 56.8% when the patient had a same-institution PCP ([PubMed 32857982](https://pubmed.ncbi.nlm.nih.gov/32857982/); [Radiology Business](https://radiologybusiness.com/topics/health-it/enterprise-imaging/primary-care-outpatient-providers-radiologist-incidental-findings)). Fact-check: abstract confirmed via Europe PMC; single US centre, so not an Italian rate | Extract, track and remind the ward doctor or GP | Some US tools **(unverified)** | **Yes** |
| Report writing in Italian | Generative draft reports: +15.5% efficiency (nonrandomised, [JAMA Netw Open via AuntMinnie](https://www.auntminnie.com/clinical-news/digital-x-ray/article/15747787/ai-model-saves-time-in-live-radiology-clinical-practice-setting)) | Draft impression in Italian | Rad AI (English) | **Yes** for Italian |
| Inappropriate requests; burnout | 49% burned out ([Radiology Business](https://radiologybusiness.com/topics/healthcare-management/leadership/radiologists-burn-out-medscape-radiology-physician)). Italian low-value share **(unverified)** | Appropriateness check at order entry | ACR Select (US) | **Yes** |

### 2.9 Lab and microbiology

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Pre-analytical errors | 46–68% of lab errors happen before testing ([Plebani 2006](https://pubmed.ncbi.nlm.nih.gov/16729864/)) | Guidance at collection; wrong-blood-in-tube checks | Lab information system rules, tube tracking | Partly |
| Haemolysis | 17% of ED samples vs 8.1% in ICU ([PubMed 40480412](https://pubmed.ncbi.nlm.nih.gov/40480412/)). About 62 min longer ED stay for haemolysed potassium samples ([JALM](https://academic.oup.com/jalm/article/5/4/732/5865362)) | Feedback by collector and ward | Analysers report a haemolysis index, but nobody closes the loop | **Yes** |
| Blood-culture contamination | Benchmark under 3%; about 2 extra days of stay ([CDC](https://cdc.gov/antibiotic-use/core-elements/pdfs/fs-bloodculture-508.pdf)). Italy draws more than 50 sets per 1,000 patient-days vs a median of 30.7 ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Contaminant vs true-positive aid; collector rates | Diversion devices; BD/bioMérieux dashboards | Partly |
| Microbiology turnaround and weekend gaps | Only 55% of EU hospitals have full weekend microbiology ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Staged plain-language results pushed to clinicians; antibiogram-aware advice | bioMérieux, BD Kiestra, Copan: automation, weak on communication | Partly |
| Critical-value call delays | No figure gathered **(unverified)** | Closed-loop escalation with read-back | LIS plus messaging | Likely |

### 2.10 Infection prevention and control (IPC)

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| HAI burden | Italy an estimated 9.8% (8.7–11.2%), about 429,000 patients a year; EU 7.1% ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf), tables 19 and 21) | Continuous case-finding | ICNet, BD HealthSight, TheraDoc, Epic Bugsy (US/UK) | **Yes** in Italy |
| Manual surveillance | Only 41.4% of hospitals have any automated surveillance; SSI surveillance is fully manual in 54.4%. Italy did not report ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf), table 34) | LLM applies ECDC definitions to notes and microbiology; a human confirms | Same vendors; low EU adoption | **Yes** (best fit for MedGemma) |
| AMR and CPE outbreaks | About a third of the 33,110 EU AMR deaths occur in Italy ([Cassini](https://pmc.ncbi.nlm.nih.gov/articles/PMC6300481/)). Italy 2024: carbapenem-resistant *K. pneumoniae* 24.0%; 3,735 CRE bloodstream cases ([ISS](https://www.epicentro.iss.it/antibiotico-resistenza/epidemiologia-italia)) | Cluster detection from microbiology plus bed movements | Epicenter, ICNet modules | **Yes** |
| Thin staffing | Median 1.25 IPC nurse FTE per 250 beds; 9.7% of hospitals have none ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Draft reports, regional submissions and ward feedback | None end-to-end | **Yes** |
| Hand-hygiene auditing | Median 3.6 observations per 1,000 patient-days; Italy below 10 L of hand rub per 1,000 patient-days in 2016–17 ([ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf)) | Voice or tablet audit capture with analysis | Electronic monitoring, low EU adoption | Partly |

### 2.11 Bed manager / patient flow

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Boarding | See §1 | Forecast admissions from ED triage; predict which beds will free up | TeleTracking (UK presence); LeanTaaS, Qventus (US) | **Yes** in Italy |
| Beds blocked by patients waiting for a placement | 15% of internal-medicine inpatients ([Sole 24 Ore](https://en.ilsole24ore.com/radiocor/nRC_19.11.2026_12.58_374)). England: 13,704 delayed patients per day ([Nuffield](https://www.nuffieldtrust.org.uk/resource/delayed-discharges-from-hospital)) | Day-1 barrier flags | Qventus claims −15–30% excess days (vendor, US) | **Yes** |
| Knock-on delays | Each boarder delays later arrivals by at least 12 min (SIMEU quote, [Unione Sarda](https://www.unionesarda.it/news/italia/pazienti-fermi-al-pronto-soccorso-aumentano-complicanze-e-mortalita-f3i4vqhg)) | Queue forecast | Vendor claims only | **Yes** |
| Phone and whiteboard work | No time-motion study found **(unverified)** | Bed board reading ADT data, plus a natural-language query ("which medicine bed frees up by 14:00?") | GE Command Center, Epic Capacity, Palantir FDP **(unverified)** | Likely **(estimate)** |
| Bed matching (isolation, sex, telemetry) | No figure **(unverified)** | Constraint-based suggestions | Included in command-centre suites | Partly |

### 2.12 Discharge coordinator / social worker / case manager

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| *Dimissioni difficili* (discharges that need community care first) | Genova: 15% of 601 protected discharges were difficult, with almost double the length of stay ([UniGe](https://unire.unige.it/handle/123456789/11013?show=full)). Ferrara: 46.2% of reviewed days inappropriate, half due to slow community takeover ([UniFE](https://sfera.unife.it/retrieve/e309ade2-62f1-3969-e053-3a05fe0a2c94/appropriatezza%20dimissioni.poster.pdf)) | Admission screen (BRASS-style frailty and social risk) from notes; pre-filled COT/ADI referral (local care-coordination office / home care) | None found in Italy **(unverified)** | **Yes, strongly** |
| Delayed discharge (EU comparators) | England 13,704 per day; Scotland 1,934 beds per day ([Nuffield](https://www.nuffieldtrust.org.uk/resource/delayed-discharges-from-hospital), [PHS](https://publichealthscotland.scot/publications/delayed-discharges-in-nhsscotland-annual/)) | Predict discharge date and barriers | Qventus, TeleTracking (vendor claims) | **Yes** in the EU |
| Late letters to the GP | 22.6% not sent within 2 working days ([UK trust](https://pmc.ncbi.nlm.nih.gov/articles/PMC9845513/)). 55% arrive before the first GP visit ([RACGP](https://www.racgp.org.au/afp/2013/december/hospital-discharge-summaries)) | Drafted letter sent to FSE and GP | US EHR tools | **Yes** |
| Harm after discharge | 19% have an adverse event after discharge, 66% of them drug-related ([Forster 2003](https://www.ebi.ac.uk/europepmc/webservices/rest/article/MED/12558354?resultType=core&format=json)) | Discharge reconciliation; follow-up calls | Pharmacy modules | Partly |
| Readmissions | 19.6% within 30 days; 50.2% saw no doctor before readmission ([Jencks, NEJM](https://www.ebi.ac.uk/europepmc/webservices/rest/article/MED/19339721?resultType=core&format=json)). Italian PNE readmission figures **(unverified)** | Risk score plus scheduled contact | Hippocratic AI (US voice) | **Yes** in Italian |

### 2.13 Medical coder (SDO / DRG)

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| **ICD-10-IM + CIPI switch on 1 Jan 2027** | §1 | Code suggestions in the new classifications with evidence spans; ICD-9-CM ↔ ICD-10-IM crosswalk; dagger/asterisk rules | None found in Italy **(unverified)** | **Yes, time-bound** |
| Audit changes | About 19–21% of audited SDOs changed (§1) | Pre-submission audit against regional rules | Regional checking software **(unverified)** | **Yes** |
| Coding accuracy | Median accuracy 83.2%; primary diagnosis 80.3% ([Burns 2012](https://www.ebi.ac.uk/europepmc/webservices/rest/article/MED/21795302?resultType=core&format=json)) | Grounded suggestions from the whole record | Solventum 360 (Italian site exists; product availability **(unverified)**) | Partly |
| Under-documentation | 5.8% of admissions could be upgraded, worth $22.7M ([PMC10727934](https://pmc.ncbi.nlm.nih.gov/articles/PMC10727934/)) | Clinical documentation improvement (CDI) queries to physicians in Italian | Solventum CDI, Qventus (US) | **Yes** in Italy |
| Productivity | Autonomous inpatient coding is still early ([KLAS 2025](https://klasresearch.com/report/autonomous-coding-2025-a-promising-start-for-an-early-market/3166)) | Auto-close simple SDOs, route complex ones to coders | CodaMetrix, Fathom, Nym (US, outpatient) | **Yes** |

### 2.14 Hospital director / quality and risk officer

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Under-reporting of incidents | Reporting systems capture 14% of harm ([OIG 2012](https://oig.hhs.gov/reports/all/2012/hospital-incident-reporting-systems-do-not-capture-most-patient-harm/)). Italy: 986 validated sentinel events in 2024 ([MinSal](https://www.salute.gov.it/new/sites/default/files/2025-08/Report%20ES%202024%20%281%29%20%281%29%20%281%29.pdf)) | Trigger-tool detection of adverse events from notes, labs and SDO data | RLDatix (UK); manual regional forms | **Yes** |
| Cost of harm | About 15% of hospital spending goes on harm ([OECD](https://www.oecd.org/en/publications/the-economics-of-patient-safety_5a9858cd-en.html)). Italy: 5.2% of admissions, 56.7% preventable ([Tartaglia](https://pmc.ncbi.nlm.nih.gov/articles/PMC4155122/)) | Continuous harm dashboard | None in Italy **(unverified)** | **Yes** |
| Slow outcome indicators | PNE is annual; 233 indicators ([Teleborsa](https://www.teleborsa.it/News/2026/12/02/sanita-nel-2025-migliora-la-qualita-delle-cure-negli-ospedali-italiani-245.html)) | Recompute PNE indicators monthly from in-house SDO data | Regional BI **(unverified)** | **Yes** |
| Root-cause analyses, SIMES forms, accreditation evidence | Manual ([Lazio SIRES](https://www.regione.lazio.it/sites/default/files/2025-11/Manuale-Classificazione-Eventi-Alimentazione-SIRES-Eventi-13-11-2025.pdf)) | Draft RCA timelines from the record | None | **Yes** |
| Retention and staffing | §1 resignation data | Time-saved and burden analytics | HR suites | Partly |

### 2.15 Hospital IT admin

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Ransomware | EU 2021–Q1 2023: 54% of health incidents were ransomware; 42% hit hospitals ([ENISA](https://www.enisa.europa.eu/publications/health-threat-landscape)). Italian cases (Lazio 2021, ASL 1 Abruzzo 2023) **(from memory, unverified)** | Keep AI on-prem; anomaly detection | Security vendors | Partly |
| Recovery cost and downtime | Mean recovery cost $2.57M (2024) and $1.02M (2025) ([Sophos](https://www.sophos.com/en-us/blog/the-state-of-ransomware-in-healthcare-2025)) | Read-only downtime summaries from a local cache | None | **Yes** |
| Weak defences and training | 27% have a ransomware programme; 40% give no training to non-IT staff ([ENISA](https://www.enisa.europa.eu/publications/health-threat-landscape)) | NIS2 awareness coaching | Generic | Partly |
| Fragmented departmental systems | Dedalus is dominant (Best in KLAS, Southern Europe acute EHR); Italian market share and apps per hospital **(unverified)** ([dedalus.com](https://www.dedalus.com/it/)) | Read-only FHIR/HL7 layer across systems | Dedalus FHIR platform | **Yes** for AI on top |
| Shadow AI and data leaks | 61% of specialists use generalist GenAI ([PoliMi](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf)) | Governed on-prem assistant with audit | Microsoft Copilot (cloud) | **Yes** on-prem |

### 2.16 Patients and families

| Pain point | Evidence | AI | Covered by | Unmet |
|---|---|---|---|---|
| Forgetting what they were told | 40–80% of information forgotten immediately ([Kessels 2003](https://pmc.ncbi.nlm.nih.gov/articles/PMC539473)) | Replayable plain-language explanation | Static portals | **Yes** |
| Not knowing their diagnosis | 41.9% could state their diagnosis ([Makaryus](https://pubmed.ncbi.nlm.nih.gov/16092576/)). 59.6% could, though 95.6% believed they understood ([DISCHARGE study](https://medicalxpress.com/news/2014-08-patients-discharged-diagnosis.pdf)) | Teach-back assistant | Hippocratic AI (US) | **Yes** in Italian |
| Low health literacy | 58% limited in Italy ([QS/HLS19](https://www.quotidianosanita.it/?p=112189)) | Rewrite at the right reading level and in the patient's language | None found | **Yes** |
| Waiting in the ED without news | 23 h average boarding ([QS](https://www.quotidianosanita.it/uncategorized/ps-al-limite-solo-l11-ha-un-organico-medico-sufficiente-lindagine-istantanea-simeu/)) | Status updates to families | Some regional ED-status websites **(unverified)** | **Yes** |
| Patients already asking chatbots | 36% of Italians use AI chatbots for health; 38% of patients do, mostly to explain lab results ([PoliMi](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf)) | Clinician-released explanations of their own results | ChatGPT Health (consumer) | **Yes** |

---

## 3. Patterns across roles

**Where the time goes (biggest measured sinks):**
- Nursing documentation: 35% of the shift.
- ED physician data entry: 43%.
- Hospitalist indirect care: 64%, of which about a third is in the electronic record.
- ICU flowsheet entry: more than 600 manual entries per shift.
- Pharmacist time on shortages: about 2 h a week.
- Coder rework after audits.

Most of this is **re-typing information that already exists elsewhere**: in another system, in the FSE, in a conversation or on a monitor.

**Where harm happens (biggest measured sources):**
- Medication: history errors in up to 67% of admissions, administration errors in about 20% of doses, and 66% of post-discharge adverse events are drug-related.
- Hand-offs: I-PASS showed 23% of errors were avoidable; complete anaesthesia handover raises risk 6.8%.
- Open loops: in one US centre only 39% of recommended follow-up imaging for incidental CT findings was done (single-site, not Italian); 33–63% of pending tests are missing from summaries.
- Boarding and understaffing: a mortality signal in every study.
- HAI and AMR: Italy is the EU outlier.

**What is crowded vs empty in Italy:**

| Crowded (avoid as a wedge) | Thin (compete on Italian, on-prem, all-staff) | Empty (lead here) |
|---|---|---|
| Radiology detection AI; outpatient ambient scribes in English; US sepsis alerts | Inpatient scribes in Italian; alarm middleware; smart pumps and barcode administration | ICD-10-IM/CIPI SDO coding and pre-audit; *dimissione difficile* screening plus COT referral; *consegne*/I-PASS handover; FSE-aware medication reconciliation; HAI case-finding in Italian; adverse-event detection and SIMES/RCA drafting; loop-closing of incidental findings and pending tests; Italian patient explanations |

---

## 4. The 15 killer features

Selection criteria:
- the size of the pain, measured;
- how strong the evidence is;
- whether the need is unmet in Italy;
- whether it fits Corsia (on-prem, Italian, every role);
- regulatory ease. The R1 ship order in [00-overview](../00-overview.md) favours non-device features first.

For each feature, "MDR status" is our preliminary guess **(estimate)** and needs the regulatory scoping opinion. Pilot targets are proposals.

### F1. SDO Copilot: ICD-10-IM/CIPI coding with pre-audit and clinician queries
- **Role:** medical coder, discharging physician, *direzione sanitaria*.
- **Before/after:**
  - Before: from January every SDO must be coded in two classifications that coders learned from webinars, and roughly 1 in 5 audited records is already changed by the region.
  - After: Corsia reads the discharge letter, operative notes and results. It proposes ICD-10-IM/CIPI codes with the source sentence highlighted, applies dagger/asterisk rules, and shows the DRG v24 result via the ministry transcoding tables.
  - It pre-checks the regional control rules and sends the physician a one-click query when documentation is missing, so the coder validates instead of hunting.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - SDO changed at internal re-audit: from a ~20% baseline to **≤10%**.
  - Coder minutes per SDO: **−40%**.
  - Median days from discharge to closed SDO: **−50%**.
  - Physician query answered within 72 h: **≥80%**.
- **Data and integration:** SDO export in the regional record layout; discharge letters and operative reports (CDA2/PDF); lab and pathology results; ministry ICD-10-IM/CIPI tables and transcoding tables; regional control rules; DRG v24 grouper (licensed or the regional one).
- **Evidence:** §1, §2.13. **MDR status:** not a device (administrative coding) **(estimate)**. **Release:** R1, the first product to sell.

### F2. Lettera di dimissione in one click, FSE-ready, with pending results
- **Role:** hospitalist, surgeon, resident.
- **Before/after:**
  - Before: the doctor rebuilds the stay from days of notes, and the letter goes out late with pending tests missing, which happens in 33–63% of summaries.
  - After: Corsia drafts the Italian discharge letter from the whole stay, citing each sentence to its source. It lists pending results and who owns them, and produces the structured document that FSE 2.0 needs.
  - The doctor edits and signs. The same draft feeds F1 coding and F15 patient explanations.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Letters signed on the day of discharge: **≥90%**.
  - Physician minutes per letter: **−50%**.
  - Letters with every pending result listed (audit): **≥95%**.
  - GP-rated completeness score: up on baseline.
- **Data and integration:** notes, orders, results, medications (HL7 ORU/ADT or FHIR); a CDA2 "lettera di dimissione" template per the Italian implementation guide; FSE/regional repository push through the hospital's existing gateway.
- **Evidence:** [Kripalani](https://psnet.ahrq.gov/issue/deficits-communication-and-information-transfer-between-hospital-based-and-primary-care), [UK 22.6% late](https://pmc.ncbi.nlm.nih.gov/articles/PMC9845513/). **MDR status:** documentation drafting, likely not a device **(estimate)**. **Release:** R1.

### F3. Day-1 Dimissione Difficile screener and COT/ADI referral pack
- **Role:** discharge coordinator, social worker, ward nurse, bed manager.
- **Before/after:**
  - Before: a frail patient's need for nursing-home, rehab or home care is noticed on the day they are medically fit, and the referral then takes days. In a one-day national snapshot, 15% of general-medicine inpatients were still in hospital because no community placement was available (SIMEU–SIMI, 16 Nov 2026); day-1 screening is our hypothesis for reducing that, not a proven fix.
  - After: within 24 h of admission Corsia scores frailty and social risk from notes and nursing assessments (BRASS-style). It flags the barriers and pre-fills the regional COT/ADI/RSA referral with clinical summary, functional status and medications.
  - The coordinator works a ranked list rather than discovering cases late.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Days from "medically fit" to discharge for difficult discharges: **−30%**.
  - Referrals sent by day 3 of stay: **≥70%**.
  - Excess bed-days per month on pilot wards: **−20%**.
  - Downstream: ED boarding hours: down on baseline.
- **Data and integration:** ADT; nursing assessments (Barthel, Braden, BRASS if recorded); social history in notes; regional COT referral forms/platform (varies by region, needs a rule pack); predicted discharge date.
- **Evidence:** [SIMEU–SIMI 15%](https://en.ilsole24ore.com/radiocor/nRC_19.11.2026_12.58_374), [Ferrara 46.2%](https://sfera.unife.it/retrieve/e309ade2-62f1-3969-e053-3a05fe0a2c94/appropriatezza%20dimissioni.poster.pdf), [Genova](https://unire.unige.it/handle/123456789/11013?show=full). **MDR status:** organisational and administrative, likely not a device **(estimate)**. **Release:** R1.

### F4. Boarding and bed-flow cockpit
- **Role:** bed manager, ED doctor and nurse, ward coordinators.
- **Before/after:**
  - Before: the bed manager phones wards to find beds, while 10 or more admitted patients lie on ED stretchers for 23 h with nobody clearly responsible for re-checking them.
  - After: Corsia forecasts today's discharges and tonight's admissions by specialty, suggests bed matches (isolation, sex, telemetry) and answers questions in Italian ("quale letto di medicina si libera entro le 14?").
  - Every boarder gets a deterministic NEWS2 re-check timer and an admission-ready summary for the receiving ward.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Mean boarding time: **−20%**.
  - Discharges before 12:00: **+10 points**.
  - Boarders with an overdue re-assessment: **<10%**.
  - Bed manager phone calls per shift: **−30%** (self-logged).
- **Data and integration:** ADT/bed census; ED tracking system (PS software: triage code, disposition); predicted discharge from F3; vitals for NEWS2; cleaning status if available.
- **Evidence:** §1 boarding figures; [Bath/EMJ +8.4% odds of death per 4 h (observational association)](https://researchportal.bath.ac.uk/en/publications/medical-patient-boarding-in-the-emergency-department-as-a-source-/). **MDR status:** the forecast is not a device; NEWS2 is a deterministic score and is possibly a device if it alerts. Keep it inside the deterministic backbone. **Release:** R1 for the cockpit, R1–R2 for the boarder watch.

### F5. Consegne / I-PASS handover builder (doctors and nurses)
- **Role:** ward nurse, ICU nurse, resident, hospitalist, anaesthetist (OR → PACU → ICU).
- **Before/after:**
  - Before: shift change is a 20–45 min verbal *consegna* **(estimate)** from memory and a notebook, and night cover learns about the sick patients by surprise.
  - After: Corsia drafts an I-PASS/SBAR sheet per patient from the last 12 h of events, pending results, open alerts and to-dos. The outgoing clinician adds contingencies by voice.
  - The incoming clinician acknowledges each patient, and open tasks transfer with the handover.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Handover duration: **−30%**.
  - Handovers containing all I-PASS elements (audit): from baseline to **≥90%**.
  - "Information missed at handover" incidents: **−25%**.
  - Nurse-reported handover quality: up.
- **Data and integration:** notes, vitals, MAR, orders, pending results, task list; the duty roster for routing.
- **Evidence:** [I-PASS −23% errors](https://psnet.ahrq.gov/issue/changes-medical-errors-after-implementation-handoff-program); [anaesthesia handover +6.8% risk](https://europepmc.org/article/MED/29318277). **MDR status:** documentation and communication, likely not a device **(estimate)**. **Release:** R1.

### F6. Voice nursing documentation in Italian (ward and ICU)
- **Role:** ward nurse, ICU nurse.
- **Before/after:**
  - Before: a nurse spends about 35% of the shift typing (147 min) and the ICU nurse makes more than 600 manual flowsheet entries.
  - After: the nurse speaks at the bedside ("PA 130/80, diuresi 400, cute integra, mobilizzato in poltrona"). Corsia turns it into structured flowsheet values, a nursing note and care-plan updates, each needing a tap to confirm. In ICU it drafts the 4-hour and shift summaries from device data.
  - The time goes back to patients, which is the missed-care lever RN4CAST measured.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Documentation minutes per nurse per shift (time-motion sample): **−30%**.
  - Time from observation to charted value: **−50%**.
  - Missed-care items on a RN4CAST-style survey: **−15%**.
  - Charting accuracy against direct observation: **≥98%** for numeric values.
- **Data and integration:** the nursing record or CCE write-back (draft API or SMART launch); device and monitor feeds for ICU; Italian clinical ASR. MedASR appears English-only, so an Italian ASR model must be fine-tuned and evaluated (see 02-frontier).
- **Evidence:** [Hendrich](https://pmc.ncbi.nlm.nih.gov/articles/PMC3037121/), [AMIA 2018](https://pubmed.ncbi.nlm.nih.gov/30815074/), [Aiken](https://pmc.ncbi.nlm.nih.gov/articles/PMC4035380/), [Sasso](https://hull-repository.worktribe.com/output/441013/the-general-results-of-the-rn4cast-survey-in-italy). **MDR status:** documentation, likely not a device; values need human confirmation **(estimate)**. **Release:** R1, after the Italian ASR evaluation gate.

### F7. "Chiedi al reparto": a governed hospital knowledge assistant for every role
- **Role:** all staff, especially nurses, residents, foreign-trained staff, admin.
- **Before/after:**
  - Before: a nurse giving drugs is interrupted every few minutes with "how do I dilute this?", "where is the protocol?" and "who is on call for cardiology?". Meanwhile 61% of specialists and 37% of nurses used generative AI in the last year, almost always on generalist platforms not designed for healthcare (PoliMi 2026).
  - After: anyone can ask Corsia in Italian (or their own language) and get an answer cited to the hospital's own PDTA (care pathways), procedures, dilution tables, formulary, on-call roster and phone book, all on-prem and audited.
  - Questions with no source get "not found", never a guess.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Weekly active users: **≥50% of staff** on pilot wards.
  - Interruptions per medication round (observation): **−30%**.
  - Self-reported use of consumer GenAI for work: **−50%**.
  - Answer citation accuracy (audit): **≥95%**.
- **Data and integration:** document management or intranet export of protocols and PDTA; formulary; duty roster; phone directory. No patient data is needed for v1.
- **Evidence:** [Westbrook 2010 interruptions](https://pubmed.ncbi.nlm.nih.gov/20421552/); [PoliMi shadow-AI data](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf). **MDR status:** non-patient-specific information retrieval, likely not a device **(estimate)**. **Release:** R1. It is also the fastest pilot to install (no EHR integration).

### F8. FSE-aware admission brief: the outside history in 30 seconds
- **Role:** ED doctor, hospitalist, anaesthetist (pre-op), pharmacist.
- **Before/after:**
  - Before: the admitting doctor cannot see the patient's GP letters, prior discharges or outpatient reports. Only 30% of specialists reach the FSE through hospital tools, so history is re-asked and tests repeated.
  - After: on admission Corsia retrieves the documents the hospital is entitled to see (FSE 2.0 and the internal archive). It summarises them into problems, recent admissions, last results, allergies and devices, each linked to the source PDF.
  - It states which documents it could not access.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Time to assemble prior history: **−60%**.
  - Admissions with outside documents reviewed within 24 h: from baseline to **≥80%**.
  - Duplicate imaging and lab tests within 30 days of an outside test: **−15%**.
- **Data and integration:** access to the regional FSE through the CCE integration or the regional gateway, with patient consent and FSE access rules. Feasibility varies by region, and no region exposes all 20 document types. Needs OCR for scanned PDFs.
- **Evidence:** [PoliMi FSE use](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf); [Domani/Gimbe on FSE gaps](https://www.editorialedomani.it/fatti/fascicolo-sanitario-elettronico-scadenza-dopo-20-anni-ancora-incompiuto-y0prytg3). **MDR status:** summarisation without recommendations is arguably not a device; an "AI Brief" that ranks findings might be IIa **(estimate)**. **Release:** R1 as summary-only.

### F9. Outside-medications reconciler (see 02-frontier #2)
- **Role:** pharmacist, hospitalist, ward nurse.
- **Before/after:**
  - Before: up to 67% of admissions have a medication-history error, built from the patient's memory and a crumpled list.
  - After: Corsia assembles a best possible medication history from the FSE (e-prescriptions, therapy plans), GP letters, pill-box photos and the admission interview. It lines that up against the admission orders and shows each discrepancy with its sources.
  - The pharmacist or doctor resolves each discrepancy, and the same list feeds the discharge reconciliation.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Unintentional discrepancies per patient at 24 h (pharmacist gold standard): **−50%**, consistent with the 45% reduction from electronic reconciliation.
  - Pharmacist minutes per medication history: **−40%**.
  - Patients with documented reconciliation within 24 h: **≥85%**.
- **Data and integration:** FSE dispensing and e-prescription data (dematerialised prescriptions), GP letters, admission orders and MAR, AIFA drug database / Italian drug codes (AIC/ATC).
- **Evidence:** [Tam](https://www.cmaj.ca/content/173/5/510), [Mekonnen](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4994239/), [Forster 66% drug-related](https://www.ebi.ac.uk/europepmc/webservices/rest/article/MED/12558354?resultType=core&format=json). **MDR status:** likely IIa (information used for therapy decisions) **(estimate)**. **Release:** shadow in R1, live in R2.

### F10. Loop Closer: pending results and incidental findings (see 02-frontier #1)
- **Role:** radiologist, hospitalist, discharging doctor, GP liaison.
- **Before/after:**
  - Before: a CT report recommends follow-up of a lung nodule, the patient goes home, and nobody owns it. In one US single-centre study only 39% of such recommendations were completed (Italian rate unknown).
  - After: Corsia extracts every follow-up recommendation and every result still pending at discharge, assigns an owner and puts it in the discharge letter.
  - It reminds the owner, escalates to the department lead after a deadline, and shows a closure rate per department.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Actionable incidental recommendations with documented follow-up at 90 days: from baseline (about 39% in the US single-centre study; measure locally first) to **≥80%**.
  - Results pending at discharge that are acknowledged within 72 h: **≥95%**.
- **Data and integration:** radiology reports (RIS); lab and pathology results; discharge events; owner mapping; letter output (F2).
- **Evidence:** [Radiology Business 39.1%](https://radiologybusiness.com/topics/health-it/enterprise-imaging/primary-care-outpatient-providers-radiologist-incidental-findings); [Kripalani](https://psnet.ahrq.gov/issue/deficits-communication-and-information-transfer-between-hospital-based-and-primary-care). **MDR status:** arguably a non-device workflow tool if it tracks rather than ranks clinical urgency (02-frontier) **(estimate)**. **Release:** R1.

### F11. HAI surveillance and CPE cluster radar
- **Role:** infection control nurse and physician, microbiologist, direzione sanitaria.
- **Before/after:**
  - Before: a 1.25-FTE IPC team surveys SSI and CDI by hand, 9.8% of patients in ECDC's Italian sample had an HAI on survey day (about 8% in Italy's full national survey), and a carbapenemase-producer cluster is spotted after the third case.
  - After: Corsia applies ECDC HAI definitions to notes, microbiology, devices and antibiotics. It queues candidate cases with the evidence for one-click confirmation.
  - It links positive cultures to shared wards and bed movements to flag possible clusters within hours, and drafts regional and ECDC submissions.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - IPC hours per surveillance cycle: **−50%**.
  - Sensitivity against the manual gold standard: **≥90%**.
  - Time from second linked CPE isolate to cluster alert: **<24 h**.
  - Wards covered by continuous surveillance: from a sample to all pilot wards.
- **Data and integration:** microbiology LIS (isolates, susceptibility); ADT bed movements; device records (lines, catheters, ventilation); antibiotic orders; operating-room list for SSI.
- **Evidence:** [ECDC PPS 2022–23](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf); [ISS AMR Italy](https://www.epicentro.iss.it/antibiotico-resistenza/epidemiologia-italia); [Cassini](https://pmc.ncbi.nlm.nih.gov/articles/PMC6300481/). **MDR status:** epidemiological surveillance is plausibly not a device when it is not patient-management advice **(estimate, confirm)**. **Release:** R1–R2.

### F12. Antimicrobial stewardship review queue
- **Role:** hospital pharmacist, infectious-disease physician.
- **Before/after:**
  - Before: with 0.18 FTE of stewardship per 250 beds, nobody reviews the 48% of surgical prophylaxis that runs past 24 h (EU/EEA; Italy 59%) or the 82% of antimicrobials not yet changed since they were started, as of the survey day.
  - After: Corsia builds a daily queue: prophylaxis beyond 24 h, IV-to-oral candidates, de-escalation after the antibiogram, and bug–drug mismatches. Each case comes with a drafted advice note citing the local guideline.
  - The pharmacist reviews about 20 high-yield cases instead of 300 charts.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Days of therapy per 1,000 patient-days: **−10%**.
  - Surgical prophylaxis beyond 24 h: from about 48% to **<20%**.
  - Median time to IV-to-oral switch: **−1 day**.
  - Interventions accepted: **≥70%**.
- **Data and integration:** antibiotic orders and administrations; microbiology; local guideline and antibiogram; surgery times.
- **Evidence:** [ECDC PPS](https://www.ecdc.europa.eu/sites/default/files/documents/healthcare-associated-point-prevalence-survey-acute-care-hospitals-2022-2023.pdf). **MDR status:** rule-based queues are arguably not a device; patient-specific advice notes are likely IIa **(estimate)**. **Release:** queue in R1, advice drafts in R2.

### F13. Adverse-event radar with SIMES and RCA drafts
- **Role:** quality and risk officer, director.
- **Before/after:**
  - Before: risk management learns about harm from the 14% that staff choose to report, and builds a root-cause analysis by hand weeks later.
  - After: Corsia runs trigger-tool rules over the record (naloxone given, INR above 6, unplanned return to theatre, fall notes, new pressure injury, ICU transfer). It summarises likely adverse events weekly for human review.
  - When a sentinel event is confirmed it drafts the SIMES form and an RCA timeline from the chart.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Confirmed adverse events detected per 1,000 admissions: **≥3×** voluntary reports.
  - Time from sentinel event to RCA draft: from weeks to **<5 working days**.
  - Reviewer minutes per confirmed event: **−50%**.
- **Data and integration:** notes, MAR, labs, ADT transfers, OR returns, the incident-reporting system, SIMES/regional templates.
- **Evidence:** [OIG 14%](https://oig.hhs.gov/reports/all/2012/hospital-incident-reporting-systems-do-not-capture-most-patient-harm/); [MinSal sentinel events 2024](https://www.salute.gov.it/new/sites/default/files/2025-08/Report%20ES%202024%20%281%29%20%281%29%20%281%29.pdf); [OECD 15% of spend](https://www.oecd.org/en/publications/the-economics-of-patient-safety_5a9858cd-en.html). **MDR status:** quality management, not a device **(estimate)**. **Release:** R1. A monthly PNE indicator self-monitor can ride on the same data.

### F14. Pre-op readiness and cancellation-risk agent
- **Role:** anaesthetist, surgeon, pre-admission nurse, OR planner.
- **Before/after:**
  - Before: patients reach the OR without consent, with an anticoagulant not stopped or labs missing, and 13% of lists suffer same-day cancellations without a pre-op clinic.
  - After: Corsia checks each listed patient 72 h and 24 h before surgery for consent, required tests, anticoagulant and antiplatelet stop dates, fasting instructions and device info. It drafts the pre-op assessment summary and ASA class for the anaesthetist, and flags at-risk cases to the planner while the slot can still be refilled.
  - On the day, it pre-fills the WHO checklist and cross-checks laterality against consent and imaging.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Same-day cancellations for avoidable reasons: **−40%**.
  - Anaesthetist minutes per pre-op assessment: **−30%**.
  - WHO checklist completed with all items: **≥95%**.
- **Data and integration:** OR scheduling, consent records, lab, medication list (F9), anaesthesia pre-op forms, imaging reports.
- **Evidence:** [Ferschl](https://europepmc.org/article/MED/16192779); [Childers OR cost](https://europepmc.org/article/MED/29490366); [Haynes WHO checklist](https://europepmc.org/article/MED/19144931); [Kwaan wrong-site](https://europepmc.org/article/MED/16618892). **MDR status:** a missing-item checklist is likely not a device; draft ASA class is possibly IIa **(estimate)**. **Release:** checklist in R1, assessment drafts in R2.

### F15. Patient explainer with teach-back, in Italian and patients' own languages
- **Role:** patients and families; nurses and doctors who release it.
- **Before/after:**
  - Before: 58% of Italians have limited health literacy and patients forget 40–80% of what they are told. Fewer than 60% can name their diagnosis after discharge, and families wait 23 h in the ED with no news.
  - After: from the signed discharge letter (F2), Corsia produces a plain-Italian or translated explanation of diagnosis, medicines (with pictures of the schedule), warning signs and follow-up. A nurse runs a three-question teach-back with it, and the patient can replay it at home.
  - Families get clinician-approved status updates during ED stays.
- **Pilot KPI and proposed target (our proposal, not a result):**
  - Patients correctly stating diagnosis and key medicine changes at discharge: from about 42–60% to **≥85%**.
  - Teach-back passed at the first attempt: **≥75%**.
  - Unplanned calls and ED returns within 7 days: **−15%**.
  - Patient-reported understanding: up.
- **Data and integration:** the signed discharge letter and medication list; language preference from ADT; a delivery channel (print, QR, portal, regional app); back-translation check per language (00-overview UX rule).
- **Evidence:** [Kessels](https://pmc.ncbi.nlm.nih.gov/articles/PMC539473); [Makaryus](https://pubmed.ncbi.nlm.nih.gov/16092576/); [HLS19 Italy](https://www.quotidianosanita.it/?p=112189); [PoliMi: 38% of patients use chatbots](https://www.dedalus.com/italy/wp-content/uploads/sites/10/2026/05/Cs_Osservatorio-Sanita-Digitale-2026.pdf). **MDR status:** a rewrite of a clinician-signed document is likely not a device **(estimate)**. **Release:** R1, after the per-language evaluation gate.

---

## 5. Prioritisation and pilot bundle

Scores run 1–5. Pain = measured size × staff affected. Evidence = strength of the cited data. Unmet = gap in Italy. Reg = ease of regulatory path, where 5 means non-device. Data = integration effort, where 5 is easiest. All scores are **(estimate)**.

| # | Feature | Pain | Evidence | Unmet | Reg | Data | Total /25 | Italy-specific hook |
|---|---|---|---|---|---|---|---|---|
| F1 | SDO Copilot (ICD-10-IM/CIPI) | 5 | 5 | 5 | 5 | 4 | **24** | 1 Jan 2027 decree; ~20% audit changes |
| F2 | Lettera di dimissione | 5 | 4 | 4 | 5 | 4 | **22** | FSE 2.0 structured letter |
| F7 | Chiedi al reparto | 4 | 4 | 4 | 5 | 5 | **22** | Shadow AI 61%/37%; PDTA in Italian |
| F3 | Dimissione difficile + COT | 5 | 4 | 5 | 5 | 3 | **22** | COT/ADI; 15% blocked beds |
| F5 | Consegne / I-PASS | 4 | 5 | 5 | 5 | 3 | **22** | Verbal *consegne* culture |
| F13 | Adverse-event radar + SIMES | 4 | 4 | 5 | 5 | 3 | **21** | Gelli-Bianco, SIMES |
| F10 | Loop Closer | 4 | 4 | 5 | 4 | 4 | **21** | GP hand-off via FSE |
| F15 | Patient explainer | 4 | 4 | 5 | 4 | 4 | **21** | 58% limited literacy; migrant languages |
| F4 | Boarding cockpit | 5 | 4 | 4 | 4 | 3 | **20** | 62% of EDs with waits over 24 h |
| F11 | HAI + CPE radar | 4 | 5 | 5 | 4 | 2 | **20** | Italy 9.8% HAI, worst AMR |
| F6 | Voice nursing documentation | 5 | 4 | 4 | 4 | 2 | **19** | Nurse shortage; Italian ASR gap |
| F14 | Pre-op readiness | 4 | 4 | 4 | 4 | 3 | **19** | — |
| F12 | Stewardship queue | 4 | 5 | 4 | 3 | 3 | **19** | 44.7% on antimicrobials |
| F8 | FSE admission brief | 4 | 3 | 5 | 4 | 2 | **18** | FSE barely used in hospitals |
| F9 | Medication reconciler | 5 | 5 | 4 | 2 | 2 | **18** | FSE e-prescription data; scores low only on MDR (IIa) and integration |

**Suggested first paid pilot (private accredited hospital, 50–150 beds, 6 months):**
- **F1 + F2 + F7** as the core. These three need the least integration: SDO export, documents and the protocol library. All three are non-device and produce a revenue or time KPI within one quarter.
- **Add F3 + F5** on two internal-medicine wards in month 3.
- **Run F9 and F11 in shadow** to build validation data for R2.

**What we chose not to lead with, and why:**
- **Triage co-pilot.** Strong evidence (32% mistriage), but likely MDR class IIb and region-dependent triage rules. Schedule for R3.
- **Radiology detection.** Crowded.
- **Ward-round ambient scribe.** Modest RCT gains, crowded. Build it as a component behind F2 and F5, not as the headline.
- **Cross-vendor alarm triage.** High pain, but needs device integrations and is likely a device. Later.
- **Haemolysis and pre-analytical feedback, shortage copilot, downtime read-only mode, monthly PNE self-monitor.** Cheap add-ons with decent evidence. Good R1.5 modules once the data feeds exist.

---

## 6. Gaps to close before external use

- **Italian time-motion data** for internists (FADOI), nurses (handover length) and bed managers. None was found; the handover time in F5 is an estimate.
- **Italian anaesthetist and radiologist workforce figures** (SIAARTI/AAROI, SIRM/SNR).
- **ICD-10-IM/CIPI.** Confirm the final 2025 table release, the It.DRG date, and whether the regional grouper or a licensed one is used. Check whether any Italian vendor (Dedalus, GPI, Exprivia, Solventum Italia, 3M legacy users) has announced an AI coding tool.
- **FSE 2.0 hospital-side access rules** per pilot region (consent, which document types are exposed, gateway APIs).
- **Italian incident and ransomware cases with costs** (ACN, Clusit).
- **Italian readmission rates (PNE) and complaint data** (Cittadinanzattiva).
- **Vendor presence.** Check every "Covered by" cell against vendor pages and KLAS Europe before it goes into pitch material.
- **MDR status of each feature.** Every one is an estimate pending the regulatory scoping opinion listed in [00-overview](../00-overview.md) §7.
