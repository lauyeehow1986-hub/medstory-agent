from __future__ import annotations

import json
import subprocess
import sys

from mcp_server.schemas.clinical_ir import ClinicalStoryIR, MechanismNode, RetractionInfo
from mcp_server.schemas.storyboard import (
    BackTranslationAudit,
    DualTrackAct,
    LocalizedStoryboardBundle,
    PanelBeat,
    PatientActionItem,
    PatientStoryboardJSON,
)
from mcp_server.tools.clinical_math import compute_clinical_risk_and_units
from mcp_server.tools.clinician_review import (
    compute_clinical_content_sha256,
    inspect_bundle_for_review,
    sign_bundle,
    verify_clinician_signoff,
)
from mcp_server.tools.compiler import compile_medstory_bundle
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate


def _sample_ir_and_bundle():
    risk = compute_clinical_risk_and_units("Heart event", "1 year", 20, 100, 10, 100)
    mech = build_mechanism_diagram(
        "How the Medicine Helps",
        "Three simple steps inside the body.",
        [
            MechanismNode(node_id="n1", title="Extra strain", detail="Blood vessels carry excess fluid.", stage_role="problem"),
            MechanismNode(node_id="n2", title="Daily pill", detail="Kidneys clear extra salt and water.", stage_role="intervention"),
            MechanismNode(node_id="n3", title="Steadier heart", detail="Lower pressure reduces clinic visits.", stage_role="patient_outcome"),
        ],
    )
    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
        pmid="31535829",
        title="Heart Care Trial Summary",
        study_design="rct",
        evidence_completeness="full_text",
        sample_size_total=200,
        followup_window="1 year",
        population_summary="200 adults with heart failure.",
        intervention_summary="Daily study pill",
        comparator_summary="Placebo pill",
        primary_outcome=risk,
        mechanism_diagram=mech,
        key_harms=["Mild dizziness occurred in 2 in 100 participants."],
        grade_certainty="moderate",
        grade_plain_reason="Randomized trial with clear outcomes.",
        retraction=RetractionInfo(status="clean"),
    )
    acts = [
        DualTrackAct(
            act_key=k,  # type: ignore[arg-type]
            heading_plain=f"Act {k}",
            heading_easy_read=f"Step {k}",
            plain_paragraphs=["200 adults took part over 1 year."],
            easy_read_bullets=["200 adults joined for 1 year."],
            visual_type=vt,  # type: ignore[arg-type]
            visual_alt_short="Clinical visual.",
            visual_long_description="Accessible clinical chart description.",
            usp_pictogram_id="take_daily",
            beats=[
                PanelBeat(
                    beat_id=f"{k}-b1",
                    visual_kind="cohort_spotlight" if k == "people_like_me" else "mechanism_step",
                    spatial_label="200 adults",
                    spoken_line="200 adults participated in this 1-year study.",
                    highlight_index=0,
                )
            ],
        )
        for k, vt in [
            ("what_happens_in_body", "mechanism_diagram"),
            ("people_like_me", "cohort_card"),
            ("act_vs_wait_100_people", "icon_array_100"),
            ("harms_and_certainty", "harms_grade_meter"),
            ("today_actions_and_doctor_questions", "action_checklist"),
        ]
    ]
    sb_en = PatientStoryboardJSON(
        story_id="gov-test",
        locale="en",
        direction="ltr",
        title_plain="Heart Care Trial Summary",
        title_easy_read="Heart Pill Study",
        key_takeaways=["10 in 100 vs 20 in 100 had events.", "Ask your doctor before changing pills."],
        acts=acts,
        patient_actions=[
            PatientActionItem(
                action_id="keep-meds",
                polarity="CONTINUE_OR_START",
                plain_text="Keep taking prescribed heart pills until your doctor checks them.",
                easy_read_text="Keep taking your pills until you see your doctor.",
                usp_pictogram_id="take_daily",
            )
        ],
        doctor_questions=["Does this pill suit my kidney health?", "What side effects should I watch for?", "What is my target checkup date?"],
        glossary={"Placebo": "An inactive comparison pill."},
    )
    sb_zh = sb_en.model_copy(
        update={
            "locale": "zh-Hans",
            "title_plain": "护心临床试验摘要",
            "title_easy_read": "护心药研究",
        },
        deep=True,
    )
    b_en = LocalizedStoryboardBundle(
        locale="en",
        direction="ltr",
        preferred_unit_system="si",
        storyboard=sb_en,
        audit=BackTranslationAudit(
            locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
        ),
    )
    b_zh = LocalizedStoryboardBundle(
        locale="zh-Hans",
        direction="ltr",
        preferred_unit_system="si",
        storyboard=sb_zh,
        audit=BackTranslationAudit(
            locale="zh-Hans", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
        ),
    )
    return ir, [b_en, b_zh]


