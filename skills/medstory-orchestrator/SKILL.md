---
name: medstory-orchestrator
description: Compiles any PubMed URL, DOI, local PDF, or health-news article into a 100% Zero-CDN Offline PWA, WCAG 2.2 AA/AAA, dyslexia-friendly (with narrated MP4 + WebVTT explainers), Easy Read, 6-locale multilingual patient data story with CSP-safe multi-locale A4 Clinic QR Handouts and Remotion 9:16 video props using MedStory v0.6 FastMCP.
license: Apache-2.0
compatibility: Requires Python 3.12+, uv, and medstory-mcp v0.6 (20 typed tools). Compatible with Antigravity Neon, Gemini Mini, Gemini CLI, Claude Code, and Cursor.
---

# MedStory v0.6 Orchestrator Workflow

Execute every stage in order. Delegate all clinical math, time-horizon projections, MCID gauges, mechanism SVG rendering, QR code generation, and HTML compilation to `medstory-mcp` tools so small models (Gemini Mini) and flagship orchestrators achieve identical clinical reliability.

1. **Ingest & Retraction Check:** Call `ingest_medical_source(url_or_id)` (or `ingest_local_pdf(pdf_path)` for clinician-supplied PDFs). Preserve `evidence_completeness` (`full_text` vs. `abstract_only` vs. `local_pdf`), `funding_and_coi`, and surface a red warning banner if retracted or under expression of concern.
2. **Bigger-Picture Cochrane Check:** Call `find_higher_level_evidence(pico_keywords)` to surface relevant Cochrane Database of Systematic Reviews or PubMed systematic reviews (`systematic[sb]`).
3. **Typed Evidence, Risk Math, Time Horizons & MCID:** Load `skills/medstory-clinical-evidence/SKILL.md`. Extract `cohort_demographics`, compute exact absolute risk arrays via `compute_clinical_risk_and_units(...)` or `convert_hr_or_to_absolute_risk(...)`, call `project_time_horizons(...)` for Year 1/3/5 views, call `evaluate_continuous_outcome_mcid(...)` for continuous endpoints, and populate `secondary_outcomes`.
4. **Biological Mechanism Diagram:** Call `build_mechanism_diagram(...)` with 3 to 5 everyday steps (optionally passing localized `role_badges` and `direction="rtl"` for RTL scripts) to compile accessible Mermaid (`accTitle`/`accDescr`) + inline WCAG SVG.
5. **Ontology Term Locking:** Call `resolve_ontology_glossary(medical_terms, target_locales)`.
6. **Dual-Track Storytelling:** Load `skills/medstory-plain-easy-read/SKILL.md`. Pick pictogram IDs from `list_clinical_pictograms()`, write 5 acts in `plain_track` + `easy_read_track` + Teach-Back cards, and pass `audit_readability_and_easy_read(..., locale=...)` for EVERY target locale (<=30 CJK chars / <=15 English words in Easy Read).
7. **Safe Multilingual Localization:** Load `skills/medstory-safe-localization/SKILL.md`. Populate `localized_ir` (translated metadata, mechanism diagram, harms, cohort, funding, and disclaimer) inside each non-English `PatientStoryboardJSON`, perform a blind back-translation to English, and pass `verify_backtranslation_safety(...)`.
8. **Audio, Storyboard Beats, Zero-CDN Offline Compile & Blocking Gates:** Load `skills/medstory-motion-storyboard/SKILL.md`. Decompose acts into `PanelBeat`s, call `synthesize_synced_audio(...)`, optionally render animated MP4s + `.vtt` tracks via `scripts/render_storyboard_video.mjs` (`--profile=gentle`), pass `audio_manifests`, `video_files`, and `video_vtt_files` into `compile_medstory_bundle(..., offline_mode=True)` (which emits Offline PWA `sw.js` with on-demand MP4 `206` Range caching + `manifest.webmanifest`, CSP-safe `handout.js` + per-locale A4 QR `handout.html` / `handout_{locale}.html`, and `remotion-props.json`), and verify `verify_wcag_and_fidelity_gate(...)` + `npm run test:a11y` return `passed == true` with 0 `@axe-core/playwright` violations across all locales, 6-locale UI/ARIA chrome, High-Contrast Dark, and 320px/390px viewports. Optionally run `run_clinical_safety_eval()` to confirm all 14 clinical safety checks pass.

See [pipeline_map.md](references/pipeline_map.md) for the complete data-flow map.
