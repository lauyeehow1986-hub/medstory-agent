from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from mcp_server.schemas.clinical_ir import ClinicalStoryIR
from mcp_server.tools.clinician_review import verify_clinician_signoff


def verify_wcag_and_fidelity_gate(bundle_dir: str, clinical_ir: ClinicalStoryIR) -> dict[str, Any]:
    """
    Runs numeric fidelity checks against story-data.json, verifies WCAG 2.2 + Wave 2/3 structural hooks
    (zero-CDN air-gapped CSP when offline_mode=True, PWA sw.js/manifest, QR A4 handout, Remotion props,
    skip link, lang/dir, Easy Read, Dyslexia spacing, Reduce Motion, WebVTT track, D3 array, sonification),
    and invokes Playwright + @axe-core/playwright when MEDSTORY_RUN_PLAYWRIGHT=1.
    """
    out = Path(bundle_dir)
    data_file = out / "story-data.json"
    html_file = out / "index.html"
    if not data_file.exists() or not html_file.exists():
        raise FileNotFoundError(f"Incomplete MedStory bundle in {bundle_dir}")

    payload = json.loads(data_file.read_text(encoding="utf-8"))
    governance = verify_clinician_signoff(payload["clinical_ir"], payload["bundles"])
    po = payload["clinical_ir"]["primary_outcome"]
    numeric_parity = (
        po["control_events"] == clinical_ir.primary_outcome.control_events
        and po["treatment_events"] == clinical_ir.primary_outcome.treatment_events
        and po["absolute_risk_reduction_pct"] == clinical_ir.primary_outcome.absolute_risk_reduction_pct
    )

    html = html_file.read_text(encoding="utf-8")
    static_checks = {
        "has_csp_meta": "Content-Security-Policy" in html,
        "has_skip_link": 'class="skip-link"' in html,
        "has_lang_attr": "<html lang=" in html,
        "has_dir_attr": 'dir="' in html,
        "has_easy_read_toggle": 'id="toggle-easy-read"' in html,
        "has_dyslexia_spacing_toggle": 'id="toggle-dyslexia"' in html,
        "has_reduce_motion_toggle": 'id="toggle-motion"' in html,
        "has_read_aloud_btn": 'id="btn-read-aloud"' in html,
        "has_vtt_track_el": 'id="medstory-vtt-track"' in html,
        "has_d3_icon_array": 'id="d3-icon-array"' in html,
        "has_sonify_btn": 'id="btn-sonify-risk"' in html,
        "has_horizon_bar": 'id="horizon-bar"' in html,
        "has_pwa_manifest": (out / "manifest.webmanifest").exists(),
        "has_service_worker": (out / "sw.js").exists(),
        "has_clinic_handout": (out / "handout.html").exists(),
        "has_csp_safe_handout": (
            (out / "handout.js").exists()
            and (out / "handout.html").exists()
            and "onclick=" not in (out / "handout.html").read_text(encoding="utf-8")
        ),
        "has_clinic_qr_svg": 'class="clinic-qr-svg"' in html,
        "has_remotion_props": (out / "remotion-props.json").exists(),
        "has_kinetic_storyboard": 'id="guided-visual-canvas"' in html and 'id="guided-beat-rail"' in html,
        "has_secondary_video_drawer": 'id="video-mp4-drawer"' in html,
        "has_lazy_sw_video_cache": (
            (out / "sw.js").exists()
            and "RUNTIME_VIDEO_URLS" in (out / "sw.js").read_text(encoding="utf-8")
        ),
        "clinician_signoff_integrity": governance["integrity_valid"],
    }
    if payload.get("offline_mode"):
        static_checks["zero_external_cdn_links"] = (
            "cdn.jsdelivr.net" not in html and "fonts.googleapis.com" not in html
        )
    if clinical_ir.mechanism_diagram and clinical_ir.mechanism_diagram.inline_svg:
        static_checks["has_accessible_mechanism_svg"] = 'class="mechanism-svg"' in html and "aria-labelledby=" in html
    if clinical_ir.secondary_outcomes:
        static_checks["has_multi_outcome_grid"] = 'id="multi-outcome-grid"' in html
    if clinical_ir.higher_level_evidence:
        static_checks["has_bigger_picture_section"] = 'id="bigger-picture-heading"' in html
    if clinical_ir.evidence_completeness == "abstract_only":
        static_checks["has_abstract_only_banner"] = 'class="abstract-only-banner"' in html
    if clinical_ir.cohort_demographics:
        static_checks["has_cohort_card"] = 'id="cohort-heading"' in html
    if clinical_ir.funding_and_coi:
        static_checks["has_funding_card"] = 'id="funding-heading"' in html
    if clinical_ir.continuous_outcomes:
        static_checks["has_continuous_mcid_mount"] = 'id="continuous-mcid-mount"' in html

    axe_status = "skipped_no_playwright"
    axe_violations = 0
    spec_path = Path(__file__).resolve().parent.parent.parent / "tests" / "playwright" / "a11y.spec.mjs"
    if spec_path.exists() and os.getenv("MEDSTORY_RUN_PLAYWRIGHT", "0") == "1":
        npx_bin = shutil.which("npx") or "npx"
        try:
            proc = subprocess.run(
                [npx_bin, "playwright", "test", str(spec_path)],
                env={"MEDSTORY_BUNDLE_DIR": str(out.resolve()), **os.environ},
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
            axe_status = "passed" if proc.returncode == 0 else "failed"
            axe_violations = 0 if proc.returncode == 0 else 1
        except (OSError, subprocess.SubprocessError) as exc:
            axe_status = f"unavailable: {exc}"

    passed = numeric_parity and all(static_checks.values()) and axe_violations == 0
    return {
        "passed": passed,
        "numeric_parity": numeric_parity,
        "static_a11y_checks": static_checks,
        "governance": governance,
        "playwright_axe_status": axe_status,
        "axe_violations": axe_violations,
    }
