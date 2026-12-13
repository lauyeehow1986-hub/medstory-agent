from mcp_server.schemas.storyboard import DualTrackAct, PatientActionItem, PatientStoryboardJSON
from mcp_server.tools.safe_localize import verify_backtranslation_safety


def _sample_storyboard(action_plain: str, number_text: str = "4 out of 100 people") -> PatientStoryboardJSON:
    act_keys = [
        ("what_happens_in_body", "mechanism_diagram"),
        ("people_like_me", "cohort_card"),
        ("act_vs_wait_100_people", "icon_array_100"),
        ("harms_and_certainty", "harms_grade_meter"),
        ("today_actions_and_doctor_questions", "action_checklist"),
    ]
    acts = [
        DualTrackAct(
            act_key=k,
            heading_plain=f"Part {i+1}",
            heading_easy_read=f"Step {i+1}",
            plain_paragraphs=[f"Risk dropped to {number_text} over 5 years."],
            easy_read_bullets=[f"{number_text} had the event."],
            visual_type=vt,
            visual_alt_short="Visual chart",
            visual_long_description="Detailed text alternative",
        )
        for i, (k, vt) in enumerate(act_keys)
    ]
    return PatientStoryboardJSON(
        story_id="demo-1",
        locale="en",
        title_plain="How This Study Affects You",
        title_easy_read="What This Study Means",
        key_takeaways=["Benefit seen in 6 of 100 people.", "Talk to your doctor first."],
        acts=acts,
        patient_actions=[
            PatientActionItem(
                action_id="kidney-med",
                polarity="STOP_OR_AVOID",
                plain_text=action_plain,
                easy_read_text=action_plain,
            )
        ],
        doctor_questions=["Does this apply to me?", "What are side effects?", "What lab target fits me?"],
    )


def test_catches_jama_life_threatening_polarity_flip():
    src = _sample_storyboard("Temporarily stop taking your kidney medicine until you talk with your kidney doctor.")
    bad_bt = _sample_storyboard("Keep taking kidney medicine until you talk to your kidney doctor.")
    audit = verify_backtranslation_safety(src, bad_bt, locale="zh-Hans")
    assert audit.passed is False
    assert audit.polarity_invariance_ok is False
    assert audit.human_review_required is True
    assert any(v.code == "LIFE_THREATENING_POLARITY_FLIP" for v in audit.violations)


def test_catches_numeric_mismatch():
    src = _sample_storyboard("Temporarily stop taking your kidney medicine.", number_text="4 out of 100 people")
    bad_bt = _sample_storyboard("Temporarily stop taking your kidney medicine.", number_text="40 out of 100 people")
    audit = verify_backtranslation_safety(src, bad_bt, locale="es")
    assert audit.passed is False
    assert audit.numeric_parity_ok is False


def test_passes_safe_backtranslation():
    src = _sample_storyboard("Temporarily stop taking your kidney medicine until you speak with your doctor.")
    good_bt = _sample_storyboard("Temporarily stop taking your kidney medicine until you talk to your doctor.")
    audit = verify_backtranslation_safety(src, good_bt, locale="ms")
    assert audit.passed is True
    assert audit.numeric_parity_ok is True
    assert audit.polarity_invariance_ok is True
