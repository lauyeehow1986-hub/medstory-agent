import json
from pathlib import Path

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
    PatientActionItem,
    PatientStoryboardJSON,
    TeachBackCard,
)
from mcp_server.tools.audio_sync import synthesize_synced_audio
from mcp_server.tools.clinical_math import (
    convert_hr_or_to_absolute_risk,
    evaluate_continuous_outcome_mcid,
    project_time_horizons,
)
from mcp_server.tools.compiler import compile_medstory_bundle
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
from mcp_server.tools.readability import audit_readability_and_easy_read
from mcp_server.tools.verify_gate import verify_wcag_and_fidelity_gate


def test_easy_read_and_idiom_linter_catches_violations():
    res = audit_readability_and_easy_read(
        plain_blocks=["Hold the kidney medicine if you pass out and visit the ED."],
        easy_read_blocks=[
            "This very long medical sentence was written in passive voice with way too many words for an Easy Read bullet point."
        ],
    )
    assert res["passed"] is False
    assert len(res["plain_violations"]) >= 3
    assert len(res["easy_read_violations"]) >= 2


def test_end_to_end_v03_wave2_compile(tmp_path: Path):
    risk = convert_hr_or_to_absolute_risk(
        outcome_name="worsening heart failure or cardiovascular death",
        followup_window="18 months",
        baseline_risk_pct=21.2,
        effect_ratio=0.74,
        measure_type="hazard_ratio",
        ratio_ci_low=0.65,
        ratio_ci_high=0.85,
        adverse_excess_pct=2.0,
        measurements=[
            ClinicalMeasurement(analyte="glucose", value=126.0, unit="mg/dL", label="Fasting glucose"),
            ClinicalMeasurement(analyte="hba1c", value=7.0, unit="%", label="HbA1c"),
            ClinicalMeasurement(analyte="creatinine_serum", value=1.2, unit="mg/dL", label="Kidney creatinine"),
            ClinicalMeasurement(analyte="hemoglobin", value=13.5, unit="g/dL", label="Hemoglobin"),
        ],
    )
    risk.time_horizons = project_time_horizons(
        control_risk_pct=risk.control_risk_pct,
        treatment_risk_pct=risk.treatment_risk_pct,
        observed_years=1.5,
        target_years=[1.0, 3.0, 5.0],
    )

    mech = build_mechanism_diagram(
        title="How an SGLT2 Pill Eases Strain on a Weakened Heart",
        accessible_description="Four steps showing how removing excess sugar and salt via the kidneys reduces fluid pressure on the heart and prevents hospital stays.",
        nodes=[
            MechanismNode(node_id="m1", title="Extra Fluid Pressure", detail="A weakened heart struggles when extra fluid builds up.", stage_role="problem"),
            MechanismNode(node_id="m2", title="Daily SGLT2 Pill", detail="Signals kidneys to release excess sugar and salt safely.", stage_role="intervention"),
            MechanismNode(node_id="m3", title="Lighter Heart Workload", detail="Less fluid pressure helps your heart pump more easily.", stage_role="body_response"),
            MechanismNode(node_id="m4", title="Fewer Hospital Stays", detail="About 5 fewer people in 100 face a major heart setback.", stage_role="patient_outcome"),
        ],
    )

    ir = ClinicalStoryIR(
        source_url="https://pubmed.ncbi.nlm.nih.gov/31535829/",
        pmid="31535829",
        title="Daily SGLT2 Pill in Heart Failure — Patient Data Story (v0.6 Demo)",
        journal="NEJM",
        publication_year=2019,
        study_design="rct",
        sample_size_total=4744,
        followup_window="18 months",
        population_summary="Adults with weakened heart pumping (heart failure), with or without diabetes.",
        cohort_demographics=CohortDemographics(
            age_summary="Adults aged 22 to 94 (average age 66)",
            sex_breakdown="77% male, 23% female",
            region_and_ancestry="20 countries; 23% Asian, 70% White, 5% Black",
            asian_representation_note="Nearly 1 in 4 participants were Asian, supporting relevance across Asia.",
            top_exclusions=["Type 1 diabetes", "Severe kidney disease (eGFR < 30 mL/min)", "Pregnancy or breastfeeding"],
        ),
        continuous_outcomes=[
            evaluate_continuous_outcome_mcid(
                metric_name="3-Month Average Blood Sugar (HbA1c, diabetes subgroup)",
                unit="%",
                baseline_value=8.1,
                control_end_value=7.9,
                treatment_end_value=7.3,
                mcid_threshold=0.5,
                direction_good="lower_is_better",
                scale_min=5.5,
                scale_max=9.5,
                secondary_unit_note="Drop of 0.6% equals roughly 6.6 mmol/mol (IFCC)",
                mcid_source_note="NICE guideline clinical relevance threshold: 0.5% (5 mmol/mol)",
            )
        ],
        funding_and_coi=FundingAndCOI(
            funders=["AstraZeneca (DAPA-HF Trial Sponsor)"],
            industry_sponsored_flag=True,
            coi_statement="Funded by AstraZeneca; independent academic executive committee oversaw trial analysis.",
            plain_funding_summary="Funded by pharmaceutical sponsor AstraZeneca, with results confirmed by independent academic meta-analyses.",
        ),
        intervention_summary="Daily SGLT2 pill added to standard heart care.",
        comparator_summary="Dummy pill (placebo) plus standard heart care.",
        primary_outcome=risk,
        secondary_outcomes=[
            SecondaryOutcomeArray(
                outcome_id="hosp",
                label="Heart Failure Hospital Stay",
                domain="clinical_event",
                direction_good="lower_is_better",
                control_per_100=14,
                treatment_per_100=10,
                time_frame="Over 18 months",
                plain_summary="4 fewer people in 100 needed a hospital stay for heart failure.",
            ),
            SecondaryOutcomeArray(
                outcome_id="qol",
                label="Noticeable Daily Energy & Symptom Relief",
                domain="quality_of_life",
                direction_good="higher_is_better",
                control_per_100=51,
                treatment_per_100=58,
                time_frame="At 8 months",
                plain_summary="7 more people in 100 reported feeling meaningfully less breathless and tired.",
            ),
            SecondaryOutcomeArray(
                outcome_id="dehydration",
                label="Mild Dehydration or Low Fluid Volume",
                domain="side_effect",
                direction_good="lower_is_better",
                control_per_100=6,
                treatment_per_100=8,
                time_frame="Over 18 months",
                plain_summary="About 2 extra people in 100 experienced mild dehydration; staying hydrated helps.",
            ),
        ],
        mechanism_diagram=mech,
        higher_level_evidence=[
            HigherLevelEvidenceItem(
                source="Cochrane Database Syst Rev",
                pmid="35993877",
                title="SGLT2 inhibitors for heart failure across randomized clinical trials (pooled meta-analysis context)",
                year=2022,
                url="https://pubmed.ncbi.nlm.nih.gov/35993877/",
                plain_context_note="Large multi-trial meta-analyses confirm consistent reductions in heart failure hospital stays.",
            )
        ],
        key_harms=["Mild dehydration or low fluid volume in about 2 extra people per 100."],
        grade_certainty="high",
        grade_plain_reason="Large multi-country randomized trial confirmed by independent meta-analyses.",
        retraction=RetractionInfo(status="clean", sources_checked=["PubMed E-utilities", "Crossref Retraction Watch"]),
        review_status="ai_draft",
    )

    def make_sb(locale: str, direction: str, title: str) -> LocalizedStoryboardBundle:
        acts = [
            DualTrackAct(
                act_key=k,
                heading_plain=h,
                heading_easy_read=h,
                plain_paragraphs=[
                    "Out of 100 people over 18 months, about 16 had a major heart event with the pill versus 21 without it."
                ],
                easy_read_bullets=[
                    "This pill helps your heart and kidneys work with less strain.",
                    "5 fewer people in 100 had a major heart setback.",
                ],
                visual_type=vt,
                visual_alt_short="100-person icon comparison: 16 still occur, 5 prevented, 2 extra mild side effects.",
                visual_long_description="Over 18 months, 21 out of 100 people without the pill had worsening heart failure or death, compared to 16 out of 100 with the pill (5 prevented).",
                usp_pictogram_id=pic,
                teach_back=TeachBackCard(
                    prompt="Out of 100 people over 18 months, how many fewer had a major heart setback with the pill?",
                    options=["About 5 fewer people", "About 50 fewer people"],
                    correct_index=0,
                    reinforcement_text="Moving from 21 in 100 down to 16 in 100 prevents about 5 major setbacks per 100 people.",
                )
                if k == "act_vs_wait_100_people"
                else None,
            )
            for k, h, vt, pic in [
                ("what_happens_in_body", "1. What Happens in Your Body", "mechanism_diagram", "take_daily"),
                ("people_like_me", "2. Were People Like Me in This Study?", "cohort_card", "general_instruction"),
                ("act_vs_wait_100_people", "3. Out of 100 People: Acting vs. Waiting", "icon_array_100", "take_daily"),
                ("harms_and_certainty", "4. Side Effects and How Sure Scientists Are", "harms_grade_meter", "watch_dehydration"),
                ("today_actions_and_doctor_questions", "5. What You Can Do Today", "action_checklist", "talk_to_doctor"),
            ]
        ]
        sb = PatientStoryboardJSON(
            story_id="sglt2-demo-v03",
            locale=locale,
            direction=direction,
            preferred_unit_system="si",
            title_plain=title,
            title_easy_read=title,
            key_takeaways=[
                "About 5 fewer people in 100 had a major heart setback over 18 months.",
                "Always check with your doctor before starting or stopping heart pills.",
            ],
            acts=acts,
            patient_actions=[
                PatientActionItem(
                    action_id="ask-doc",
                    polarity="DISCUSS_WITH_DOCTOR",
                    plain_text="Ask your doctor if this medicine fits your heart and kidney numbers.",
                    easy_read_text="Talk with your doctor before changing pills.",
                    usp_pictogram_id="talk_to_doctor",
                )
            ],
            doctor_questions=[
                "Does this study match my heart and kidney health?",
                "What signs of dehydration should I watch for?",
                "What is my personal target HbA1c and kidney creatinine?",
            ],
            glossary={"Heart failure": "When the heart pumps blood more weakly than usual."},
        )
        return LocalizedStoryboardBundle(
            locale=locale,
            direction=direction,
            preferred_unit_system="si",
            storyboard=sb,
            audit=BackTranslationAudit(
                locale=locale, passed=True, human_review_required=False, numeric_parity_ok=True, polarity_invariance_ok=True
            ),
        )

    bundles = [
        make_sb("en", "ltr", "Can a Daily Heart Pill Prevent Hospital Stays?"),
        make_sb("zh-Hans", "ltr", "每日护心药能减少住院风险吗？"),
        make_sb("ms", "ltr", "Bolehkah Pil Jantung Harian Mengurangkan Kemasukan Hospital?"),
        make_sb("ar", "rtl", "هل يقلل دواء القلب اليومي من دخول المستشفى؟"),
    ]

    audio_manifests = {b.locale: synthesize_synced_audio(b.storyboard, str(tmp_path)) for b in bundles}
    compiled = compile_medstory_bundle(ir, bundles, str(tmp_path), audio_manifests=audio_manifests)

    assert compiled["has_mechanism_svg"] is True
    assert compiled["time_horizons_count"] == 3
    assert compiled["secondary_outcomes_count"] == 3
    assert compiled["higher_evidence_count"] == 1

    data = json.loads((tmp_path / "story-data.json").read_text(encoding="utf-8"))
    assert "take_daily" in data["pictograms"]
    assert len(data["clinical_ir"]["primary_outcome"]["time_horizons"]) == 3

    gate = verify_wcag_and_fidelity_gate(str(tmp_path), ir)
    assert gate["passed"] is True
    assert gate["numeric_parity"] is True
    assert all(gate["static_a11y_checks"].values())