def test_ai_draft_and_unsigned_status_downgrade(tmp_path):
    ir, bundles = _sample_ir_and_bundle()
    draft_gov = verify_clinician_signoff(ir, bundles)
    assert draft_gov["integrity_valid"] is True
    assert draft_gov["tampered"] is False
    assert draft_gov["effective_review_status"] == "ai_draft"

    spoofed_ir = ir.model_copy(update={"review_status": "approved_for_patient_use"})
    spoof_gov = verify_clinician_signoff(spoofed_ir, bundles)
    assert spoof_gov["integrity_valid"] is False
    assert spoof_gov["tampered"] is True
    assert spoof_gov["effective_review_status"] == "ai_draft"

    compile_medstory_bundle(spoofed_ir, bundles, str(tmp_path), offline_mode=True)
    reloaded = json.loads((tmp_path / "story-data.json").read_text(encoding="utf-8"))
    assert reloaded["clinical_ir"]["review_status"] == "ai_draft"
    assert reloaded["governance"]["tampered"] is True
    assert "ai draft" in (tmp_path / "index.html").read_text(encoding="utf-8").lower()


def test_sign_bundle_tamper_detection_and_cli(tmp_path):
    ir, bundles = _sample_ir_and_bundle()
    compile_medstory_bundle(ir, bundles, str(tmp_path), offline_mode=True)

    dossier = inspect_bundle_for_review(str(tmp_path))
    assert dossier["governance"]["effective_review_status"] == "ai_draft"
    assert dossier["absolute_risk_summary"]["events_prevented_per_100"] == 10

    gov = sign_bundle(
        str(tmp_path),
        reviewer_name="Dr. Alex Lim",
        credentials="MBBS, MRCP",
        institution="Community Heart Clinic",
        status="approved_for_patient_use",
        notes="Checked absolute numbers and harms against full text.",
    )
    assert gov["integrity_valid"] is True
    assert gov["tampered"] is False
    assert gov["effective_review_status"] == "approved_for_patient_use"

    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    handout = (tmp_path / "handout.html").read_text(encoding="utf-8")
    handout_zh = (tmp_path / "handout_zh-Hans.html").read_text(encoding="utf-8")
    assert "Dr. Alex Lim, MBBS, MRCP (Community Heart Clinic)" in html
    assert f"sha256:{gov['content_sha256'][:12]}" in html
    assert "Approved for Patient Use" in handout
    assert "已获临床批准用于患者" in handout_zh
    assert "Dr. Alex Lim" in handout

    gate = verify_wcag_and_fidelity_gate(str(tmp_path), ir)
    assert gate["passed"] is True
    assert gate["static_a11y_checks"]["clinician_signoff_integrity"] is True

    cli_ok = subprocess.run(
        [sys.executable, "-m", "mcp_server.tools.clinician_review", "verify", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_ok.returncode == 0
    assert "approved_for_patient_use" in cli_ok.stdout

    # Mutate a single PanelBeat sentence after signing -> hash mismatch must catch tampering
    data_file = tmp_path / "story-data.json"
    tampered_payload = json.loads(data_file.read_text(encoding="utf-8"))
    tampered_payload["bundles"]["en"]["storyboard"]["acts"][0]["beats"][0]["spoken_line"] = "999 patients were cured!"
    data_file.write_text(json.dumps(tampered_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    tampered_gov = verify_clinician_signoff(tampered_payload["clinical_ir"], tampered_payload["bundles"])
    assert tampered_gov["integrity_valid"] is False
    assert tampered_gov["tampered"] is True
    assert tampered_gov["effective_review_status"] == "ai_draft"
    assert compute_clinical_content_sha256(ir, bundles) != tampered_gov["content_sha256"]

    tampered_gate = verify_wcag_and_fidelity_gate(str(tmp_path), ir)
    assert tampered_gate["passed"] is False
    assert tampered_gate["static_a11y_checks"]["clinician_signoff_integrity"] is False

    cli_fail = subprocess.run(
        [sys.executable, "-m", "mcp_server.tools.clinician_review", "verify", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_fail.returncode == 1
