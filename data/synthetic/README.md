# Synthetic ward: Internal Medicine 2, 11 Dec 2026

Invented people and values only. No real patient data. Every resource carries
`meta.tag = data-origin|synthetic`, which must keep it away from any production alert path.

"Now" in this world is **2026-12-11 09:41 Europe/Rome** (`+01:00`). The numbers follow the UI mock-up
(`../prototype/index.html`), so the scores the platform computes match what the mock-up shows.

The JSON files are generated. Edit `data/generate_synthetic.py`, then run it from the repo root:

```
.venv/Scripts/python.exe data/generate_synthetic.py
```

The generator checks before writing that every resource has an `id`, a `meta.versionId` and a
`subject` (or `patient`, for AllergyIntolerance), that ids are unique and that every `reference`
resolves inside the bundle set. The test `services/bff/tests/test_data.py` checks the same after loading
the files into `InMemoryFhirStore`.

## Files

| File | Contents |
|---|---|
| `ward-im2.json` | `Location/im2` (the ward) and one `Location` per occupied bed (`im2-bed-03`, `-04`, `-07`, `-12`, `-15`) |
| `rossi-maria.json` | Maria Rossi, 74 F, Bed 7. Full 24 h vitals, labs, urine output, cultures, meds |
| `bianchi-giorgio.json` | Giorgio Bianchi, 81 M, Bed 12 (other team). Potassium 4.6 → 5.6 on ramipril + spironolactone |
| `ricci-paolo.json` | Paolo Ricci, 77 M, Bed 4. COPD, hypercapnic; SpO2 scale 2 on 2 L/min oxygen |
| `conti-anna.json` | Anna Conti, 66 F, Bed 3. Pneumonia improving; WBC 16.4 → 11.2; chest X-ray report |
| `greco-sara.json` | Sara Greco, 58 F, Bed 15. Cellulitis resolving; CRP 142 → 38; discharge planned |

`Patient.id` is the patient key used everywhere else (`rossi-maria`). Bed numbers sit on
`Location.identifier` (system `https://corsia.example/fhir/sid/bed`), reached from
`Encounter.location[0].location`. Resource ids are `<patient-key>-<kind>-<yyyymmdd-hhmm>` for observations.

## Maria Rossi's story (Bed 7)

CKD stage 3 and hypertension on ramipril. In the ER on 9 Dec 21:15 with vomiting and poor intake.
Fever and new confusion overnight; NEWS2 (computed, not stored) goes from 2 at 18:00 to 7 at 22:00,
peaks at **13 at 02:00** (confusion 01:00–04:00, RR 24, SpO2 91% on air, SBP 100) and is **6 at 08:00**
after fluids. Sepsis order set signed 03:12: blood cultures 03:20 and 03:25, lactate 4.1 at 03:41,
paracetamol 03:30, 0.9% saline 1,860 mL from 03:50, first meropenem dose 04:10. Ramipril on hold for AKI.

| Analyte | Values |
|---|---|
| Creatinine (mg/dL) | 1.0 (14 Nov, outpatient baseline) · 1.1 (9 Dec 21:40) · 1.6 (10 Dec 06:10) · **2.4 (11 Dec 07:30)** |
| Lactate (mmol/L) | 1.4 (10 Dec 22:00) · **4.1 (11 Dec 03:41, critical)** · 2.3 (11 Dec 09:40) |
| CRP (mg/L) | 24 (9 Dec) · 88 (10 Dec) · 186 (11 Dec 07:30) |
| Potassium (mmol/L) | 4.4 (10 Dec 06:10) · 4.9 (11 Dec 07:30) |
| WBC (10⁹/L) | 11.8 (10 Dec) · 16.2 (11 Dec) |
| Urine output | hourly, 10 Dec 10:00 – 11 Dec 09:00; 6 h blocks 450 / 380 / 210 / 320 mL; 25 mL in the last hour |
| Weight | 62 kg |

Vitals are hourly from 10 Dec 09:00 to 11 Dec 08:00 (24 sets). Each set is eight Observations with the
same `effectiveDateTime`: respiratory rate, SpO2, inhaled oxygen flow (0 = room air), systolic BP,
diastolic BP, heart rate, ACVPU and temperature.

## Conventions an agent needs

- **Air or oxygen:** LOINC `3151-8` inhaled oxygen flow rate, L/min. `0` means room air; `> 0` means on oxygen.
- **SpO2 scale:** NEWS2 scale 2 (target 88–92%) is set per patient by a clinician. Here it is carried on the
  SpO2 Observation as extension `https://corsia.example/fhir/StructureDefinition/news2-spo2-scale`
  (`valueInteger` 2). Absent means scale 1. Only Paolo Ricci uses scale 2.
- **Consciousness (ACVPU):** LOINC `67775-7`, `valueCodeableConcept` with a local coding
  (`https://corsia.example/fhir/CodeSystem/acvpu`, code `A`/`C`/`V`/`P`/`U`) and the SNOMED CT equivalent;
  `valueCodeableConcept.text` is the letter too.
