from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ActKey = Literal[
    "what_happens_in_body",
    "people_like_me",
    "act_vs_wait_100_people",
    "harms_and_certainty",
    "today_actions_and_doctor_questions",
]

ActionPolarity = Literal["STOP_OR_AVOID", "CONTINUE_OR_START", "SEEK_URGENT_CARE", "DISCUSS_WITH_DOCTOR"]
BeatVisualKind = Literal[
    "mechanism_step",
    "cohort_spotlight",
    "icon_array_compare",
    "harms_grade_meter",
    "action_panel",
]


class PanelBeat(BaseModel):
    beat_id: str
    visual_kind: BeatVisualKind
    spatial_label: str = Field(..., description="Short on-canvas label (<=5 words / <=14 CJK chars) anchored to visual")
    spoken_line: str = Field(..., description="Calm spoken clause synced to this visual state (EN/AR <=20 CPS, ZH <=9 CPS)")
    highlight_index: int = Field(default=0, ge=0)
    usp_pictogram_id: str | None = None


class TeachBackCard(BaseModel):
    prompt: str = Field(..., description="Non-graded AHRQ Chunk-and-Check question (never yes/no 'Do you understand?')")
    options: list[str] = Field(..., min_length=2, max_length=4)
    correct_index: int = Field(..., ge=0)
    reinforcement_text: str


class PatientActionItem(BaseModel):
    action_id: str
    polarity: ActionPolarity
    plain_text: str
    easy_read_text: str
    usp_pictogram_id: str = Field(
        default="general_instruction",
        description="Maps to standardized USP clinical pictogram visual category",
    )


class DualTrackAct(BaseModel):
    act_key: ActKey
    heading_plain: str
    heading_easy_read: str
    plain_paragraphs: list[str] = Field(..., min_length=1)
    easy_read_bullets: list[str] = Field(..., min_length=1)
    visual_type: Literal["mechanism_diagram", "cohort_card", "icon_array_100", "harms_grade_meter", "action_checklist"]
    visual_alt_short: str
    visual_long_description: str
    usp_pictogram_id: str | None = None
    beats: list[PanelBeat] = Field(default_factory=list)
    teach_back: TeachBackCard | None = None


class PatientStoryboardJSON(BaseModel):
    story_id: str
    locale: str = Field(default="en", description="BCP 47 language tag, e.g. 'en', 'zh-Hans', 'ms', 'ta', 'ar'")
    direction: Literal["ltr", "rtl"] = "ltr"
    preferred_unit_system: Literal["si", "us"] = "si"
    title_plain: str
    title_easy_read: str
    key_takeaways: list[str] = Field(..., min_length=2, max_length=3)
    acts: list[DualTrackAct] = Field(..., min_length=5, max_length=5)
    patient_actions: list[PatientActionItem] = Field(..., min_length=1)
    doctor_questions: list[str] = Field(..., min_length=3, max_length=5)
    glossary: dict[str, str] = Field(default_factory=dict)
    localized_ir: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional locale-translated clinical IR fields (title, study_design_label, followup_window, news_hype_delta, outcome_labels, horizon_labels, cohort_demographics, funding_and_coi, higher_level_evidence, mechanism_diagram, medical_disclaimer, grade_label, review_status_label).",
    )


class BackTranslationViolation(BaseModel):
    code: str
    severity: Literal["critical", "warning"]
    field_path: str
    message: str
    source_excerpt: str = ""
    backtranslated_excerpt: str = ""


class BackTranslationAudit(BaseModel):
    locale: str
    passed: bool
    human_review_required: bool
    numeric_parity_ok: bool
    polarity_invariance_ok: bool
    violations: list[BackTranslationViolation] = Field(default_factory=list)


class LocalizedStoryboardBundle(BaseModel):
    locale: str
    direction: Literal["ltr", "rtl"]
    preferred_unit_system: Literal["si", "us"]
    storyboard: PatientStoryboardJSON
    audit: BackTranslationAudit
