from __future__ import annotations

import argparse
from typing import Any, Literal

from fastmcp import FastMCP

from mcp_server.schemas.clinical_ir import (
    ClinicalMeasurement,
    ClinicalStoryIR,
    ContinuousOutcomeMetric,
    MechanismDiagramSpec,
    MechanismNode,
    RiskCalculationResult,
    TimeHorizonPoint,
)
from mcp_server.schemas.storyboard import (
    BackTranslationAudit,
    LocalizedStoryboardBundle,
    PatientStoryboardJSON,
)
from mcp_server.tools.audio_sync import synthesize_synced_audio as _synthesize_synced_audio
from mcp_server.tools.clinic_handout import generate_clinic_handout as _generate_clinic_handout
from mcp_server.tools.clinical_math import compute_clinical_risk_and_units as _compute_clinical_risk_and_units
from mcp_server.tools.clinical_math import convert_clinical_measurement as _convert_clinical_measurement
from mcp_server.tools.clinical_math import convert_hr_or_to_absolute_risk as _convert_hr_or_to_absolute_risk
from mcp_server.tools.clinical_math import evaluate_continuous_outcome_mcid as _evaluate_continuous_outcome_mcid
from mcp_server.tools.clinical_math import project_time_horizons as _project_time_horizons
from mcp_server.tools.compiler import compile_medstory_bundle as _compile_medstory_bundle
from mcp_server.tools.eval_harness import run_clinical_safety_eval as _run_clinical_safety_eval
from mcp_server.tools.evidence_context import find_higher_level_evidence as _find_higher_level_evidence
from mcp_server.tools.ingest import ingest_local_pdf as _ingest_local_pdf
from mcp_server.tools.ingest import ingest_medical_source as _ingest_medical_source
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram as _build_mechanism_diagram
from mcp_server.tools.ontology_glossary import resolve_ontology_glossary as _resolve_ontology_glossary
from mcp_server.tools.pictograms import get_pictogram_catalog as _get_pictogram_catalog
from mcp_server.tools.preflight import run_preflight_check as _run_preflight_check
from mcp_server.tools.readability import audit_readability_and_easy_read as _audit_readability_and_easy_read
from mcp_server.tools.safe_localize import verify_backtranslation_safety as _verify_backtranslation_safety
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate as _verify_wcag_and_fidelity_gate
from mcp_server.tools.video_bridge import export_remotion_video_spec as _export_remotion_video_spec

mcp = FastMCP(
    name="MedStoryMCP",
    instructions=(
        "Deterministic biomedical Storyboard-First Dual-Output server (v0.6) for lay patients. "
        "Compiles Zero-CDN Offline PWAs with a learner-paced Interactive Kinetic Storyboard (12-16 PanelBeats), "
        "secondary shared-DOM/SVG MP4 + WebVTT explainers (`scripts/render_storyboard_video.mjs`), and CSP-safe A4 QR handouts. "
        "Never perform clinical risk math, HR/OR-to-absolute conversions, time-horizon projections, "
        "lab unit conversions, QR encoding, raw HTML/SVG generation, or autonomous generative clinical video in prose; "
        "always invoke these typed MCP tools."
    ),
)


@mcp.tool(tags={"ingest", "integrity"})
async def ingest_medical_source(url_or_id: str) -> dict[str, Any]:
    """Ingest a PubMed URL, PMID, PMCID, DOI, or health-news URL; extract Funding/COI, evidence_completeness, Crossref Retraction Watch & ClinicalTrials.gov v2."""
    return await _ingest_medical_source(url_or_id)


@mcp.tool(tags={"ingest", "pdf"})
def ingest_local_pdf(pdf_path: str, max_pages: int = 30) -> dict[str, Any]:
    """Extract full text, DOI/PMID/NCT IDs, and funding/COI cues from a local clinical publication PDF via pypdf (for paywalled articles)."""
    return _ingest_local_pdf(pdf_path=pdf_path, max_pages=max_pages)


@mcp.tool(tags={"evidence", "cochrane"})
async def find_higher_level_evidence(pico_keywords: str, max_results: int = 3) -> dict[str, Any]:
    """Search PubMed (systematic[sb] & Cochrane Database Syst Rev) and OpenAlex to put a single paper or news headline into broader review context."""
    return await _find_higher_level_evidence(pico_keywords=pico_keywords, max_results=max_results)


