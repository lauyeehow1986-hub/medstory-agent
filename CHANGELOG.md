# Changelog

All notable changes to `medstory-agent` are documented in this file.

## [0.8.1] — PyPI README Refresh (37 Tools & 10 Skills)
- Refreshed `README.md` snapshot published on PyPI to reflect **37 MCP tools** (`20` in `medstory-mcp` + `17` in `medstory-studio-mcp`), **10 portable Agent Skills** (`6` core + `4` v3 Studio), and live **SPRINT v3 Studio** links.

## [0.8.0] — MedStory v3 Studio MCP, Local HyperFrames & SPRINT Showcase
- **New `medstory-studio-mcp` Entry Point (`mcp_server/medstory_mcp_server.py`, 17 Tools):** Exposed as a first-class console script (`uvx --from medstory-agent medstory-studio-mcp`) alongside `medstory-mcp` (`20` tools), bundling `.agents/skills` inside the wheel/sdist and requiring `pillow>=10.0.0`. Covers `medstory_doctor`, `audit_static_repo_security`, EQUATOR epistemic claim validation, blind clinical re-audits, `verify_visual_finish`, zero-cost wireframe animatics & `clinical_teardown.md`, Nano Banana 3 prompt packs, 3 minigame blueprints, local HyperFrames video manifests, Edge TTS/WebVTT planning, and Whisper caption safety auditing.
- **HTML5-Safe WebVTT Escaping & SVG Headline Wrapping:** Escapes `&`, `<`, and `>` inside generated WebVTT cue text (`P&lt;0.001`) so Chromium `<track>` overlays never truncate clinical comparisons while preserving visible-length checks (`html.unescape`) for the 42-char WCAG cue limit (`test_14_webvtt_escapes_angle_brackets_for_html5_track_safety`). Added 2-line `<tspan>` SVG headline wrapping and mobile `375×812` `<select>` flex wrapping in the Studio.
- **Live GitHub Pages SPRINT Showcase (`PMID 26551272`):** Published the SPRINT Trial v3 Central Illustration case (`?case=sprint`), strict-CSP `PREVIEW SETTINGS` Studio (`preview.html`), optimized 2×2 filmstrip, and playable 36s `1920×1080` local HyperFrames MP4 + audited WebVTT captions with HTTP `206` byte-range test server support.

## [0.7.1] — PyPI README Rendering & Project URLs
- Replaced relative image and documentation URLs in `README.md` with absolute GitHub URLs (`raw.githubusercontent.com` / `github.com/.../blob/main/...`) so screenshots and links render cleanly on PyPI.
- Added `[project.urls]` (`Homepage`, `Repository`, `Documentation`, `Issues`, `Changelog`) in `pyproject.toml`.

## [0.7.0] — Platform Roadmap Phases 2–4 (Evidence Library, Governance, CLI & 20-Case Evals)
- **4-Archetype Evidence Library & Filterable Portal (`docs/index.html`):** Published *DAPA-TAVI* (5 locales incl. Tamil `ta`), *PREVIEW HbA1c MCID*, *Tirzepatide News Reality Check*, alongside *Prostate Ferroptosis* MP4s, CSP-safe `docs/library.js`, and `.github/ISSUE_TEMPLATE/request-guide.yml`.
- **3-Tier Clinical Governance & Tamper-Evident Sign-Off (`medstory-review`):** Upgraded `ReviewStatusType`, added canonical `content_sha256`-bound `ClinicianSignOff` verification across `compiler.py`, `verify_gate.py`, UI/handout templates, and `docs/CLINICIAN_REVIEW_SOP.md`.
- **Standalone BYO-LLM CLI (`medstory`), Forensic Pre-Screen & 20-Case Eval Harness:** Added `mcp_server/cli.py` (`generate --provider dry-run|gemini|openai|ollama`, `eval`, `preflight`, `review`), `mcp_server/tools/forensic_bridge.py` (`check_grim_percentage_plausibility`, `screen_paper_forensic_integrity`), Tamil `கல்வித் துறை` / `ED` trap rules, expanded evals from `14` to **`20`** cases, and drafted `docs/METHODS_PAPER_DRAFT.md`.

