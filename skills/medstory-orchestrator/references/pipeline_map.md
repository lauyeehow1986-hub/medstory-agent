# MedStory v0.6 Fat-MCP / Thin-Skill Storyboard-First Pipeline Map

**Surface:** `20` typed MCP tools · `3` MCP resources (`unit-factors`, `pictograms`, `panel-beat-spec`) · `1` MCP prompt (`medstory_from_url`) · `6` portable Agent Skills.

1. **Preflight & Safety Eval (`run_preflight_check`, `run_clinical_safety_eval`)**: Audits Python 3.12+/uv/Node/FFmpeg runtime, 6 biomedical APIs, `server.json` + 6 skill manifests, `scripts/render_storyboard_video.mjs`, and the 14-case clinical safety harness.
2. **Ingest (`ingest_medical_source`, `ingest_local_pdf`)**: PubMed + Europe PMC (`evidence_completeness`: `full_text` vs `abstract_only` amber paywall banner vs `local_pdf`) + OpenAlex + Crossref Retraction Watch + ClinicalTrials.gov v2 + Trafilatura + `<GrantList>`/`<CoiStatement>` `funding_and_coi`.
3. **Systematic Context (`find_higher_level_evidence`)**: PubMed `systematic[sb]` + `"Cochrane Database Syst Rev"[Journal]` + OpenAlex Reviews.
4. **Deterministic Math & MCID (`convert_lab_unit`, `compute_clinical_risk_and_units`, `convert_hr_or_to_absolute_risk`, `evaluate_continuous_outcome_mcid`, `project_time_horizons`)**: 100- & 1,000-person icon arrays, Year 1/3/5 scrubber, continuous MCID gauge, 14-analyte SI/US unit converter, and structured `cohort_demographics`.
5. **Everyday Biology (`build_mechanism_diagram`)**: Accessible Mermaid (`accTitle`/`accDescr`) + zero-CDN inline SVG (`role="img"`, `<title>`, `<desc>`) supporting `role_badges`, `direction="rtl"`, and `data-node-index`/`.mech-edge` `PanelBeat` spotlight hooks.
6. **Ontology & Literacy (`resolve_ontology_glossary`, `list_clinical_pictograms`, `audit_readability_and_easy_read`)**: SNOMED CT / ICD-11 / MedlinePlus Connect locking, Grade <= 8.0 English prose, Easy Read <= 15 English words / <= 30 CJK chars, and multilingual clinical idiom traps (`en`, `zh-Hans`, `ms`, `ta`, `es`, `ar`).
7. **Localization & Polarity Lock (`verify_backtranslation_safety`)**: Populates `localized_ir`, runs blind English back-translation, and enforces 100% numeric parity (acts + `PanelBeat.spatial_label` / `spoken_line`) and STOP/CONTINUE action polarity invariance.
8. **Storyboard-First Dual-Output (`medstory-motion-storyboard`)**:
   - `synthesize_synced_audio` -> WebVTT + DOM cue manifests (`easy_read` preferred).
   - `export_remotion_video_spec(..., motion_profile="gentle"|"reduced", aspect_ratio="16:9"|"9:16", render_mp4=True|False)` -> script-paced `remotion-props.json` + optional `scripts/render_storyboard_video.mjs` (`window.__medstorySeek(p)` + FFmpeg `loudnorm` / CRF 26 MP4 + 12-cue WebVTT).
9. **Zero-CDN Compile & Standalone Handout (`compile_medstory_bundle`, `generate_clinic_handout`)**:
   - Emits Interactive Kinetic Storyboard (`#guided-visual-canvas`, `#guided-beat-rail`, `#btn-guided-captions`), collapsed `<details id="video-mp4-drawer">`, lean PWA `sw.js` (`<300 KB` core precache + on-demand `RUNTIME_VIDEO_URLS` `206` Range slicing), `manifest.webmanifest`, CSP-safe `handout.js` + per-locale A4 QR `handout_{locale}.html`.
10. **Blocking Gates (`verify_wcag_and_fidelity_gate` + `npm run test:a11y`)**: Verifies numeric parity, CSP zero-CDN mode, Kinetic Storyboard & collapsed MP4 drawer hooks, lazy SW video cache, 6-locale UI/ARIA chrome, High-Contrast Dark, 320px/390px reflow, and 0 `@axe-core/playwright` violations.