@mcp.tool(tags={"math", "units"})
def convert_lab_unit(measurement: ClinicalMeasurement) -> dict[str, Any]:
    """Convert any of 14 clinical lab/biometric analytes deterministically between conventional and SI units."""
    return _convert_clinical_measurement(measurement).model_dump(mode="json")


@mcp.tool(tags={"math", "risk"})
def compute_clinical_risk_and_units(
    outcome_name: str,
    followup_window: str,
    control_events: int,
    control_n: int,
    treatment_events: int,
    treatment_n: int,
    adverse_events_tx: int = 0,
    adverse_events_ctrl: int = 0,
    measurements: list[ClinicalMeasurement] | None = None,
) -> RiskCalculationResult:
    """Compute exact ARR, RRR, NNT/NNH, 100- & 1000-person natural frequency icon arrays, and converted lab units from raw 2x2 counts."""
    return _compute_clinical_risk_and_units(
        outcome_name=outcome_name,
        followup_window=followup_window,
        control_events=control_events,
        control_n=control_n,
        treatment_events=treatment_events,
        treatment_n=treatment_n,
        adverse_events_tx=adverse_events_tx,
        adverse_events_ctrl=adverse_events_ctrl,
        measurements=measurements,
    )


@mcp.tool(tags={"math", "risk"})
def convert_hr_or_to_absolute_risk(
    outcome_name: str,
    followup_window: str,
    baseline_risk_pct: float,
    effect_ratio: float,
    measure_type: Literal["hazard_ratio", "odds_ratio", "risk_ratio"],
    adverse_excess_pct: float = 0.0,
    ratio_ci_low: float | None = None,
    ratio_ci_high: float | None = None,
    measurements: list[ClinicalMeasurement] | None = None,
) -> RiskCalculationResult:
    """Convert a trial Hazard Ratio (HR), Odds Ratio (OR), or Risk Ratio (RR) plus baseline risk (%) into exact 100- & 1000-person absolute icon arrays."""
    return _convert_hr_or_to_absolute_risk(
        outcome_name=outcome_name,
        followup_window=followup_window,
        baseline_risk_pct=baseline_risk_pct,
        effect_ratio=effect_ratio,
        measure_type=measure_type,
        adverse_excess_pct=adverse_excess_pct,
        ratio_ci_low=ratio_ci_low,
        ratio_ci_high=ratio_ci_high,
        measurements=measurements,
    )


@mcp.tool(tags={"math", "mcid"})
def evaluate_continuous_outcome_mcid(
    metric_name: str,
    unit: str,
    baseline_value: float,
    control_end_value: float,
    treatment_end_value: float,
    mcid_threshold: float,
    direction_good: Literal["lower_is_better", "higher_is_better"] = "lower_is_better",
    scale_min: float | None = None,
    scale_max: float | None = None,
    secondary_unit_note: str = "",
    mcid_source_note: str = "",
) -> ContinuousOutcomeMetric:
    """Evaluate continuous clinical outcomes (HbA1c, BP, pain, weight) against the Minimal Clinically Important Difference (MCID)."""
    return _evaluate_continuous_outcome_mcid(
        metric_name=metric_name,
        unit=unit,
        baseline_value=baseline_value,
        control_end_value=control_end_value,
        treatment_end_value=treatment_end_value,
        mcid_threshold=mcid_threshold,
        direction_good=direction_good,
        scale_min=scale_min,
        scale_max=scale_max,
        secondary_unit_note=secondary_unit_note,
        mcid_source_note=mcid_source_note,
    )


@mcp.tool(tags={"math", "horizon"})
def project_time_horizons(
    control_risk_pct: float,
    treatment_risk_pct: float,
    observed_years: float,
    target_years: list[float] | None = None,
) -> list[TimeHorizonPoint]:
    """Project observed cumulative risks across Year 1, Year 3, and Year 5 horizons under constant hazard, flagging extrapolations."""
    return _project_time_horizons(
        control_risk_pct=control_risk_pct,
        treatment_risk_pct=treatment_risk_pct,
        observed_years=observed_years,
        target_years=target_years,
    )


