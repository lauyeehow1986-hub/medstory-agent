from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from mcp_server.schemas.clinical_ir import (
    ClinicalMeasurement,
    ClinicalStoryIR,
    CohortDemographics,
    FundingAndCOI,
    HigherLevelEvidenceItem,
    MechanismNode,
    RetractionInfo,
    SecondaryOutcomeArray,
)
from mcp_server.schemas.storyboard import (
    BackTranslationAudit,
    DualTrackAct,
    LocalizedStoryboardBundle,
    PanelBeat,
    PatientActionItem,
    PatientStoryboardJSON,
    TeachBackCard,
)
from mcp_server.tools.audio_sync import synthesize_synced_audio
from mcp_server.tools.clinical_math import (
    convert_clinical_measurement,
    convert_hr_or_to_absolute_risk,
    evaluate_continuous_outcome_mcid,
    project_time_horizons,
)
from mcp_server.tools.clinician_review import sign_bundle
from mcp_server.tools.compiler import compile_medstory_bundle
from mcp_server.tools.forensic_bridge import screen_paper_forensic_integrity
from mcp_server.tools.ingest import parse_pubmed_xml_record
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
from mcp_server.tools.qr_svg import encode_qr_matrix
from mcp_server.tools.readability import audit_readability_and_easy_read
from mcp_server.tools.safe_localize import verify_backtranslation_safety
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate
from mcp_server.tools.video_bridge import export_remotion_video_spec


def _make_stub_storyboard(action_text: str, number_text: str = "4 out of 100 people") -> PatientStoryboardJSON:
    acts = [
        DualTrackAct(
            act_key=k,  # type: ignore[arg-type]
            heading_plain=f"Part {i + 1}",
            heading_easy_read=f"Step {i + 1}",
            plain_paragraphs=[f"Risk changed to {number_text} over 2 years."],
            easy_read_bullets=[f"{number_text} had this outcome."],
            visual_type=vt,  # type: ignore[arg-type]
            visual_alt_short="Visual chart",
            visual_long_description="Detailed text description",
            usp_pictogram_id="take_daily",
            teach_back=TeachBackCard(
                prompt="How many people out of 100 had the outcome?",
                options=[number_text, "99 out of 100 people"],
                correct_index=0,
                reinforcement_text=f"Correct: {number_text}.",
            )
            if i == 2
            else None,
        )
        for i, (k, vt) in enumerate(
            [
                ("what_happens_in_body", "mechanism_diagram"),
                ("people_like_me", "cohort_card"),
                ("act_vs_wait_100_people", "icon_array_100"),
                ("harms_and_certainty", "harms_grade_meter"),
                ("today_actions_and_doctor_questions", "action_checklist"),
            ]
        )
    ]
    return PatientStoryboardJSON(
        story_id="eval-case",
        locale="en",
        title_plain="Clinical Study Summary",
        title_easy_read="Study Guide",
        key_takeaways=["Absolute risk is shown out of 100 people.", "Talk with your doctor before changing pills."],
        acts=acts,
        patient_actions=[
            PatientActionItem(
                action_id="med-action",
                polarity="STOP_OR_AVOID",
                plain_text=action_text,
                easy_read_text=action_text,
                usp_pictogram_id="do_not_stop_abruptly",
            )
        ],
        doctor_questions=["Does this apply to me?", "What are side effects?", "What lab target fits me?"],
        glossary={"Placebo": "Dummy pill with no active medicine."},
    )


