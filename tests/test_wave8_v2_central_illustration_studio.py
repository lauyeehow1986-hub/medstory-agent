from __future__ import annotations

import json
from pathlib import Path

from mcp_server import medstory_mcp_server as v2

STUDIO_DIR = Path(__file__).resolve().parent.parent / "docs" / "central-illustration-studio"
DATA_DIR = STUDIO_DIR / "data"


def test_v2_studio_assets_and_acceptance_gates():
    assert (STUDIO_DIR / "index.html").exists()
    assert (STUDIO_DIR / "studio.css").exists()
    assert (STUDIO_DIR / "studio.js").exists()
    assert (STUDIO_DIR / "assets" / "dapa_hf_schematic_base.png").exists()

    dapa_sb = json.loads((DATA_DIR / "dapa_hf_central_illustration_v2.json").read_text(encoding="utf-8"))
    tavi_sb = json.loads((DATA_DIR / "tavi_pathway_v2.json").read_text(encoding="utf-8"))

    for sb in (dapa_sb, tavi_sb):
        assert v2.validate_storyboard_json(sb)["pass"] is True
        audit = v2.run_blind_clinical_audit(sb)
        assert audit["pass"] is True
        assert audit["prompt_injection_findings"] == 0
        assert audit["critical_errors"] == []

    claims_payload = json.loads((DATA_DIR / "dapa_hf_claims_equator.json").read_text(encoding="utf-8"))
    assert claims_payload["validation"]["pass"] is True
    assert claims_payload["claim_bundle"]["reporting_guideline"] == "CONSORT-2025"

    journal_checks = json.loads((DATA_DIR / "journal_spec_checks.json").read_text(encoding="utf-8"))
    assert journal_checks["JACC"]["pass"] is True
    assert journal_checks["EHJ"]["pass"] is True
    assert journal_checks["SCIENTIFIC_REPORTS"]["pass"] is False

    wire = json.loads((DATA_DIR / "dapa_hf_wireframe_animatic.json").read_text(encoding="utf-8"))
    assert wire["pass"] is True
    assert (DATA_DIR / "dapa_hf_clinical_teardown.md").exists()

    vf = v2.verify_visual_finish(str(STUDIO_DIR / "assets" / "dapa_hf_schematic_base.png"), journal_preset="PATIENT_WEB")
    assert vf["pass"] is True

    minigames = json.loads((DATA_DIR / "dapa_hf_minigame_blueprints.json").read_text(encoding="utf-8"))
    assert set(minigames.keys()) == {"pathway_sequencer", "parameter_sandbox", "red_flag_spotter"}

    recipe = json.loads((DATA_DIR / "dapa_hf_reav_video_recipe.json").read_text(encoding="utf-8"))
    assert recipe["target_duration_sec"] == 30
    assert len(recipe["scenes"]) >= 3

    hf = json.loads((DATA_DIR / "dapa_hf_hyperframes_bundle.json").read_text(encoding="utf-8"))
    assert hf["pass"] is True
    assert hf["preview_settings_ui"]["bind_host"] == "127.0.0.1"

    vo = json.loads((DATA_DIR / "dapa_hf_voiceover_webvtt_plan.json").read_text(encoding="utf-8"))
    assert vo["pass"] is True
    assert vo["audience_mode"] == "patient"

    wa = json.loads((DATA_DIR / "dapa_hf_whisper_caption_audit.json").read_text(encoding="utf-8"))
    assert wa["pass"] is True
    assert wa["prompt_injection_findings"] == 0
    assert wa["ungrounded_numbers_flagged"] == []
    assert wa["wcag_cue_warnings"] == []

    doc = v2.medstory_doctor(check_reav_bridge=True, check_hyperframes_stack=True)
    assert isinstance(doc["hyperframes_local_video_ready"], bool)
    assert "edge_tts" in doc["python_modules"]
    assert "faster_whisper" in doc["python_modules"]
    assert doc["network_calls_made"] == 0


def test_v2_studio_csp_has_no_inline_handlers():
    html = (STUDIO_DIR / "index.html").read_text(encoding="utf-8")
    assert "Content-Security-Policy" in html
    assert "onclick=" not in html
    assert "onchange=" not in html


def test_v3_sprint_studio_and_preview_assets():
    assert (STUDIO_DIR / "preview.html").exists()
    assert (STUDIO_DIR / "preview.css").exists()
    assert (STUDIO_DIR / "preview.js").exists()
    assert (STUDIO_DIR / "assets" / "sprint_schematic_base.png").exists()
    assert (STUDIO_DIR / "assets" / "sprint_hyperframes_filmstrip.png").exists()
    assert (STUDIO_DIR / "assets" / "sprint_clinical_abstract.mp4").exists()

    preview_html = (STUDIO_DIR / "preview.html").read_text(encoding="utf-8")
    assert "Content-Security-Policy" in preview_html
    assert "onclick=" not in preview_html
    assert "<style>" not in preview_html
    assert "<script>" not in preview_html

    sprint_sb = json.loads((DATA_DIR / "sprint_central_illustration_v3.json").read_text(encoding="utf-8"))
    assert v2.validate_storyboard_json(sprint_sb)["pass"] is True
    audit = v2.run_blind_clinical_audit(sprint_sb)
    assert audit["pass"] is True
    assert audit["prompt_injection_findings"] == 0
    assert audit["critical_errors"] == []

    claims = json.loads((DATA_DIR / "sprint_claims_validation.json").read_text(encoding="utf-8"))
    assert claims["pass"] is True

    vf_json = json.loads((DATA_DIR / "sprint_visual_finish_report.json").read_text(encoding="utf-8"))
    assert vf_json["pass"] is True
    assert vf_json["image_path"] == "assets/sprint_schematic_base.png"
    vf_live = v2.verify_visual_finish(str(STUDIO_DIR / "assets" / "sprint_schematic_base.png"), journal_preset="PATIENT_WEB")
    assert vf_live["pass"] is True

    vtt_text = (DATA_DIR / "sprint_captions.vtt").read_text(encoding="utf-8")
    assert "P&lt;0.001" in vtt_text
    assert "P<0.001" not in vtt_text
    wa = v2.audit_whisper_captions_against_storyboard(vtt_text, sprint_sb)
    assert wa["pass"] is True
    assert wa["ungrounded_numbers_flagged"] == []
    assert wa["wcag_cue_warnings"] == []

    hf = json.loads((DATA_DIR / "sprint_hyperframes_bundle.json").read_text(encoding="utf-8"))
    assert hf["pass"] is True
    assert hf["preview_settings_ui"]["bind_host"] == "127.0.0.1"

    # Guard against accidental local absolute path leakage across committed SPRINT JSON files
    for p in DATA_DIR.glob("sprint_*.json"):
        raw = p.read_text(encoding="utf-8")
        assert "C:\\Users\\" not in raw and "C:/Users/" not in raw, f"Local path leaked in {p.name}"

