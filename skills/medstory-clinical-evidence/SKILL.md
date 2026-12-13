---
name: medstory-clinical-evidence
description: Extracts structured PICO, CONSORT 2025 study design, GRADE certainty, HR/OR/RR-to-absolute risk arrays, 14-analyte lab conversions, and News Headline vs. Study Hype Deltas from biomedical publications.
license: Apache-2.0
---

# Clinical Evidence Extraction Rules

- **Source Completeness & Paywall Disclosure:** Call `ingest_medical_source` (or `ingest_local_pdf` for clinician-supplied PDFs) and always preserve `evidence_completeness` (`full_text` vs. `abstract_only` amber paywall notice vs. `local_pdf`), retraction status, and `funding_and_coi` (`<GrantList>`, `<CoiStatement>`, Crossref funders).
- Always report **absolute risks first** using a single consistent denominator (per 100 or per 1,000 people) for BOTH benefits and harms (CONSORT 2025, RIVA-C, IPDAS).
- Extract `cohort_demographics` (age range, sex split, regional/Asian representation, and key exclusion criteria) for Act 2 *"Were People Like Me Included?"*.
- When a cardiology/oncology paper reports a **Hazard Ratio (HR)** or **Odds Ratio (OR)** rather than raw 2x2 counts, ALWAYS call `convert_hr_or_to_absolute_risk(...)` using the control arm's baseline event rate over the study follow-up window—never treat an HR or OR as a direct Risk Ratio when baseline risk exceeds 10%. Use `project_time_horizons(...)` for Year 1/3/5 trajectories and `evaluate_continuous_outcome_mcid(...)` for continuous outcomes (HbA1c, blood pressure, pain, weight).
- Classify GRADE certainty (`high`, `moderate`, `low`, `very_low`) and explain *why* in everyday words.
- When the input was a health news article, explicitly state the **Headline vs. Study Hype Delta**.
- Never convert clinical lab units in prose; always call `convert_lab_unit`, `compute_clinical_risk_and_units`, `convert_hr_or_to_absolute_risk`, or `evaluate_continuous_outcome_mcid`.

See [grade_and_units.md](references/grade_and_units.md) for exact analyte conversion factors and HR/OR equations.