- **Blood pressure:** separate Observations for systolic (`8480-6`) and diastolic (`8462-4`), so a search by
  one LOINC code finds them. No `85354-9` panel.
- **SpO2** carries two LOINC codings: `59408-5` (pulse oximetry, first) and `2708-6` (FHIR vital-signs profile).
- **Urine output:** one Observation per hour; the value is the volume for the hour ending at `effectiveDateTime`.
- Lab Observations carry `referenceRange` and `interpretation` (`N`, `H`, `HH`); the flags come from lab rules.

## Codes used

### LOINC (Observation.code, DiagnosticReport.code)
| Code | Display | Unit (UCUM) |
|---|---|---|
| 9279-1 | Respiratory rate | `/min` |
| 59408-5 | Oxygen saturation in Arterial blood by Pulse oximetry | `%` |
| 2708-6 | Oxygen saturation in Arterial blood (second coding on SpO2) | `%` |
| 3151-8 | Inhaled oxygen flow rate | `L/min` |
| 8480-6 | Systolic blood pressure | `mm[Hg]` |
| 8462-4 | Diastolic blood pressure | `mm[Hg]` |
| 8867-4 | Heart rate | `/min` |
| 8310-5 | Body temperature | `Cel` |
| 67775-7 | Level of responsiveness (ACVPU) | coded |
| 29463-7 | Body weight | `kg` |
| 9187-6 | Urine output | `mL` |
| 2160-0 | Creatinine [Mass/volume] in Serum or Plasma | `mg/dL` |
| 2524-7 | Lactate [Moles/volume] in Venous blood | `mmol/L` |
| 1988-5 | C reactive protein [Mass/volume] in Serum or Plasma | `mg/L` |
| 2823-3 | Potassium [Moles/volume] in Serum or Plasma | `mmol/L` |
| 6690-2 | Leukocytes [#/volume] in Blood by Automated count | `10*9/L` |
| 2019-8 | Carbon dioxide [Partial pressure] in Arterial blood | `kPa` |
| 600-7 | Bacteria identified in Blood by Culture | coded |
| 36643-5 | XR Chest 2 Views (DiagnosticReport) | — |

### SNOMED CT
| Code | Display | Used in |
|---|---|---|
| 433144002 | Chronic kidney disease stage 3 | Condition |
| 38341003 | Hypertensive disorder, systemic arterial | Condition |
| 422400008 | Vomiting | Condition, Encounter.reasonCode |
| 84114007 | Heart failure | Condition |
| 13645005 | Chronic obstructive lung disease | Condition |
| 65710008 | Acute respiratory failure | Condition |
| 233604007 | Pneumonia | Condition |
| 128045006 | Cellulitis | Condition |
| 44054006 | Diabetes mellitus type 2 | Condition |
| 764146007 | Penicillin | AllergyIntolerance.code |
| 271807003 | Eruption of skin (rash) | AllergyIntolerance.reaction |
| 716186003 | No known allergy | AllergyIntolerance.code |
| 248234008 / 130987000 / 300202002 / 450847001 / 422768004 | Alert / Acute confusion / Voice / Pain / Unresponsive | ACVPU |
| 264868006 | No growth | blood culture value |
| 47625008 / 26643006 / 34206005 / 18679011000001101 | IV / oral / subcutaneous / inhalation | dosage route |

### ATC (MedicationRequest / MedicationAdministration `medicationCodeableConcept`)
| Code | Substance | Patient |
|---|---|---|
| J01DH02 | meropenem 500 mg IV q12h (active) | Rossi |
| C09AA05 | ramipril 5 mg oral daily (**on-hold**, AKI) / 10 mg (active) | Rossi / Bianchi |
| N02BE01 | paracetamol 1 g IV q6h PRN | Rossi |
| B05BB01 | sodium chloride 0.9% 1,860 mL IV (in progress) | Rossi |
| B01AB05 | enoxaparin 20 mg SC daily | Rossi |
| C03DA01 | spironolactone 25 mg oral daily | Bianchi |
| C03CA01 | furosemide 40 mg IV q12h | Bianchi |
| R03BB04 | tiotropium 18 µg inhaled daily | Ricci |
| R03AC02 | salbutamol 2.5 mg nebulised PRN | Ricci |
| J01DD04 | ceftriaxone 2 g IV daily | Conti |
| J01CR02 | amoxicillin/clavulanic acid oral q8h | Greco |

### Other systems
- `http://terminology.hl7.org/CodeSystem/observation-category`: `vital-signs`, `laboratory`, `survey`
- `http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation`: `N`, `H`, `HH`
- `http://terminology.hl7.org/CodeSystem/v3-ActCode`: `IMP` (inpatient encounter)
- `http://terminology.hl7.org/CodeSystem/v2-0074`: `LAB`, `MB`, `RAD` (DiagnosticReport.category)
- `http://terminology.hl7.org/CodeSystem/location-physical-type`: `wa` (ward), `bd` (bed)
