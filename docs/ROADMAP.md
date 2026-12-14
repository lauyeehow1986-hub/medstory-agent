# MedStory Platform Roadmap

This roadmap tracks the evolution of **MedStory (`medstory-agent`)** from a verified **v0.6.1** Fat-MCP + Thin-Skill Storyboard-First engine into a multi-study, clinician-governed medical evidence library and zero-setup distribution package.

---

## Phase 1 — Distribution, Metadata Cleanup & `v0.6.1` Launch
**Goal:** Eliminate template placeholders, synchronize package/registry metadata, and make `medstory-mcp` trivial to inspect, install, and evaluate.

- [x] Replace `your-org` placeholders with `lauyeehow1986-hub` across `server.json`, `README.md` ownership marker, and `PUBLISHING.md`.
- [x] Align package versions (`0.6.1`) across `pyproject.toml`, `server.json`, `package.json`, and `CHANGELOG.md`.
- [x] Synchronize `.github/workflows/ci.yml` and `.github/workflows/release.yml` with the 14-case safety eval, `medstory-preflight`, `docs/` WCAG 2.2 AA Playwright audit, `handout.js`, and all 6 bundled Agent Skills.
- [x] Upgrade `README.md` with clear clinical positioning, CI/eval/WCAG badges, live storyboard & handout preview screenshots, and `uvx` quickstart.
- [x] Verify wheel/sdist packaging (`uv build`) and push annotated release tag `v0.6.1`.
- [x] Complete one-time PyPI OIDC Trusted Publisher binding & automated `mcp-publisher publish` on the Official MCP Registry (`io.github.lauyeehow1986-hub/medstory-mcp`).

---

## Phase 2 — Multi-Archetype Clinical Showcase Library *(Completed)*
**Goal:** Move beyond a single preclinical exemplar so clinicians, patients, and developers can see every deterministic MedStory visual module live on GitHub Pages.

- [x] **3 New Verified Real-World Guides** (alongside `prostate-ferroptosis`):
  1. **Open-Access Landmark RCT (`dapa-tavi-rct` · `full_text`)** — DAPA-TAVI (`PMID 43004293`, `N=1,222`), highlighting D3 100-person icon array (`23 vs 14 in 100`, 9 prevented), Year 1/3/5 horizon scrubber, multi-outcome QoL grid, and 5 locales (`en`, `zh-Hans`, `ms`, `ta` Tamil, `ar` RTL).
  2. **Continuous-Outcome MCID Trial (`preview-hba1c-mcid` · `local_pdf`)** — PREVIEW (`PMID 42021301`, `N=1,187`), showcasing the Before-vs.-After SVG Minimal Clinically Important Difference (MCID) gauge (`HbA1c %` + `mmol/mol`) across 4 locales.
  3. **Mainstream Health-News Hype Check (`tirzepatide-news-check` · `abstract_only`)** — ScienceDaily → BMJ (`PMID 42556854`, `N=52,971`), contrasting "60% lower risk" headline hype against `0.5%` (`NNT = 200`) + amber paywall disclosure across 4 locales.
- [x] **Evidence Library Hub (`docs/index.html` + `docs/library.js`):** CSP-safe accessible filtering by study archetype, source access, language (incl. Tamil `ta`), and review status, plus `.github/ISSUE_TEMPLATE/request-guide.yml` (*Request a Patient Guide*).
- [x] **Exit Gate:** All 4 bundles pass `npm run test:a11y` with `0` `@axe-core/playwright` violations across all locales and 320px/390px viewports.

---

## Phase 3 — First-Class Clinical Governance & Tamper-Evident Sign-Off *(Completed)*
**Goal:** Make human clinical oversight auditable and cryptographically bound to the compiled bundle rather than relying solely on draft banners.

- [x] **3-Tier Review Ladder (`clinical_ir.py`):** Upgraded `ReviewStatusType` to `ai_draft` | `clinician_reviewed` | `approved_for_patient_use` (plus legacy `clinician_verified`).
- [x] **Tamper-Evident `ClinicianSignOff` Schema:** Stores reviewer name, credentials, institution, UTC timestamp, 5-point safety checklist booleans, notes, and canonical `content_sha256` across outcomes, acts, `PanelBeat`s, actions, and doctor questions.
- [x] **Integrity Enforcement (`compiler.py` + `verify_gate.py`):** Recomputes `content_sha256` during compilation and WCAG/fidelity gating; automatically downgrades tampered or unsigned non-draft bundles back to `ai_draft` across web and A4 handouts (`clinician_signoff_integrity`).
- [x] **Human-in-the-Loop Tooling (`medstory-review` + `docs/CLINICIAN_REVIEW_SOP.md`):** Added `medstory-review inspect | sign | verify` CLI emitting a 1-page audit dossier and recompiling verified bundles, plus `test_wave6_clinician_governance.py`.

---

## Phase 4 — Standalone BYO-LLM CLI, Eval Expansion & Ecosystem Integration *(Completed)*
**Goal:** Lower barriers for clinical educators outside AI coding IDEs while tightening automated safety guarantees.

- [x] **BYO-LLM CLI (`mcp_server/cli.py` → `medstory`):** Added `medstory generate <PMID|URL|PDF|bundle> --provider dry-run|gemini|openai|ollama` plus `medstory eval`, `medstory preflight`, and `medstory review` driving the exact deterministic Fat-MCP pipeline.
- [x] **20-Case Clinical Safety Eval Harness (`eval_harness.py`):** Expanded from 14 to **20** automated cases covering `PanelBeat` numeric drift (`E15`), `zh-Hans` CPS pacing / `16:9` props / lazy SW video caching (`E16`), Tamil `கல்வித் துறை` / Indic SVG bounds (`E17`), tamper-evident `ClinicianSignOff` mutation detection (`E18`), unsigned status downgrade (`E19`), and GRIM forensic pre-screen blocking (`E20`).
- [x] **Forensic Pre-Screen & Manuscript Draft:** Added `forensic_bridge.py` (`check_grim_percentage_plausibility`, `screen_paper_forensic_integrity` wired into `medstory-review inspect` and `medstory generate`), Tamil `ED` trap rules in `readability.py`, and [METHODS_PAPER_DRAFT.md](METHODS_PAPER_DRAFT.md) for reproducibility and *JMIR*-style dissemination.