@mcp.tool(tags={"visuals", "mechanism"})
def build_mechanism_diagram(
    title: str,
    accessible_description: str,
    nodes: list[MechanismNode],
    role_badges: dict[str, str] | None = None,
    direction: str | None = None,
) -> MechanismDiagramSpec:
    """Compile 3-5 everyday biological steps into accessible Mermaid (accTitle/accDescr) + WCAG 2.2 AA inline SVG with localized role_badges, direction ('rtl'/'ltr'), and data-node-index/mech-edge PanelBeat spotlight hooks."""
    return _build_mechanism_diagram(
        title=title,
        accessible_description=accessible_description,
        nodes=nodes,
        role_badges=role_badges,
        direction=direction,
    )


@mcp.tool(tags={"visuals", "pictograms"})
def list_clinical_pictograms() -> dict[str, dict[str, str]]:
    """List all validated USP-grammar clinical pictogram IDs and labels for Easy Read mode."""
    return {k: {"category": v["category"], "label": v["label"]} for k, v in _get_pictogram_catalog().items()}


@mcp.tool(tags={"ontology", "localization"})
async def resolve_ontology_glossary(
    medical_terms: list[str],
    target_locales: list[str] | None = None,
    query_medlineplus_live: bool = False,
) -> dict[str, Any]:
    """Lock clinical terms to SNOMED CT / WHO ICD-11 / MedlinePlus Connect concept tokens before localization."""
    return await _resolve_ontology_glossary(
        medical_terms=medical_terms,
        target_locales=target_locales,
        query_medlineplus_live=query_medlineplus_live,
    )


@mcp.tool(tags={"literacy", "easy-read"})
def audit_readability_and_easy_read(
    plain_blocks: list[str],
    easy_read_blocks: list[str],
    max_plain_fk_grade: float = 8.0,
    max_easy_read_words_per_sentence: int = 15,
    locale: str = "en",
    max_cjk_easy_read_chars_per_sentence: int = 30,
) -> dict[str, Any]:
    """Audit English FK/SMOG grade, CJK Easy Read character caps (<=30 chars), and multilingual clinical idiom traps across en, zh-Hans, ms, ta, es, and ar."""
    return _audit_readability_and_easy_read(
        plain_blocks=plain_blocks,
        easy_read_blocks=easy_read_blocks,
        max_plain_fk_grade=max_plain_fk_grade,
        max_easy_read_words_per_sentence=max_easy_read_words_per_sentence,
        locale=locale,
        max_cjk_easy_read_chars_per_sentence=max_cjk_easy_read_chars_per_sentence,
    )


@mcp.tool(tags={"safety", "localization"})
def verify_backtranslation_safety(
    source_en: PatientStoryboardJSON,
    backtranslated_en: PatientStoryboardJSON,
    locale: str,
) -> BackTranslationAudit:
    """Run the deterministic Back-Translation Safety Gate (100% numeric parity across acts and PanelBeat spatial_label/spoken_line + STOP/CONTINUE action polarity invariance)."""
    return _verify_backtranslation_safety(source_en=source_en, backtranslated_en=backtranslated_en, locale=locale)


@mcp.tool(tags={"audio", "multimodal"})
def synthesize_synced_audio(
    storyboard: PatientStoryboardJSON,
    output_dir: str,
    engine: str = "webspeech",
) -> dict[str, Any]:
    """Export WebVTT captions (and Kokoro-82M WAV when installed) plus SMIL-inspired DOM cue manifests."""
    return _synthesize_synced_audio(storyboard=storyboard, output_dir=output_dir, engine=engine)


@mcp.tool(tags={"print", "qr"})
def generate_clinic_handout(
    clinical_ir: ClinicalStoryIR,
    bundle: LocalizedStoryboardBundle,
    output_dir: str,
    public_story_url: str | None = None,
    filename: str = "handout.html",
) -> dict[str, Any]:
    """Generate an A4 printable clinic patient handout (`handout.html`) with a scannable ISO/IEC 18004 QR code SVG."""
    return _generate_clinic_handout(
        clinical_ir=clinical_ir,
        bundle=bundle,
        output_dir=output_dir,
        public_story_url=public_story_url,
        filename=filename,
    )


