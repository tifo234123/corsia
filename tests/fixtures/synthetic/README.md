# Test fixtures: synthetic ward (Internal Medicine 2, 11 Dec 2026)

Used only by the test suite and the README screenshots. The app and the API never load these files
unless you point `CORSIA_DATA_DIR` at this folder yourself.

Invented people and values only. No real patient data. Every resource carries
`meta.tag = data-origin|synthetic`, which must keep it away from any production alert path.

"Now" in this world is **2026-12-11 09:41 Europe/Rome** (`+01:00`). The numbers follow the UI mock-up
(see `docs/screenshots/`), so the scores the platform computes match what the mock-up shows.

The JSON files are generated. Edit `tests/fixtures/generate_synthetic.py`, then run it from the repo root:

```
.venv/Scripts/python.exe tests/fixtures/generate_synthetic.py
```

The generator checks before writing that every resource has an `id`, a `meta.versionId` and a
`subject` (or `patient`, for AllergyIntolerance), that ids are unique, that every `reference`
resolves inside the bundle set, that no clinical time is after "now", and that `issued` is not before
the effective time. The test `services/bff/tests/test_bff_data.py` checks the same after loading
the files into `InMemoryFhirStore`.

## Files

| File | Contents |
|---|---|
| `ward-im2.json` | `Location/im2` (the ward) and one `Location` per occupied bed (`im2-bed-03`, `-04`, `-07`, `-12`, `-15`) |
| `rossi-maria.json` | Maria Rossi, 74 F, Bed 7. Full 24 h vitals, labs, urine output, cultures, reviews, meds |
| `bianchi-giorgio.json` | Giorgio Bianchi, 81 M, Bed 12 (other team). Potassium 4.6 → 5.6 on ramipril + spironolactone |
| `ricci-paolo.json` | Paolo Ricci, 77 M, Bed 4. COPD exacerbation, hypercapnic; SpO2 scale 2 on 2 L/min oxygen; prednisone day 4 of 5 |
| `conti-anna.json` | Anna Conti, 66 F, Bed 3. Pneumonia improving; WBC 16.4 → 11.2; chest X-ray report |
| `greco-sara.json` | Sara Greco, 58 F, Bed 15. Cellulitis resolving; CRP 142 → 38; discharge planned |

`Patient.id` is the patient key used everywhere else (`rossi-maria`). Bed numbers sit on
`Location.identifier` (system `https://corsia.example/fhir/sid/bed`), reached from
`Encounter.location[0].location`. Resource ids are `<patient-key>-<kind>-<yyyymmdd-hhmm>` for observations.

## Maria Rossi's story (Bed 7)

CKD stage 3a (baseline creatinine 1.0 mg/dL, eGFR 59) and hypertension on ramipril. In the ER on 9 Dec
21:15 with vomiting and poor intake: IV saline 83 mL/h and ondansetron as needed; ramipril held from
admission (vomiting, then AKI). On the ward (Bed 7) from 10 Dec 01:45. Creatinine 1.6 on 10 Dec
(KDIGO stage 1); urinary catheter for hourly output; enoxaparin 20 mg (creatinine clearance about 30).

Fever from the evening of 10 Dec. NEWS2 (computed, not stored) reaches **5 at 21:00** and an **urgent ward
review at 21:15** is documented (`ClinicalImpression`): no clear source, lactate 1.4 at 22:00, paracetamol
21:30, hourly NEWS2, call at once if NEWS2 reaches 7. NEWS2 stays 5-6 until 01:00. At **02:00** she is
newly confused with SpO2 91% on air, SBP 98: NEWS2 **crosses 7 for the first time, at its peak of 13**.
Doctor paged 02:00; oxygen 2 L/min 02:05; emergency review 02:15; sepsis order set signed 02:25; blood
cultures 02:30 and 02:35 with sepsis bloods (lactate **4.1**, result 02:45), catheter urine culture 02:40;
0.9% saline 1,860 mL (30 mL/kg) over 3 h from 02:45; **first meropenem dose 1 g at 02:55** (within 1 h of
NEWS2 >= 7), full dose because the first dose is not reduced for kidney function. Creatinine 2.2 at 02:30
(eGFR 23, Cockcroft-Gault 22 mL/min) sets the maintenance dose: meropenem 500 mg every 12 h from 14:55.
Repeat lactate 2.9 at 04:40, paracetamol 03:30, oxygen off 05:30, confusion resolved by 05:00.
NEWS2 is **6 at 08:00**; creatinine 2.4 at 07:30 (KDIGO stage 2); lactate 2.3 at 09:30.

### NEWS2, hour by hour (computed by `corsia_scores` from the stored vitals)

| 10 Dec | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NEWS2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 2 | 2 | 3 | **5** | 5 | 6 |

| 11 Dec | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 |
|---|---|---|---|---|---|---|---|---|---|
| NEWS2 | 6 | 6 | **13** | 11 | 11 | 7 | 6 | 6 | **6** |

02:00 = RR 24 (2) + SpO2 91% air (3) + air (0) + SBP 98 (2) + HR 116 (2) + new confusion (3) + 38.9 °C (1).
08:00 = RR 21 (2) + SpO2 95% air (1) + air (0) + SBP 108 (1) + HR 102 (1) + alert (0) + 38.1 °C (1).
03:00-05:00 include 2 points for oxygen. No single parameter scores 3 before 02:00.

