# MedStory-Agent v2 SWOT & `reav`-Hardened Gap Closure Matrix

| Gap ID | Gap / Threat Area | Automated MCP Gate | v2 Target Threshold |
|---|---|---|---|
| GAP-01 | Clinical Factuality & EQUATOR Anchoring | `validate_clinical_claims` + `run_blind_clinical_audit` | 100% beats bound to EQUATOR metadata + `evidence_tier` + blind numeric verification |
| GAP-02 | Dual-Audience Readability & Narrative Backfire | `assess_readability_and_cognitive_load` | Patient FK Grade ≤ 6.5; overlay ≤ 10 words; absolute risk + shared-decision cue |
| GAP-03 | AI Provenance, Primary-Data Ban & Disclosure | `generate_ai_disclosure_and_provenance` | `contains_primary_research_data == false`; ICMJE/COPE text; C2PA + SynthID |
| GAP-04 | GitHub Pages Secret Security & Preflight | `medstory_doctor` + `audit_static_repo_security` | 0 leaked keys; env-var names only; BYOK or Cloudflare Worker proxy |
| GAP-05 | Visual Finish & Anti-Text-Garble Gate (`reav` pattern) | `verify_visual_finish` + `generate_wireframe_animatic_and_teardown` | Zero-cost animatic validated first; PNG passes resolution, whitespace, Okabe-Ito & clutter thresholds |
| GAP-06 | Prompt-Injection on Ingested Clinical Media (`reav` pattern) | `run_blind_clinical_audit` | 0 injection patterns; all source media classified as untrusted evidence |
| GAP-07 | WCAG 2.2 AA, Touch Parity & Colorblind Safety | `audit_wcag_and_okabe_ito` | Contrast ≥ 4.5:1; targets ≥ 24px; tri-modal + reduced-motion + Screen-Reader List View |