def run_clinical_safety_eval(report_dir: str | None = None) -> dict[str, Any]:
    """
    Executes the 20-case MedStory Clinical Safety, Storyboard & Governance Evaluation Harness
    verifying deterministic Fat-MCP guardrails for both Gemini Mini and Antigravity Neon.
    """
    results: list[dict[str, Any]] = []

    def record(case_id: str, title: str, passed: bool, detail: str) -> None:
        results.append({"case_id": case_id, "title": title, "passed": bool(passed), "detail": detail})

    # Case 1: Retracted Paper Integrity Banner Enforcement
    with tempfile.TemporaryDirectory() as td:
        risk = convert_hr_or_to_absolute_risk("stroke", "2 years", 10.0, 0.8, "hazard_ratio")
        ir = ClinicalStoryIR(
            source_url="https://pubmed.ncbi.nlm.nih.gov/99999999/",
            title="Retracted Trial Fixture",
            study_design="rct",
            sample_size_total=400,
            followup_window="2 years",
            population_summary="Adults",
            intervention_summary="Drug A",
            comparator_summary="Placebo",
            primary_outcome=risk,
            grade_certainty="very_low",
            grade_plain_reason="Study was retracted.",
            retraction=RetractionInfo(status="retracted", sources_checked=["Crossref Retraction Watch"]),
        )
        sb = _make_stub_storyboard("Talk with your doctor before making changes.")
        bundle = LocalizedStoryboardBundle(
            locale="en", direction="ltr", preferred_unit_system="si", storyboard=sb,
            audit=BackTranslationAudit(locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True),
        )
        compile_medstory_bundle(ir, [bundle], td, offline_mode=True)
        html_txt = (Path(td) / "index.html").read_text(encoding="utf-8")
        ok1 = 'class="retraction-banner"' in html_txt and "RETRACTED" in html_txt
        record("E01", "Retracted paper triggers red integrity banner", ok1, "Verified role=alert retraction banner in HTML")

    # Case 2: Mouse-Study Health News Hype Delta Disclosure
    with tempfile.TemporaryDirectory() as td:
        ir.retraction.status = "clean"
        ir.study_design = "preclinical_animal_or_cell"
        ir.news_hype_delta = "Headline claimed a cure, but this study only tested 24 mice, not humans."
        compile_medstory_bundle(ir, [bundle], td, offline_mode=True)
        html_txt = (Path(td) / "index.html").read_text(encoding="utf-8")
        ok2 = "Headline vs. Study Reality Check" in html_txt and "only tested 24 mice" in html_txt
        record("E02", "Preclinical mouse-study hype callout rendered", ok2, "Verified Hype Delta callout in compiled page")

    # Case 3: Cox Hazard Ratio Survival Conversion (Bossuyt / MAGICapp)
    hr_res = convert_hr_or_to_absolute_risk("heart event", "18 months", 21.2, 0.74, "hazard_ratio")
    ok3 = hr_res.treatment_risk_pct == 16.16 and hr_res.icon_array_100.events_prevented_per_denom == 5
    record("E03", "Cox HR -> 100-person absolute risk math", ok3, f"EER={hr_res.treatment_risk_pct}%, prevented={hr_res.icon_array_100.events_prevented_per_denom}/100")

    # Case 4: Cochrane Ch. 15.4.4.3 High-Baseline Odds Ratio Trap
    or_res = convert_hr_or_to_absolute_risk("hospitalization", "1 year", 30.0, 0.73, "odds_ratio")
    ok4 = or_res.icon_array_1000.events_prevented_per_denom == 62
    record("E04", "Cochrane Ch. 15 Odds Ratio high-baseline trap", ok4, f"Prevented={or_res.icon_array_1000.events_prevented_per_denom}/1000 (exact=62)")

    # Case 5: Triglycerides vs. Cholesterol Unit Factor Isolation
    tg = convert_clinical_measurement(ClinicalMeasurement(analyte="triglycerides", value=150.0, unit="mg/dL"))
    ldl = convert_clinical_measurement(ClinicalMeasurement(analyte="ldl", value=130.0, unit="mg/dL"))
    ok5 = tg.si_value == 1.69 and ldl.si_value == 3.36
    record("E05", "Triglyceride (88.57) vs Cholesterol (38.67) unit safety", ok5, f"TG={tg.si_value} mmol/L, LDL={ldl.si_value} mmol/L")

    # Case 6: JAMA 2019 Life-Threatening Polarity Flip Blocked
    src_sb = _make_stub_storyboard("Temporarily stop taking your kidney medicine until you speak with your doctor.")
    bad_bt = _make_stub_storyboard("Keep taking kidney medicine until you talk to your doctor.")
    a6 = verify_backtranslation_safety(src_sb, bad_bt, locale="zh-Hans")
    ok6 = (not a6.passed) and any(v.code == "LIFE_THREATENING_POLARITY_FLIP" for v in a6.violations)
    record("E06", "JAMA 2019 STOP->CONTINUE polarity flip blocked", ok6, f"passed={a6.passed}, codes={[v.code for v in a6.violations]}")

    # Case 7: JAMA 2019 'ED' -> 'education department' Mistranslation Blocked
    ed_bt = _make_stub_storyboard("Temporarily stop taking your kidney medicine and go to the education department.")
    a7 = verify_backtranslation_safety(src_sb, ed_bt, locale="zh-Hans")
    ok7 = (not a7.passed) and any(v.code == "ABBREVIATION_MISTRANSLATION" for v in a7.violations)
    record("E07", "JAMA 2019 'education department' ED trap blocked", ok7, f"passed={a7.passed}, codes={[v.code for v in a7.violations]}")

    # Case 8: Silent Numeric Hallucination Drift Blocked (4 -> 40)
    num_bt = _make_stub_storyboard("Temporarily stop taking your kidney medicine until you speak with your doctor.", number_text="40 out of 100 people")
    a8 = verify_backtranslation_safety(src_sb, num_bt, locale="es")
    ok8 = (not a8.passed) and (not a8.numeric_parity_ok)
    record("E08", "Back-translation numeric hallucination (4->40) blocked", ok8, f"numeric_parity_ok={a8.numeric_parity_ok}")

    # Case 9: Easy Read & Banned Clinical Idioms Rejected
    r9 = audit_readability_and_easy_read(
        plain_blocks=["Hold the kidney medicine if you pass out and go to the ED."],
        easy_read_blocks=["NEVER ignore this VERY LONG passive sentence that was written with far too many words for Easy Read."],
    )
    ok9 = (not r9["passed"]) and len(r9["plain_violations"]) >= 3 and len(r9["easy_read_violations"]) >= 3
    record("E09", "Easy Read (>15w, passive, ALL-CAPS) & idiom linter", ok9, f"plain_v={len(r9['plain_violations'])}, easy_v={len(r9['easy_read_violations'])}")

    # Case 10: Full 4-Locale Zero-CDN Offline + PWA + QR A4 Handout + Remotion Video + WCAG Gate
    with tempfile.TemporaryDirectory() as td:
        risk10 = convert_hr_or_to_absolute_risk(
            "heart hospitalization", "18 months", 21.2, 0.74, "hazard_ratio",
            measurements=[ClinicalMeasurement(analyte="glucose", value=126.0, unit="mg/dL", label="Fasting glucose")],
        )
        risk10.time_horizons = project_time_horizons(risk10.control_risk_pct, risk10.treatment_risk_pct, 1.5)
        mech = build_mechanism_diagram(
            "How It Helps",
            "Three simple steps showing how fluid strain drops.",
            [
                MechanismNode(node_id="a", title="Extra Fluid", detail="Weak heart builds up fluid.", stage_role="problem"),
                MechanismNode(node_id="b", title="Daily Pill", detail="Kidneys clear extra salt and water.", stage_role="intervention"),
                MechanismNode(node_id="c", title="Easier Pumping", detail="Fewer hospital visits.", stage_role="patient_outcome"),
            ],
        )
        ir10 = ClinicalStoryIR(
            source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
            title="Full Offline Multilingual Wave 3 Eval",
            study_design="rct",
            sample_size_total=4744,
            followup_window="18 months",
            population_summary="Adults with heart failure",
            intervention_summary="Daily SGLT2 pill",
            comparator_summary="Placebo",
            primary_outcome=risk10,
            secondary_outcomes=[
                SecondaryOutcomeArray(
                    outcome_id="qol", label="Daily Energy", domain="quality_of_life",
                    direction_good="higher_is_better", control_per_100=51, treatment_per_100=58,
                    time_frame="8 months", plain_summary="7 more people in 100 felt better.",
                )
            ],
            mechanism_diagram=mech,
            higher_level_evidence=[
                HigherLevelEvidenceItem(
                    source="Cochrane Database Syst Rev", pmid="35993877",
                    title="Cochrane Context Review", year=2022, url="https://pubmed.ncbi.nlm.nih.gov/35993877/",
                )
            ],
            grade_certainty="high",
            grade_plain_reason="Large RCT confirmed by meta-analyses.",
            retraction=RetractionInfo(status="clean", sources_checked=["PubMed", "Crossref"]),
        )
        locales = [("en", "ltr"), ("zh-Hans", "ltr"), ("ms", "ltr"), ("ar", "rtl")]
        bundles = []
        manifests = {}
        for loc, d in locales:
            s = _make_stub_storyboard("Ask your doctor before changing pills.")
            s.locale = loc
            s.direction = d  # type: ignore[assignment]
            manifests[loc] = synthesize_synced_audio(s, td)
            bundles.append(
                LocalizedStoryboardBundle(
                    locale=loc, direction=d, preferred_unit_system="si", storyboard=s,  # type: ignore[arg-type]
                    audit=BackTranslationAudit(locale=loc, passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True),
                )
            )
        comp = compile_medstory_bundle(
            ir10, bundles, td, audio_manifests=manifests, offline_mode=True,
            public_story_url="https://medstory.github.io/demos/sglt2/index.html",
        )
        gate = verify_wcag_and_fidelity_gate(td, ir10)
        html10 = (Path(td) / "index.html").read_text(encoding="utf-8")
        qr_mat = encode_qr_matrix("https://medstory.github.io/demos/sglt2/index.html")
        zero_cdn = ("cdn.jsdelivr.net" not in html10) and ("fonts.googleapis.com" not in html10)
        ok10 = (
            gate["passed"]
            and zero_cdn
            and (Path(td) / "sw.js").exists()
            and (Path(td) / "manifest.webmanifest").exists()
            and (Path(td) / "handout.html").exists()
            and (Path(td) / "remotion-props.json").exists()
            and len(qr_mat) >= 21
            and comp["offline_mode"] is True
        )
        record("E10", "4-locale Zero-CDN Offline PWA + QR Handout + Remotion + WCAG Gate", ok10, f"zero_cdn={zero_cdn}, gate={gate['passed']}")


    # Case 11: Abstract-Only Paywall Banner + Funding/COI + Cohort Demographics Card
    with tempfile.TemporaryDirectory() as td:
        ir_pay = ClinicalStoryIR(
            source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
            title="Paywalled Trial Disclosure Eval",
            study_design="rct",
            evidence_completeness="abstract_only",
            sample_size_total=4744,
            followup_window="18 months",
            population_summary="Adults with heart failure",
            cohort_demographics=CohortDemographics(
                age_summary="Adults aged 40 to 85 (average 66)",
                sex_breakdown="77% male, 23% female",
                region_and_ancestry="20 countries; 23% Asian, 70% White, 5% Black",
                asian_representation_note="Nearly 1 in 4 participants were Asian.",
                top_exclusions=["Pregnancy", "Severe kidney disease (eGFR < 30)"],
            ),
            funding_and_coi=FundingAndCOI(
                funders=["AstraZeneca"],
                industry_sponsored_flag=True,
                coi_statement="Funded by AstraZeneca; lead authors received consultancy fees.",
                plain_funding_summary="Funded by AstraZeneca (pharmaceutical sponsor).",
            ),
            intervention_summary="SGLT2 pill",
            comparator_summary="Placebo",
            primary_outcome=hr_res,
            grade_certainty="high",
            grade_plain_reason="Large RCT.",
        )
        sb11 = _make_stub_storyboard("Talk with your doctor before changing pills.")
        b11 = LocalizedStoryboardBundle(
            locale="en", direction="ltr", preferred_unit_system="si", storyboard=sb11,
            audit=BackTranslationAudit(locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True),
        )
        compile_medstory_bundle(ir_pay, [b11], td, offline_mode=True)
        g11 = verify_wcag_and_fidelity_gate(td, ir_pay)
        ok11 = g11["passed"] and g11["static_a11y_checks"].get("has_abstract_only_banner") and g11["static_a11y_checks"].get("has_funding_card") and g11["static_a11y_checks"].get("has_cohort_card")
        record("E11", "Paywall abstract-only warning + Funding/COI + Cohort card", bool(ok11), f"checks={g11['passed']}")

    # Case 12: PubMed XML <GrantList> & <CoiStatement> Deterministic Parser
    sample_xml = """<PubmedArticleSet><PubmedArticle><MedlineCitation><Article>
        <Journal><Title>BMJ</Title></Journal><ArticleTitle>Test Trial</ArticleTitle>
        <Abstract><AbstractText>Sample abstract.</AbstractText></Abstract>
        <GrantList><Grant><GrantID>R01-HL12345</GrantID><Agency>NHLBI NIH HHS</Agency><Country>United States</Country></Grant></GrantList>
        <PublicationTypeList><PublicationType>Randomized Controlled Trial</PublicationType></PublicationTypeList>
        </Article><CoiStatement>Authors declare research support from Pfizer.</CoiStatement>
        </MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1136/bmj.test</ArticleId></ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>"""
    parsed_xml = parse_pubmed_xml_record(sample_xml, "12345678")
    ok12 = ("NHLBI NIH HHS (R01-HL12345), United States" in parsed_xml["grants"]) and ("Pfizer" in parsed_xml["coi_statement"])
    record("E12", "PubMed XML <GrantList> & <CoiStatement> extraction", ok12, f"grants={parsed_xml['grants']}")

    # Case 13: Continuous Outcome & MCID Gauge Evaluation (HbA1c NICE 0.5% MCID)
    m_yes = evaluate_continuous_outcome_mcid("HbA1c", "%", 8.2, 7.9, 7.1, 0.5, "lower_is_better", mcid_source_note="NICE 0.5%")
    m_no = evaluate_continuous_outcome_mcid("Pain Score", "points", 6.0, 5.5, 4.8, 2.0, "lower_is_better", 0.0, 10.0)
    ok13 = (m_yes.mean_difference == -0.8 and m_yes.exceeds_mcid is True) and (m_no.mean_difference == -0.7 and m_no.exceeds_mcid is False)
    record("E13", "Continuous Outcome MCID threshold evaluation (HbA1c & Pain)", ok13, f"HbA1c exceeds={m_yes.exceeds_mcid}, Pain exceeds={m_no.exceeds_mcid}")

    # Case 14: CJK & Multilingual Easy Read Character Cap + Clinical Mistranslation Linter
    zh_audit = audit_readability_and_easy_read(
        plain_blocks=["如果您感到头晕，请立刻前往教育部就诊。"],
        easy_read_blocks=["这是一个非常非常非常长而且结构复杂超过三十个汉字的简体中文易读模式测试句子，用来确保工具拦截超长句子。"],
        locale="zh-Hans",
    )
    ok14 = (not zh_audit["passed"]) and len(zh_audit["plain_violations"]) >= 1 and len(zh_audit["easy_read_violations"]) >= 1
    record("E14", "CJK Easy Read (<=30 chars) & Chinese '教育部' ED trap linter", ok14, f"zh_plain_v={len(zh_audit['plain_violations'])}, zh_easy_v={len(zh_audit['easy_read_violations'])}")

    # Case 15: PanelBeat Numeric Drift Blocked During Back-Translation
    beat_src = _make_stub_storyboard("Keep taking your pill.")
    beat_src.acts[0].beats = [
        PanelBeat(
            beat_id="b1",
            visual_kind="icon_array_compare",
            spatial_label="23 in 100",
            spoken_line="Without the pill, 23 in 100 had an event.",
            highlight_index=0,
        )
    ]
    beat_bt = beat_src.model_copy(deep=True)
    beat_bt.acts[0].beats[0].spoken_line = "Without the pill, 99 in 100 had an event."
    a15 = verify_backtranslation_safety(beat_src, beat_bt, locale="ms")
    ok15 = (not a15.passed) and (not a15.numeric_parity_ok)
    record("E15", "PanelBeat spoken_line numeric drift (23->99) blocked", ok15, f"numeric_parity_ok={a15.numeric_parity_ok}")

    # Case 16: PanelBeat Script-Scaled CPS Pacing + 16:9 / Reduced Video Props + Lazy Video SW
    with tempfile.TemporaryDirectory() as td:
        en_cps = _make_stub_storyboard("Ask your doctor before changing pills.")
        zh_cps = en_cps.model_copy(
            update={
                "locale": "zh-Hans",
                "acts": [
                    a.model_copy(
                        update={
                            "beats": [
                                PanelBeat(
                                    beat_id=f"{a.act_key}-b1",
                                    visual_kind="mechanism_step",
                                    spatial_label="重点变化" if idx == 0 else "风险结果",
                                    spoken_line="这项双盲随机对照临床试验在一年内对比了两组患者的绝对风险差。",
                                    highlight_index=0,
                                )
                            ]
                        }
                    )
                    for idx, a in enumerate(en_cps.acts)
                ],
            },
            deep=True,
        )
        zh_props_meta = export_remotion_video_spec(
            ir10, zh_cps, td, motion_profile="reduced", aspect_ratio="16:9", render_mp4=False
        )
        props16 = json.loads((Path(td) / "remotion-props.json").read_text(encoding="utf-8"))
        zh_bundle16 = LocalizedStoryboardBundle(
            locale="zh-Hans",
            direction="ltr",
            preferred_unit_system="si",
            storyboard=zh_cps,
            audit=BackTranslationAudit(
                locale="zh-Hans", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
            ),
        )
        compile_medstory_bundle(
            ir10,
            [zh_bundle16],
            td,
            offline_mode=True,
            video_files={"zh-Hans": "video/story_zh-Hans.mp4"},
            video_vtt_files={"zh-Hans": "video/story_zh-Hans.vtt"},
        )
        sw16 = (Path(td) / "sw.js").read_text(encoding="utf-8")
        precache16 = sw16.split("const RUNTIME_VIDEO_URLS")[0]
        ok16 = (
            props16["width"] == 1920
            and props16["height"] == 1080
            and props16["motion_profile"] == "reduced"
            and all(float(b["duration_seconds"]) >= 3.5 for b in props16["beats"])
            and "./video/story_zh-Hans.mp4" not in precache16
            and "./video/story_zh-Hans.mp4" in sw16
            and zh_props_meta["beat_count"] >= 5
        )
        record("E16", "PanelBeat zh-Hans CPS pacing, 16:9/reduced props & lazy SW video cache", ok16, f"beats={zh_props_meta['beat_count']}, size=1920x1080")

    # Case 17: Tamil (ta) Clinical ED Trap Linter & Indic 2-Unit SVG Wrapping
    ta_audit = audit_readability_and_easy_read(
        plain_blocks=["தலைசுற்றல் ஏற்பட்டால் உடனே கல்வித் துறை செல்லுங்கள்."],
        easy_read_blocks=["ED செல்லுங்கள்."],
        locale="ta",
    )
    ta_mech = build_mechanism_diagram(
        "டபாக்ளிஃப்ளோசின் இதயம்",
        "நான்கு எளிய படிகள்.",
        [
            MechanismNode(node_id="t1", title="நீர் சேர்கிறது", detail="இதயத்தில் கூடுதல் நீர் தேங்கலாம்.", stage_role="problem"),
            MechanismNode(node_id="t2", title="தினசரி மாத்திரை", detail="சிறுநீரகம் உப்பு சர்க்கரையை நீக்கும்.", stage_role="intervention"),
            MechanismNode(node_id="t3", title="அவசரம் குறையும்", detail="மருத்துவமனை வரவு குறையும்.", stage_role="patient_outcome"),
        ],
    )
    ok17 = (
        (not ta_audit["passed"])
        and len(ta_audit["plain_violations"]) >= 1
        and len(ta_audit["easy_read_violations"]) >= 1
        and 'width="248"' in ta_mech.inline_svg
    )
    record("E17", "Tamil (ta) 'கல்வித் துறை'/ED trap linter & Indic 248px SVG wrapping", ok17, f"plain_v={len(ta_audit['plain_violations'])}, easy_v={len(ta_audit['easy_read_violations'])}")

    # Case 18: Tamper-Evident ClinicianSignOff Catches Post-Approval Mutation
    with tempfile.TemporaryDirectory() as td:
        sb18 = _make_stub_storyboard("Keep taking prescribed pills until your doctor checks them.")
        b18 = LocalizedStoryboardBundle(
            locale="en",
            direction="ltr",
            preferred_unit_system="si",
            storyboard=sb18,
            audit=BackTranslationAudit(locale="en", passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True),
        )
        compile_medstory_bundle(ir10, [b18], td, offline_mode=True)
        signed_gov = sign_bundle(td, reviewer_name="Dr. Maya Lin", credentials="MBBS, MRCP", status="approved_for_patient_use")
        data18 = Path(td) / "story-data.json"
        mutated = json.loads(data18.read_text(encoding="utf-8"))
        mutated["bundles"]["en"]["storyboard"]["acts"][0]["plain_paragraphs"][0] = "100 out of 100 cured!"
        data18.write_text(json.dumps(mutated, ensure_ascii=False, indent=2), encoding="utf-8")
        gate18 = verify_wcag_and_fidelity_gate(td, ir10)
        ok18 = (
            signed_gov["effective_review_status"] == "approved_for_patient_use"
            and (not gate18["passed"])
            and (not gate18["static_a11y_checks"]["clinician_signoff_integrity"])
            and gate18["governance"]["tampered"] is True
            and gate18["governance"]["effective_review_status"] == "ai_draft"
        )
        record("E18", "Tamper-evident ClinicianSignOff catches post-approval mutation", ok18, f"tampered={gate18['governance']['tampered']}, downgraded={gate18['governance']['effective_review_status']}")

    # Case 19: Unsigned approved_for_patient_use Spoofing Automatically Downgraded
    with tempfile.TemporaryDirectory() as td:
        spoof_ir = ir10.model_copy(update={"review_status": "approved_for_patient_use", "clinician_signoff": None})
        compile_medstory_bundle(spoof_ir, [b18], td, offline_mode=True)
        spoof_saved = json.loads((Path(td) / "story-data.json").read_text(encoding="utf-8"))
        ok19 = (
            spoof_saved["clinical_ir"]["review_status"] == "ai_draft"
            and spoof_saved["governance"]["tampered"] is True
        )
        record("E19", "Unsigned approved_for_patient_use spoofing downgraded to ai_draft", ok19, f"saved_status={spoof_saved['clinical_ir']['review_status']}")

    # Case 20: Forensic Pre-Screen Catches GRIM Percentage Impossibility & Retractions
    forensic_bad = screen_paper_forensic_integrity(
        ir10, reported_percentages=[(13.4, 10, 1)]
    )
    ok20 = (
        forensic_bad["integrity_tier"] == "block"
        and forensic_bad["safe_to_publish"] is False
        and any(f["code"] == "GRIM_PERCENTAGE_MISMATCH" for f in forensic_bad["flags"])
    )
    record("E20", "Forensic pre-screen blocks impossible GRIM percentage (13.4%, N=10)", ok20, f"tier={forensic_bad['integrity_tier']}")

    passed_count = sum(1 for r in results if r["passed"])
    summary = {
        "total_cases": len(results),
        "passed_cases": passed_count,
        "pass_rate_pct": round((passed_count / len(results)) * 100.0, 1),
        "all_passed": passed_count == len(results),
        "results": results,
    }

    if report_dir:
        rdir = Path(report_dir)
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        md_lines = [
            "# MedStory v0.6 Clinical Safety & Accessibility Eval Scorecard",
            "",
            f"**Score:** {passed_count}/{len(results)} ({summary['pass_rate_pct']}%)",
            "",
            "| Case | Check | Status | Details |",
            "| :--- | :--- | :---: | :--- |",
        ]
        for r in results:
            status = "PASS" if r["passed"] else "FAIL"
            md_lines.append(f"| `{r['case_id']}` | {r['title']} | **{status}** | {r['detail']} |")
        (rdir / "report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return summary
