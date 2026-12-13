# Changelog

All notable changes to `medstory-agent` are documented in this file.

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
