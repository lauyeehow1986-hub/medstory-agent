from __future__ import annotations

import json
import subprocess
import sys

from mcp_server.schemas.clinical_ir import ClinicalStoryIR, FundingAndCOI, RetractionInfo
from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
from mcp_server.tools.forensic_bridge import (
    check_grim_percentage_plausibility,
    screen_paper_forensic_integrity,
)
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate


def test_grim_percentage_plausibility_and_forensic_screen():
    bad = check_grim_percentage_plausibility(13.4, 10, decimals=1)
    assert bad["plausible"] is False

    good_small = check_grim_percentage_plausibility(20.0, 10, decimals=1)
    assert good_small["plausible"] is True
    assert good_small["nearest_integer_k"] == 2

    good_large = check_grim_percentage_plausibility(22.7, 1000, decimals=1)
    assert good_large["plausible"] is True
    assert good_large["nearest_integer_k"] == 227

    risk = compute_clinical_risk_and_units("Heart event", "1 year", 20, 100, 10, 100)
    clean_ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
        title="Clean RCT",
        study_design="rct",
        evidence_completeness="full_text",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults",
        intervention_summary="Drug A",
        comparator_summary="Placebo",
        primary_outcome=risk,
        grade_certainty="high",
        grade_plain_reason="Large clean RCT.",
        retraction=RetractionInfo(status="clean"),
    )
    res_clean = screen_paper_forensic_integrity(clean_ir, reported_percentages=[(20.0, 100, 1)])
    assert res_clean["integrity_tier"] == "pass"
    assert res_clean["safe_to_publish"] is True

    preclin_ir = clean_ir.model_copy(
        update={
            "study_design": "preclinical_animal_or_cell",
            "sample_size_total": 0,
            "evidence_completeness": "abstract_only",
            "funding_and_coi": FundingAndCOI(industry_sponsored_flag=True),
        }
    )
    res_caution = screen_paper_forensic_integrity(preclin_ir)
    assert res_caution["integrity_tier"] == "caution"
    assert res_caution["safe_to_publish"] is True

    grim_fail = screen_paper_forensic_integrity(clean_ir, reported_percentages=[(13.4, 10, 1)])
    assert grim_fail["integrity_tier"] == "block"
    assert grim_fail["safe_to_publish"] is False

    retracted_ir = clean_ir.model_copy(update={"retraction": RetractionInfo(status="retracted")})
    res_block = screen_paper_forensic_integrity(retracted_ir)
    assert res_block["integrity_tier"] == "block"
    assert res_block["safe_to_publish"] is False


def test_medstory_cli_dry_run_eval_and_methods_draft(tmp_path):
    from pathlib import Path

    repo_root = Path(__file__).resolve().parent.parent
    draft = repo_root / "docs" / "METHODS_PAPER_DRAFT.md"
    assert draft.exists() and draft.stat().st_size > 1000

    out_dir = tmp_path / "cli_bundle"
    gen_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "mcp_server.cli",
            "generate",
            "31535829",
            "--provider",
            "dry-run",
            "--locales",
            "en,zh-Hans,ms,ar",
            "--out",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert gen_proc.returncode == 0, gen_proc.stderr
    summary = json.loads(gen_proc.stdout)
    assert summary["gate"]["passed"] is True
    assert set(summary["locales"]) == {"en", "zh-Hans", "ms", "ar"}

    payload = json.loads((out_dir / "story-data.json").read_text(encoding="utf-8"))
    ir = ClinicalStoryIR.model_validate(payload["clinical_ir"])
    gate = verify_wcag_and_fidelity_gate(str(out_dir), ir)
    assert gate["passed"] is True

    eval_proc = subprocess.run(
        [sys.executable, "-m", "mcp_server.cli", "eval", "--report-dir", str(tmp_path / "eval_out")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert eval_proc.returncode == 0, eval_proc.stderr
    eval_data = json.loads(eval_proc.stdout)
    assert eval_data["total_cases"] == 20
    assert eval_data["passed_cases"] == 20
