<!-- mcp-name: io.github.your-org/medstory-mcp -->

# MedStory v0.6 (`medstory-agent`)

Open-source **Fat-MCP + Thin-Skill** medical publication data storytelling platform for **Antigravity IDE (Neon)**, **Gemini Mini**, **Gemini CLI**, **Claude Code**, **Cursor**, and **VS Code**.

## What Is New in v0.6 (20 Typed MCP Tools · 3 Resources · 6 Portable Skills)
- **Storyboard-First Dual-Output (`PanelBeat` + `scripts/render_storyboard_video.mjs`):** Unified learner-paced **Interactive Kinetic Storyboard Stage** (12–16 `PanelBeat`s bound directly to deterministic mechanism SVG/cohort/100-person icon-array/GRADE/action panels + script-scaled captions `zh-Hans <= 9 CPS`, `en`/`ms`/`ar` `<= 20 CPS`, `<bdi>` RTL numeric isolation) paired with a collapsed secondary **"Watch, Download, or Share Video"** MP4 drawer rendered from the exact same DOM/SVG frames (`--profile=gentle|reduced`, `--aspect=16:9|9:16`, FFmpeg `loudnorm` CRF 26, lazy SW `RUNTIME_VIDEO_URLS` `206` Range caching). Also includes `medstory-motion-storyboard` skill and `medstory://schemas/panel-beat-spec` MCP resource.
- **Paywalled Abstract-Only Banner + Local PDF Ingest (`ingest_local_pdf` via `pypdf`):** Automatically detects `abstract_only` vs. `full_text` from Europe PMC, displays a CONSORT Harms paywall disclosure banner when full side-effect tables were unavailable, and supports local PDF extraction for clinician-supplied papers.
- **Who Paid for This Study? (`FundingAndCOI`):** Deterministically parses PubMed XML `<GrantList>` & `<CoiStatement>` plus Crossref REST `funder` metadata and ClinicalTrials.gov v2 lead sponsors.
- **Structured "Were People Like Me Included?" Card (`CohortDemographics`):** Highlights age range, sex split, regional/Asian representation, and key exclusion criteria (e.g., pregnancy, severe kidney disease).
- **Continuous-Outcome & MCID Gauge (`evaluate_continuous_outcome_mcid`):** Compares continuous changes (HbA1c, blood pressure, pain, weight) against Minimal Clinically Important Difference (MCID) thresholds with an accessible before-vs.-after SVG number line.
- **Locale-Aware CJK & Multilingual Readability Linter (`readability.py`) + CSP-Safe Multi-Locale Handouts:** Enforces <=30 CJK characters per Easy Read sentence (`zh-Hans`/`zh-Hant`/`ja`), catches locale-specific clinical mistranslation traps, and compiles CSP-safe `handout.js` + per-locale A4 QR `handout_{locale}.html`.
- **Complete Open-Source Repo Hygiene:** Ships `LICENSE` (Apache-2.0), `.gitignore`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, and a **14-case Clinical Safety Eval Harness**.

## Quick Install & Stress-Test Launch
```bash
unzip medstory-antigravity-kit-v0.6.zip
cd medstory-agent
cp .env.example .env
chmod +x install.sh && ./install.sh            # Windows PowerShell: .\install.ps1
uv run medstory-preflight --live-network       # Probe all 6 live biomedical APIs
uv run python scripts/real_world_smoke.py https://pubmed.ncbi.nlm.nih.gov/31535829/
```
See [PUBLISHING.md](PUBLISHING.md) for PyPI Trusted Publishing (`uvx --from medstory-agent medstory-mcp`), MCP Inspector, and Official MCP Registry instructions.