## [0.6.1] — Storyboard-First Dual-Output (`PanelBeat`), MCP & 6-Skill Upgrade
- **Unified Interactive Kinetic Storyboard (`PanelBeat`) + Collapsed MP4 Drawer:** Replaced generic vertical slideshow + stacked video duplication with a single learner-paced Kinetic Storyboard Stage (`12–16` `PanelBeat`s bound to `ClinicalStoryIR` mechanism SVGs, cohort spotlights, 100-person icon arrays, harms/GRADE meters, and action panels) plus a secondary collapsed `<details id="video-mp4-drawer">` (`16:9` / `9:16` MP4 + 12-cue WebVTT).
- **Zero-New-Deps Shared-DOM Video Renderer (`scripts/render_storyboard_video.mjs`):** Captures `window.__medstorySeek(p)` across the live PWA canvas and compiles `loudnorm` / CRF 26 MP4s (`--profile=gentle|reduced`, `--aspect=16:9|9:16`), wired directly into `export_remotion_video_spec(..., motion_profile=..., aspect_ratio=..., render_mp4=...)`.
- **Lean SW Precache (`sw.js`) & Multi-Locale CSP-Safe Handouts:** Keeps `PRECACHE_URLS` `<300 KB`, serves `.mp4` via on-demand `RUNTIME_VIDEO_URLS` with HTTP `206` Range slicing, and adds per-locale A4 QR `handout_{locale}.html` with external `handout.js`.
- **Updated MCP Surface & All 6 Portable Skills:** Added `@mcp.resource("medstory://schemas/panel-beat-spec")`, added `medstory-motion-storyboard` skill, synced all 6 `skills/medstory-*` packages and `install.ps1`/`install.sh`, and extended `verify_wcag_and_fidelity_gate` & `medstory-preflight` for Storyboard-First checks.

## [0.6.0] — Final Pre-Stress-Test Release
- **Paywalled / Abstract-Only Disclosure & Local PDF Ingest (`pypdf`):** Added `evidence_completeness` (`full_text`, `abstract_only`, `local_pdf`), amber CONSORT Harms abstract-only warning banner, and `ingest_local_pdf(pdf_path)` MCP tool.
- **Funding & Conflict-of-Interest (COI) Disclosure:** Parsed PubMed XML `<GrantList>` and `<CoiStatement>` plus Crossref `funder` metadata into `FundingAndCOI`, rendered in a dedicated *"Who Paid for This Study?"* card.
- **Structured "Were People Like Me Included?" Card (`CohortDemographics`):** Renders age range, sex breakdown, ancestry/Asian representation note, and top exclusion criteria directly in Act 2 and the A4 handout.
- **Non-Latin Readability & Multilingual Idiom Linting (`readability.py`):** Extended `audit_readability_and_easy_read` with locale-aware CJK character caps (<=30 chars/sentence in Easy Read) and clinical ambiguity blocklists for `zh-Hans`, `ms`, `ta`, `es`, and `ar`.
- **Continuous-Outcome & MCID Visual Gauge (`evaluate_continuous_outcome_mcid`):** Deterministic Minimal Clinically Important Difference (MCID) evaluator + accessible Before-vs.-After Number Line & MCID Gauge for HbA1c, blood pressure, pain scores, and weight trials.
- **Open-Source Repo Hygiene:** Added `LICENSE` (Apache-2.0), `.gitignore`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, and expanded the Clinical Safety Eval Harness to **14 cases** (20 MCP tools total).

## [0.5.0] — Pre-Flight & Publishing Readiness
- Added `http_client.py` (NCBI 3/10 rps pacing, 429 `Retry-After` backoff, 2026 OpenAlex `api_key`), `medstory-preflight`, `scripts/real_world_smoke.py`, Official MCP Registry `server.json`, `fastmcp.json`, PyPI Trusted Publisher `.github/workflows/release.yml`, and multi-agent configs.

## [0.4.0] — Wave 3: Offline PWA, Clinic QR Handout, Remotion Video & Eval Harness
- Added 100% Zero-CDN `offline_mode=True`, Service Worker (`sw.js`), pure-Python ISO/IEC 18004 QR SVG (`qr_svg.py`), A4 printable clinic handout (`handout.html`), Remotion 9:16 video bridge, and 10-case eval harness.

## [0.3.0] — Wave 2: Visual Clinical Storytelling & Evidence Context
- Added Year 1/3/5 time-horizon scrubber, multi-outcome QoL grid, biological mechanism Mermaid + WCAG SVG compiler, 11 USP-grammar SVG pictograms, Cochrane `systematic[sb]` checker, and 18-term multilingual lexicon + MedlinePlus Connect SNOMED CT JSON.

## [0.2.0] — Wave 1: Scrollama + D3 + WebVTT, HR/OR Math & CI
- Upgraded interactive renderer with Scrollama, D3 4-shape icon array, WebVTT `cuechange`, Web Audio sonification, `convert_hr_or_to_absolute_risk`, 14 lab analytes, and GitHub Actions WCAG 2.2 CI.

## [0.1.0] — Initial Fat-MCP + Thin-Skill Prototype
- Core FastMCP server, Pydantic v2 `ClinicalStoryIR`, unit converter, back-translation polarity gate, and 5 `agentskills.io` skills.
