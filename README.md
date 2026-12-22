<!-- mcp-name: io.github.lauyeehow1986-hub/medstory-mcp -->

# MedStory (`medstory-agent`)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-0b4f8c.svg)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab.svg)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/pyproject.toml)
[![MCP Surface](https://img.shields.io/badge/FastMCP-37%20Tools%20%C2%B7%203%20Resources%20%C2%B7%2010%20Skills-0b4f8c.svg)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/mcp_server/server.py)
[![Clinical Safety Evals](https://img.shields.io/badge/Safety%20Evals-20%2F20%20Passing-157347.svg)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/evals/run_eval_harness.py)
[![WCAG 2.2 AA](https://img.shields.io/badge/WCAG%202.2%20AA-0%20axe%20violations-157347.svg)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/tests/playwright/a11y.spec.mjs)

[![MedStory Patient Data Storytelling MCP server](https://mcprush.com/badge/medstory-patient-data-storytelling-mcp/card.svg)](https://mcprush.com/to/medstory-patient-data-storytelling-mcp?ref=badge)


**Turn any PubMed URL, DOI, local clinical PDF, or mainstream health-news article into a zero-CDN, multilingual, dyslexia-friendly patient data story, Interactive Kinetic Storyboard, Central Illustration with active-recall minigames, local HyperFrames MP4 explainer, and A4 clinic QR handout.**

**[Live Interactive Portal →](https://lauyeehow1986-hub.github.io/medstory-agent/)** · **[SPRINT v3 Studio →](https://lauyeehow1986-hub.github.io/medstory-agent/central-illustration-studio/index.html?case=sprint)** · **[Platform Roadmap →](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/docs/ROADMAP.md)** · **[Publishing Guide →](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/PUBLISHING.md)**

---

## Why MedStory Exists

Patients and caregivers routinely encounter paywalled journal jargon, misleading health headlines, relative-risk exaggeration, and mixed lab unit standards (`mg/dL` vs. `mmol/L`), while clinicians have little time to re-author patient handouts in multiple languages. Letting a raw LLM summarize a paper from scratch risks silent arithmetic errors, dropped side-effect context, unreadable walls of text, and dangerous `STOP` ↔ `CONTINUE` translation flips.

MedStory applies a strict **Fat-MCP + Thin-Skill** contract: **AI handles narrative clarity, never arithmetic or raw layout HTML**. Every ARR/RRR/NNT calculation, Hazard Ratio/Odds Ratio-to-absolute-risk conversion, Year 1/3/5 projection, 14-analyte lab conversion, MCID gauge, USP pictogram SVG, ISO QR code, readability gate, and blind back-translation polarity check executes deterministically inside typed `medstory-mcp` tools (`v0.8.0`), complemented by the 17-tool `medstory-studio-mcp` server for Central Illustrations, visual-finish verification, local HyperFrames bundles, and Whisper caption safety auditing.

---

## Live Evidence Library (`5` Guides · `4` Clinical Archetypes · `5` Languages)

Explore the **[Live Interactive Portal →](https://lauyeehow1986-hub.github.io/medstory-agent/)** featuring a filterable Evidence Library across all MedStory clinical archetypes (`en`, `zh-Hans`, `ms`, `ta`, `ar` RTL):
- **Landmark Heart Failure RCT (`DAPA-HF` · `PMID 31535829`):** *NEJM* trial (`N=4,744`, `23.5%` Asian participants) across 5 languages including **Tamil (`ta`)**, combining `21 vs 16 in 100` outcomes (`5` prevented), an anti-hype **KCCQ MCID gauge** (`+2.8` vs `5.0` threshold), and `abstract_only` + AstraZeneca funding disclosures.
- **Open-Access Landmark RCT (`DAPA-TAVI` · `PMID 43004293`):** Full-text heart valve diabetes trial (`N=1,222`, `23 vs 14 in 100`) across 5 languages including **Tamil (`ta`)**, with Year 1/3/5 horizon scrubber and multi-outcome QoL cards.
- **Continuous-Outcome MCID Trial (`PREVIEW` · `PMID 42021301`):** `local_pdf` HbA1c (`%` + `mmol/mol`) trial showcasing the Before-vs.-After SVG **Minimal Clinically Important Difference (MCID)** gauge.
- **Health-News Hype Check (`BMJ` · `PMID 42556854`):** Contrasts a *"60% lower risk"* ScienceDaily headline against observational reality (`0.5%` absolute gap, `NNT = 200`) and amber `abstract_only` paywall warning.
- **Preclinical Lab Reality Check (`Science` · `PMID 43165685`):** `0` human patients disclosure, NIH grant extraction, 12-beat storyboard, and narrated 16:9 MP4 explainers.

| Interactive Kinetic Storyboard (`PanelBeat`) | Printable A4 Clinic QR Handout |
|---|---|
| ![Interactive Kinetic Storyboard](https://raw.githubusercontent.com/lauyeehow1986-hub/medstory-agent/main/docs/assets/preview-storyboard.png) | ![A4 Printable Clinic QR Handout](https://raw.githubusercontent.com/lauyeehow1986-hub/medstory-agent/main/docs/assets/preview-handout.png) |

---

## Key Capabilities (v0.8.0)

- **Central Illustration, Minigame & Local HyperFrames Studio (`medstory-studio-mcp` · 17 Tools):** Adds `medstory-studio-mcp` (`mcp_server/medstory_mcp_server.py`) for EQUATOR epistemic claim validation, blind clinical re-audits, prompt-injection defense, `verify_visual_finish` (`Pillow`), zero-cost SVG wireframe animatics + `clinical_teardown.md`, Nano Banana 3 prompt packs, 3 active-recall minigames, local HyperFrames video manifests, Edge TTS/WebVTT planning (HTML5 `<`/`>`-escaped), and Whisper caption numeric-grounding gates. Explore the live **[SPRINT v3 Studio →](https://lauyeehow1986-hub.github.io/medstory-agent/central-illustration-studio/index.html?case=sprint)** and **[PREVIEW SETTINGS + 1080p MP4 Player →](https://lauyeehow1986-hub.github.io/medstory-agent/central-illustration-studio/preview.html)**.

- **Storyboard-First Dual-Output (`PanelBeat` + `scripts/render_storyboard_video.mjs`):** Unified learner-paced **Interactive Kinetic Storyboard Stage** (12–16 `PanelBeat`s bound to `ClinicalStoryIR` mechanism SVGs, cohort spotlights, 100-person icon arrays, harms/GRADE meters, and action panels; script-scaled captions `zh-Hans <= 9 CPS`, `en`/`ms`/`ar` `<= 20 CPS`; `<bdi>` RTL numeric isolation) paired with a collapsed secondary **"Watch, Download, or Share Video"** MP4 drawer compiled from the exact same DOM/SVG frames (`--profile=gentle|reduced`, `--aspect=16:9|9:16`, FFmpeg `loudnorm` CRF 26, lazy SW `RUNTIME_VIDEO_URLS` `206` Range caching).
- **Zero-CDN Offline PWA & Multi-Locale QR Handouts:** Strict air-gapped Content Security Policy (`default-src 'self'`), lean `<300 KB` Service Worker core precache (`sw.js`), pure-Python ISO/IEC 18004 QR SVG encoder, CSP-safe `handout.js`, and per-locale `handout_{locale}.html`.
- **Clinical Evidence & Bias Guardrails:** Automatic `abstract_only` vs. `full_text` disclosure banners, `ingest_local_pdf` (`pypdf`), PubMed `<GrantList>`/`<CoiStatement>` + Crossref `FundingAndCOI`, Cochrane `systematic[sb]` / OpenAlex systematic review context, Crossref Retraction Watch checks, and `CohortDemographics` (*"Were People Like Me Included?"*).
- **Clinical Safety & Multilingual Gatekeeping:** 14-analyte SI/conventional unit converter (`mmol/L`, `µmol/L`, `mmol/mol`), Continuous-Outcome MCID SVG gauge, Grade 6–8 English Plain Track + Easy Read (`<=15` words / `<=30` CJK chars), 6-locale UI/ARIA chrome (`en`, `zh-Hans`, `ms`, `ar` RTL, `ta`, `es`), GRIM forensic percentage plausibility pre-screening, and mandatory blind back-translation numeric parity + `STOP`/`CONTINUE` polarity lock (`20/20` safety evals).

---

## 30-Second Quickstart

### Option A — Run Anywhere via `uvx` (No Clone Required)
```bash
uvx --from medstory-agent medstory-mcp
uvx --from medstory-agent medstory-studio-mcp
```
Ready-to-use client configs are included for Antigravity IDE (`.agents/mcp.json`), Gemini CLI (`.gemini/settings.json`), Claude Code (`.mcp.json`), Cursor (`.cursor/mcp.json`), VS Code (`.vscode/mcp.json`), and FastMCP CLI (`fastmcp.json`).

### Option B — Local Workspace, 10 Agent Skills (6 Core + 4 v3 Studio) & Pre-Flight
```bash
git clone https://github.com/lauyeehow1986-hub/medstory-agent.git
cd medstory-agent
cp .env.example .env                             # Add optional NCBI/OpenAlex keys + contact email
./install.sh                                     # Windows PowerShell: .\install.ps1 (installs core skills)
uv run medstory-preflight --live-network         # Probe runtime, manifests, 20 safety evals & 6 biomedical APIs
npm run inspect:cli                              # Enumerate medstory-mcp (20 tools) + pair with medstory-studio-mcp (17 tools)
uv run python scripts/real_world_smoke.py https://pubmed.ncbi.nlm.nih.gov/31535829/
```

### Option C — Standalone BYO-LLM & Dry-Run CLI (`medstory`)
```bash
uv run medstory generate 31535829 --provider dry-run --locales en,zh-Hans --out dist/cli_smoke
uv run medstory generate 31535829 --provider gemini --locales en,zh-Hans,ms,ta --out dist/dapa-hf
uv run medstory eval
uv run medstory preflight --live-network
```
*(Supports `--provider dry-run|gemini|openai|ollama`, reading `GEMINI_API_KEY`, `OPENAI_API_KEY`/`OPENAI_BASE_URL`, or `OLLAMA_HOST` from `.env`.)*

---

## Architecture (`37` Tools · `3` Resources · `1` Prompt · `10` Skills)

### 1. Core Storytelling Server (`medstory-mcp` — 20 Tools)
```text
PubMed / PDF / News ──▶ ingest_medical_source / ingest_local_pdf + find_higher_level_evidence
                    ──▶ convert_hr_or_to_absolute_risk / compute_clinical_risk_and_units / project_time_horizons / MCID
                    ──▶ build_mechanism_diagram + resolve_ontology_glossary + list_clinical_pictograms
                    ──▶ audit_readability_and_easy_read (EN/CJK) + verify_backtranslation_safety (acts + PanelBeats)
                    ──▶ synthesize_synced_audio + export_remotion_video_spec (16:9 / 9:16 MP4 + WebVTT)
                    ──▶ compile_medstory_bundle(offline_mode=True) ──▶ verify_wcag_and_fidelity_gate + Playwright axe-core
```

### 2. Central Illustration & Video-Abstract Studio Server (`medstory-studio-mcp` — 17 Tools)
```text
Preflight / Safety  ──▶ medstory_doctor + audit_static_repo_security
                    ──▶ validate_clinical_claims (EQUATOR + epistemic tiers) + assess_readability_and_cognitive_load
                    ──▶ check_journal_central_illustration_spec + generate_wireframe_animatic_and_teardown
                    ──▶ build_nanobanana3_prompt_pack + verify_visual_finish (Pillow Okabe-Ito / whitespace)
                    ──▶ run_blind_clinical_audit + validate_storyboard_json + audit_wcag_and_okabe_ito
                    ──▶ generate_minigame_blueprint (3 modes) + generate_ai_disclosure_and_provenance
                    ──▶ build_hyperframes_video_bundle + build_local_voiceover_and_webvtt_plan
                    ──▶ audit_whisper_captions_against_storyboard + build_reav_video_abstract_recipe
```

- **MCP Resources:** `medstory://schemas/unit-factors`, `medstory://catalog/pictograms`, `medstory://schemas/panel-beat-spec`
- **MCP Prompt:** `medstory_from_url`
- **Core Skills (`skills/`, 6):** `medstory-orchestrator`, `medstory-clinical-evidence`, `medstory-plain-easy-read`, `medstory-safe-localization`, `medstory-a11y-multimodal`, `medstory-motion-storyboard`
- **v3 Studio & Video Skills (`.agents/skills/`, 4):** `medstory-central-illustration`, `medstory-interactive-storyboard`, `medstory-clinical-safety-auditor`, `medstory-reav-video-bridge`

---

## Clinician Governance & Tamper-Evident Sign-Off (`medstory-review`)

Every compiled guide defaults to **`ai_draft`**. Qualified clinicians can audit a 1-page verification dossier and attach a SHA-256 tamper-evident `ClinicianSignOff` attestation (`clinician_reviewed` or `approved_for_patient_use`) using `medstory-review`:

```bash
uv run medstory-review inspect dist/stories/<slug>
uv run medstory-review sign dist/stories/<slug> --reviewer "Dr. Name" --credentials "MBBS, MRCP" --status approved_for_patient_use
uv run medstory-review verify dist/stories/<slug>
```

Any post-approval edit to clinical numbers, acts, `PanelBeat`s, or actions invalidates `content_sha256`, failing `verify_wcag_and_fidelity_gate` and downgrading rendered web/handout badges back to `ai_draft`. See [Clinician Review SOP](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/docs/CLINICIAN_REVIEW_SOP.md).

---

## Verification & Governance Docs

- [Clinician Review & Sign-Off SOP](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/docs/CLINICIAN_REVIEW_SOP.md)
- [Methods Manuscript Draft (JMIR / JAMIA Open)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/docs/METHODS_PAPER_DRAFT.md)
- [Platform Roadmap (Phases 1–4)](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/docs/ROADMAP.md)
- [Publishing & Official MCP Registry Guide](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/PUBLISHING.md)
- [Changelog](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/CHANGELOG.md)
- [Contributing](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/CONTRIBUTING.md) · [Security Policy](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/SECURITY.md) · [Apache-2.0 License](https://github.com/lauyeehow1986-hub/medstory-agent/blob/main/LICENSE)

> **Medical Disclaimer:** MedStory translates published research into accessible plain-language summaries for education and shared clinical discussion. Generated stories are **AI drafts** unless explicitly reviewed by a qualified clinician and do not constitute personal medical advice.
