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
- [ ] Complete one-time PyPI OIDC Trusted Publisher binding & `mcp-publisher publish` on the Official MCP Registry.

---

## Phase 2 — Multi-Archetype Clinical Showcase Library
**Goal:** Move beyond a single preclinical exemplar so clinicians, patients, and developers can see every deterministic MedStory visual module live on GitHub Pages.

- **3 New Verified Real-World Guides** (alongside `prostate-ferroptosis`):
  1. **Open-Access Landmark RCT (`full_text`)** — cardiovascular/diabetes/oncology trial highlighting Asian/regional cohort data, D3 100-person icon array, Year 1/3/5 horizon scrubber, multi-outcome QoL grid, and `en` / `zh-Hans` / `ms` / `ta` / `ar` support.
  2. **Continuous-Outcome MCID Trial** — HbA1c (`%` + `mmol/mol`) or blood pressure (`mmHg`) trial showcasing the Before-vs.-After SVG Minimal Clinically Important Difference (MCID) gauge.
  3. **Mainstream Health-News Hype Check** — news headline traced to primary PMID/DOI demonstrating `news_hype_delta` and `abstract_only` amber paywall disclosure.
- **Evidence Library Hub (`docs/index.html`):** Add accessible vanilla-JS filtering by study archetype, `evidence_completeness`, language, and `review_status`, plus a GitHub Issue template (*Request a Patient Guide*).
- **Exit Gate:** All 4 bundles return HTTP 200 on GitHub Pages and pass `npm run test:a11y` with 0 `@axe-core/playwright` violations across all locales and 320px/390px viewports.

---

## Phase 3 — First-Class Clinical Governance & Tamper-Evident Sign-Off
**Goal:** Make human clinical oversight auditable and cryptographically bound to the compiled bundle rather than relying solely on draft banners.

- **3-Tier Review Ladder (`clinical_ir.py`):** Upgrade `ReviewStatusType` to `ai_draft` → `clinician_reviewed` → `approved_for_patient_use`.
- **Tamper-Evident `ClinicianSignOff` Schema:** Store reviewer name/credentials, institution, UTC timestamp, completed review checklist items, notes, and a deterministic `content_sha256` over numeric outcomes, acts, and `PanelBeat`s.
- **Integrity Enforcement (`verify_gate.py`):** Recompute `content_sha256` during compilation and verification; automatically downgrade display status back to `ai_draft` (and fail strict approval gates) if any clinical figure or copy changed after sign-off.
- **Human-in-the-Loop Tooling:** Ship `CLINICIAN_REVIEW_SOP.md` plus a local verification helper emitting a 1-page clinician audit summary (absolute numbers, harms, GRADE, back-translation diffs, funding/COI).

---

## Phase 4 — Standalone BYO-LLM CLI, Eval Expansion & Research Publication
**Goal:** Lower barriers for clinical educators outside AI coding IDEs while tightening automated safety guarantees.

- **BYO-LLM CLI (`medstory generate <PMID|URL|PDF>`):** Optional CLI extra (`--provider gemini|openai|ollama`) orchestrating the same 6 skills and 20 deterministic FastMCP tools cleanly without manual IDE prompting.
- **20-Case Clinical Safety Eval Harness:** Expand from 14 to 20+ adversarial cases covering `PanelBeat` script CPS/line-wrap bounds, Tamil (`ta`) clinical idioms/readability, tamper-evident sign-off downgrade, and `render_mp4` spec parity.
- **Ecosystem & Methods Manuscript:** Optional upstream triage integration with forensic literature auditing and a reproducible evaluation study (*JMIR* / *JAMIA Open*) benchmarking deterministic `ClinicalStoryIR` + `PanelBeat` safety gates across multiple scripts.
