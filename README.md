<!-- mcp-name: io.github.your-org/medstory-mcp -->

# MedStory v0.6 (`medstory-agent`)

Open-source **Fat-MCP + Thin-Skill** medical publication data storytelling platform for **Antigravity IDE (Neon)**, **Gemini Mini**, **Gemini CLI**, **Claude Code**, **Cursor**, and **VS Code**.

## What Is New in v0.6 (Final Pre-Stress-Test Release — 20 Typed MCP Tools)
- **Paywalled Abstract-Only Banner + Local PDF Ingest (`ingest_local_pdf` via `pypdf`):** Automatically detects `abstract_only` vs. `full_text` from Europe PMC, displays a CONSORT Harms paywall disclosure banner when full side-effect tables were unavailable, and supports local PDF extraction for clinician-supplied papers.
- **Who Paid for This Study? (`FundingAndCOI`):** Deterministically parses PubMed XML `<GrantList>` & `<CoiStatement>` plus Crossref REST `funder` metadata and ClinicalTrials.gov v2 lead sponsors.
- **Structured "Were People Like Me Included?" Card (`CohortDemographics`):** Highlights age range, sex split, regional/Asian representation, and key exclusion criteria (e.g., pregnancy, severe kidney disease).
- **Continuous-Outcome & MCID Gauge (`evaluate_continuous_outcome_mcid`):** Compares continuous changes (HbA1c, blood pressure, pain, weight) against Minimal Clinically Important Difference (MCID) thresholds with an accessible before-vs.-after SVG number line.
- **Locale-Aware CJK & Multilingual Readability Linter (`readability.py`):** Enforces <=30 CJK characters per Easy Read sentence (`zh-Hans`/`zh-Hant`/`ja`) and catches locale-specific clinical mistranslation traps (`教育部`, `si pasa afuera`, unexpanded `BID`/`QID`/`ED`).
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