@mcp.tool(tags={"video", "storyboard", "remotion"})
def export_remotion_video_spec(
    clinical_ir: ClinicalStoryIR,
    storyboard: PatientStoryboardJSON,
    output_dir: str,
    audio_manifest: dict[str, Any] | None = None,
    fps: int = 30,
    motion_profile: Literal["gentle", "reduced"] = "gentle",
    aspect_ratio: Literal["9:16", "16:9"] = "9:16",
    render_mp4: bool = False,
) -> dict[str, Any]:
    """Export a shared Storyboard-First `remotion-props.json` (12-16 script-paced PanelBeats, easy_read audio preference, gentle/reduced motion, 16:9 or 9:16) and optionally render the MP4 + WebVTT via `scripts/render_storyboard_video.mjs`."""
    return _export_remotion_video_spec(
        clinical_ir=clinical_ir,
        storyboard=storyboard,
        output_dir=output_dir,
        audio_manifest=audio_manifest,
        fps=fps,
        motion_profile=motion_profile,
        aspect_ratio=aspect_ratio,
        render_mp4=render_mp4,
    )


@mcp.tool(tags={"compiler", "a11y", "pwa"})
def compile_medstory_bundle(
    clinical_ir: ClinicalStoryIR,
    localized_bundles: list[LocalizedStoryboardBundle],
    output_dir: str,
    audio_manifests: dict[str, Any] | None = None,
    offline_mode: bool = True,
    public_story_url: str | None = None,
    video_files: dict[str, str] | None = None,
    video_vtt_files: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compile a 100% Zero-CDN Offline PWA featuring a unified Interactive Kinetic Storyboard (`#guided-visual-canvas`), collapsed secondary MP4 drawer (`#video-mp4-drawer`), lazy `RUNTIME_VIDEO_URLS` SW caching (<300 KB precache + 206 Range), CSP-safe `handout.js` + per-locale A4 QR handouts (`handout_{locale}.html`), and `remotion-props.json`."""
    return _compile_medstory_bundle(
        clinical_ir=clinical_ir,
        localized_bundles=localized_bundles,
        output_dir=output_dir,
        audio_manifests=audio_manifests,
        offline_mode=offline_mode,
        public_story_url=public_story_url,
        video_files=video_files,
        video_vtt_files=video_vtt_files,
    )


@mcp.tool(tags={"verify", "wcag"})
def verify_wcag_and_fidelity_gate(bundle_dir: str, clinical_ir: ClinicalStoryIR) -> dict[str, Any]:
    """Run automated WCAG 2.2 AA audit, zero-CDN offline verification, Kinetic Storyboard & collapsed MP4 drawer hooks, lazy SW video cache, CSP-safe QR handout checks, numeric parity, and tamper-evident ClinicianSignOff SHA-256 integrity."""
    return _verify_wcag_and_fidelity_gate(bundle_dir=bundle_dir, clinical_ir=clinical_ir)


@mcp.tool(tags={"eval", "safety"})
def run_clinical_safety_eval(report_dir: str | None = None) -> dict[str, Any]:
    """Run the 20-case Gemini Mini vs. Antigravity Neon clinical safety, unit math, localization, governance, and offline WCAG eval harness."""
    return _run_clinical_safety_eval(report_dir=report_dir)


@mcp.tool(tags={"preflight", "diagnostics"})
async def run_preflight_check(check_live_network: bool = False, run_eval: bool = True) -> dict[str, Any]:
    """Audit Python/Node runtime, API keys, MCP Registry manifests, 20-case safety eval, and optional live biomedical API reachability."""
    return await _run_preflight_check(check_live_network=check_live_network, run_eval=run_eval)


@mcp.resource("medstory://schemas/unit-factors")
def get_unit_conversion_factors() -> dict[str, Any]:
    """Reference table of exact molecular-weight conversion factors used by MedStory v0.6."""
    return {
        "glucose_mgdl_to_mmol": "divide by 18.018 (MW 180.18 g/mol)",
        "cholesterol_total_ldl_hdl_mgdl_to_mmol": "divide by 38.67 (MW 386.65 g/mol)",
        "triglycerides_mgdl_to_mmol": "divide by 88.57 (triolein MW 885.7 g/mol — NEVER use 38.67)",
        "creatinine_mgdl_to_umol": "multiply by 88.4 (MW 113.12 g/mol, AMA 11th ed.)",
        "bilirubin_mgdl_to_umol": "multiply by 17.104 (MW 584.66 g/mol)",
        "uric_acid_mgdl_to_umol": "multiply by 59.48 (MW 168.11 g/mol)",
        "calcium_mgdl_to_mmol": "multiply by 0.2495 (MW 40.08 g/mol)",
        "hemoglobin_gdl_to_gl": "multiply by 10.0",
        "hba1c_ngsp_pct_to_ifcc_mmol_mol": "(10.93 * NGSP) - 23.50",
    }


@mcp.resource("medstory://catalog/pictograms")
def get_pictogram_resource() -> dict[str, Any]:
    """Valid USP-grammar clinical pictogram IDs for Easy Read mode."""
    return {k: {"category": v["category"], "label": v["label"]} for k, v in _get_pictogram_catalog().items()}


@mcp.resource("medstory://schemas/panel-beat-spec")
def get_panel_beat_spec_resource() -> dict[str, Any]:
    """Authoritative Storyboard-First Dual-Output (`PanelBeat`) schema, script CPS caps, RTL rules, and generative-AI clinical media policy."""
    return {
        "visual_kinds": [
            "mechanism_step",
            "cohort_spotlight",
            "icon_array_compare",
            "harms_grade_meter",
            "action_panel",
        ],
        "beats_per_act": "2-4 (12-16 total across 5 acts)",
        "spatial_label_budget": {"latin_max_words": 5, "cjk_max_chars": 14},
        "caption_pacing_caps": {
            "zh_ja_max_cps": 9,
            "zh_ja_max_chars_per_line": 16,
            "latin_ar_max_cps": 20,
            "latin_ar_max_chars_per_line": 42,
            "min_beat_seconds": 2.5,
        },
        "motion_profiles": ["gentle", "reduced"],
        "aspect_ratios": ["16:9", "9:16"],
        "rtl_rules": [
            "Mirror horizontal mechanism progression with direction='rtl'.",
            "Wrap numbers and clinical units inside <bdi> so digits stay strictly LTR inside RTL sentences.",
            "Highlight Arabic captions at clause level only so cursive ligatures remain unbroken.",
        ],
        "generative_media_policy": (
            "Autonomous T2V and generative anatomy (invideo, kling-ai, minimax T2V, gemini-omni-flash-api) are banned in clinical explainers. "
            "All numbers, icons, and mechanism panels must bind deterministically to ClinicalStoryIR and PanelBeat schemas."
        ),
        "renderer_cli": "node scripts/render_storyboard_video.mjs <spec_or_story_data_json> <output_dir> --profile=gentle --aspect=16:9",
    }


@mcp.prompt
def medstory_from_url(url_or_id: str, locales: str = "en,zh-Hans,ms,ar") -> str:
    """Prompt template for Gemini Mini / Antigravity Neon to build a complete v0.6 Storyboard-First offline patient data story."""
    return (
        f"Build a verified MedStory v0.6 Zero-CDN Storyboard-First offline patient data story from: {url_or_id}\n"
        f"Target locales: {locales}\n"
        "Follow skills/medstory-orchestrator/SKILL.md and skills/medstory-motion-storyboard/SKILL.md:\n"
        "1. ingest_medical_source (or ingest_local_pdf for paywalled PDFs) -> find_higher_level_evidence.\n"
        "2. Populate cohort_demographics & funding_and_coi -> compute_clinical_risk_and_units / "
        "convert_hr_or_to_absolute_risk -> project_time_horizons -> evaluate_continuous_outcome_mcid.\n"
        "3. build_mechanism_diagram (3-5 steps, with localized role_badges & direction='rtl' for RTL locales) -> "
        "resolve_ontology_glossary.\n"
        "4. Draft 5 acts (plain_track + easy_read_track + list_clinical_pictograms IDs + 2-4 PanelBeats per act + "
        "secondary_outcomes) -> audit_readability_and_easy_read(..., locale=...).\n"
        "5. Populate localized_ir + blind back-translate + verify_backtranslation_safety (acts and PanelBeats).\n"
        "6. synthesize_synced_audio -> export_remotion_video_spec(..., motion_profile='gentle', aspect_ratio='16:9', "
        "render_mp4=True) [or node scripts/render_storyboard_video.mjs] -> compile_medstory_bundle(offline_mode=True, "
        "audio_manifests=..., video_files=..., video_vtt_files=...) -> verify_wcag_and_fidelity_gate + npm run test:a11y."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MedStory v0.6 FastMCP Server")
    parser.add_argument("--http", action="store_true", help="Serve via Streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind host")
    parser.add_argument("--port", type=int, default=8000, help="HTTP bind port")
    args = parser.parse_args()

    if args.http:
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