| Analyte | Values (collection time; result times are in `Observation.issued`) |
|---|---|
| Creatinine (mg/dL) | 1.0 (14 Nov, outpatient baseline) · 1.1 (9 Dec 21:40) · 1.6 (10 Dec 06:10) · 2.2 (11 Dec 02:30) · **2.4 (11 Dec 07:30)** |
| Lactate (mmol/L) | 1.4 (10 Dec 22:00) · **4.1 (11 Dec 02:30, result 02:45, critical)** · 2.9 (04:40) · 2.3 (09:30, result 09:40) |
| CRP (mg/L) | 24 (9 Dec) · 88 (10 Dec) · 186 (11 Dec 02:30) |
| Potassium (mmol/L) | 4.4 (10 Dec 06:10) · 4.7 (11 Dec 02:30) · 4.9 (11 Dec 07:30) |
| WBC (10⁹/L) | 11.8 (10 Dec) · 16.2 (11 Dec 02:30) |
| Urine output | hourly, 10 Dec 10:00 – 11 Dec 09:00; 6 h blocks 450 / 380 / 210 / 320 mL; 25 mL in the last hour |
| Blood cultures | 2 sets, 02:30 and 02:35: no growth at 6 h (preliminary, 08:30) |
| Urine culture | catheter sample 02:40: in the laboratory (`registered`) |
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
  `effectiveDateTime` is the collection time and `issued` the result time (blood gas about 10 min,
  central laboratory about 50 min, unless stated).
- **Reviews:** a documented clinical review is a `ClinicalImpression` (Rossi: 10 Dec 21:15, 11 Dec 02:15).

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
| 2524-7 | Lactate [Moles/volume] in Serum or Plasma | `mmol/L` |
| 1988-5 | C reactive protein [Mass/volume] in Serum or Plasma | `mg/L` |
| 2823-3 | Potassium [Moles/volume] in Serum or Plasma | `mmol/L` |
| 6690-2 | Leukocytes [#/volume] in Blood by Automated count | `10*9/L` |
| 2019-8 | Carbon dioxide [Partial pressure] in Arterial blood | `kPa` |
| 600-7 | Bacteria identified in Blood by Culture | coded |
| 630-4 | Bacteria identified in Urine by Culture | coded (no result yet) |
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
| 14669001 | Acute kidney injury | Condition (Rossi) |
| 91302008 | Sepsis | Condition (Rossi, provisional) |
| 195951007 | Acute exacerbation of chronic obstructive pulmonary disease | Condition (Ricci) |
| 764146007 | Penicillin | AllergyIntolerance.code |
| 271807003 | Eruption of skin (rash) | AllergyIntolerance.reaction |
| 716186003 | No known allergy | AllergyIntolerance.code |
| 248234008 / 130987000 / 300202002 / 450847001 / 422768004 | Alert / Acute confusion / Voice / Pain / Unresponsive | ACVPU |
| 264868006 | No growth | blood culture value |
| 47625008 / 26643006 / 34206005 / 447694001 / 46713006 | IV / oral / subcutaneous / respiratory tract (inhaled, nebulised) / nasal | dosage route |

### ATC (MedicationRequest / MedicationAdministration `medicationCodeableConcept`)
| Code | Substance | Patient |
|---|---|---|
| J01DH02 | meropenem 1 g IV first dose (completed, 02:55) then 500 mg IV q12h from 14:55 (active) | Rossi |
| C09AA05 | ramipril 5 mg oral daily (**on-hold** from admission) / 10 mg (active) | Rossi / Bianchi |
| N02BE01 | paracetamol 1 g IV q6h PRN, max 3 g/24 h (given 21:30 and 03:30) | Rossi |
| B05BB01 | sodium chloride 0.9%: 83 mL/h maintenance (active); 1,860 mL over 3 h (completed 05:45) | Rossi |
| A04AA01 | ondansetron 4 mg IV q8h PRN | Rossi |
| V03AN01 | oxygen 2 L/min nasal (Rossi 02:05-05:30, completed; Ricci, active, target 88-92%) | Rossi / Ricci |
| B01AB05 | enoxaparin 20 mg SC daily | Rossi |
| C03DA01 | spironolactone 25 mg oral daily | Bianchi |
| C03CA01 | furosemide 40 mg IV q12h | Bianchi |
| R03BB04 | tiotropium 18 µg inhaled daily | Ricci |
| R03AC02 | salbutamol 2.5 mg nebulised (air-driven) PRN | Ricci |
| H02AB07 | prednisone 40 mg oral daily, 8-12 Dec | Ricci |
| J01DD04 | ceftriaxone 2 g IV daily | Conti |
| J01CR02 | amoxicillin/clavulanic acid 875/125 mg oral q8h | Greco |

### Other systems
- `http://terminology.hl7.org/CodeSystem/observation-category`: `vital-signs`, `laboratory`, `survey`
- `http://terminology.hl7.org/CodeSystem/condition-ver-status`: `confirmed`, `provisional`
- `http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation`: `N`, `H`, `HH`
- `http://terminology.hl7.org/CodeSystem/v3-ActCode`: `IMP` (inpatient encounter)
- `http://terminology.hl7.org/CodeSystem/v2-0074`: `LAB`, `MB`, `RAD` (DiagnosticReport.category)
- `http://terminology.hl7.org/CodeSystem/location-physical-type`: `wa` (ward), `bd` (bed)
