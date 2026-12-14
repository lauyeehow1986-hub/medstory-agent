# MedStory: A Deterministic Fat-MCP + Thin-Skill Architecture for Accessible, Multilingual, and Clinician-Governed Patient Evidence Translation

**Target Venues:** *JMIR Medical Informatics* / *JAMIA Open* (Methods & Implementation Draft)  
**Repository:** `https://github.com/lauyeehow1986-hub/medstory-agent` · **PyPI:** `medstory-agent` (`0.7.1`) · **MCP Registry:** `io.github.lauyeehow1986-hub/medstory-mcp`

---

## Abstract

**Background:** Patients frequently confront paywalled journal articles, relative-risk exaggeration in health news, incompatible laboratory units (`mg/dL` vs. `mmol/L`), and low-accessibility PDFs. Direct summarization by general-purpose large language models (LLMs) risks arithmetic hallucination, loss of adverse-event and demographic generalization context, high reading grade levels, and dangerous `STOP` ↔ `CONTINUE` medication polarity reversals during non-English translation.

**Objective:** Design, verify, and evaluate an open-source **Fat-MCP + Thin-Skill** architecture that separates semantic narrative drafting from deterministic biomedical computation, multilingual safety gating, WCAG 2.2 AA multimodal rendering, and tamper-evident clinical governance.

**Methods:** We implemented `MedStoryMCP` (20 typed FastMCP tools, 3 MCP resources, 1 prompt template, and 6 portable Agent Skills) paired with a zero-CDN static compiler, shared-DOM `PanelBeat` kinetic storyboard renderer (`scripts/render_storyboard_video.mjs`), a standalone bring-your-own-LLM CLI (`medstory generate|eval|preflight|review`), and a 20-case automated safety evaluation harness. Quantitative calculations (2×2 ARR/RRR/NNT, Bossuyt/Cochrane HR/OR-to-absolute-risk transformations, constant-hazard 1/3/5-year extrapolations, Minimal Clinically Important Difference [MCID] gauges, 14-analyte SI/conventional unit conversions, and GRIM percentage plausibility checks) execute strictly outside LLM prose. Generated stories enter as `ai_draft` and support a 3-tier governance workflow (`ai_draft` → `clinician_reviewed` → `approved_for_patient_use`) bound via canonical `content_sha256` digests.

**Results:** Across 4 real-world study archetypes compiled offline into 5 languages (`en`, `zh-Hans`, `ms`, `ta`, `ar` RTL)—an open-access cardiovascular RCT (*DAPA-TAVI*, `N=1,222`), a continuous HbA1c MCID trial (*PREVIEW*, `N=1,187`), a paywalled mainstream news-hype observational cohort (`N=52,971`), and a preclinical laboratory report (`PMID 43165685`, `0` human patients)—all 20 automated clinical safety evaluation cases passed (`100.0%`), and headless Playwright + `@axe-core/playwright` audits recorded `0` WCAG 2.2 AA violations across light, pastel-blue, high-contrast dark, Wide Dyslexia Spacing, and `320px`/`390px` mobile reflow viewports.

**Conclusions:** Constraining LLM agents to a deterministic Model Context Protocol server combined with script-scaled `PanelBeat` storyboards, blind back-translation polarity gates, and cryptographic clinician sign-off enables scalable, reproducible patient evidence communication without sacrificing numerical fidelity or accessibility.

---

## 1. System Architecture

1. **Deterministic Computation Layer (`mcp_server/tools/`):** Ingestion (`ingest_medical_source`, `ingest_local_pdf`, `find_higher_level_evidence`), epidemiological math (`compute_clinical_risk_and_units`, `convert_hr_or_to_absolute_risk`, `project_time_horizons`, `evaluate_continuous_outcome_mcid`, `convert_lab_unit`), forensic integrity pre-screening (`check_grim_percentage_plausibility`, `screen_paper_forensic_integrity`), and ontology locking (`resolve_ontology_glossary`).
2. **Storyboard-First Dual-Output (`PanelBeat`):** Each 5-act narrative decomposes into 12–16 learner-paced `PanelBeat` frames bound directly to deterministic SVG/DOM components (`mechanism_step`, `cohort_spotlight`, `icon_array_compare`, `harms_grade_meter`, `action_panel`) with script-calibrated reading speeds (`zh-Hans <= 9 CPS`, Latin/Arabic `<= 20 CPS`), bidirectional numeric isolation (`<bdi>`), and synchronized MP4/WebVTT export (`--profile=gentle|reduced`, `--aspect=16:9|9:16`).
3. **Multilingual & Readability Gates:** Enforces Flesch-Kincaid Grade `<= 8.0`, Easy Read `<= 15` English words / `<= 30` CJK characters, locale-specific clinical idiom traps (`zh`, `ms`, `ta`, `es`, `ar`), and blind back-translation numeric + `STOP`/`CONTINUE` polarity invariance (`verify_backtranslation_safety`).
4. **Tamper-Evident Clinical Governance (`ClinicianSignOff`):** Canonical `content_sha256` fingerprinting across clinical outcomes, acts, `PanelBeat`s, patient actions, and doctor questions guarantees any post-approval edit automatically invalidates approval back to `ai_draft`.

---

## 2. Evaluation & Reproducibility Artifacts

- **Safety Eval Harness (`evals/run_eval_harness.py`):** `20/20` reproducible pass rate covering retraction alerts, preclinical hype deltas, Cox/Cochrane ratio traps, triglyceride/cholesterol MW isolation, JAMA polarity/ED traps, CJK & Tamil readability/idiom checks, `PanelBeat` numeric drift, tamper-evident sign-off invalidation, and GRIM forensic checks.
- **Automated Accessibility CI:** `@axe-core/playwright` WCAG 2.2 AA verification across English, Simplified Chinese (`zh-Hans`), Malay (`ms`), Tamil (`ta`), and Arabic RTL (`ar`) including printable A4 QR handouts (`handout*.html`).
