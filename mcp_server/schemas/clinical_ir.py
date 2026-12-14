from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

AnalyteType = Literal[
    "glucose",
    "cholesterol_total",
    "ldl",
    "hdl",
    "triglycerides",
    "creatinine_serum",
    "hba1c",
    "bilirubin",
    "uric_acid",
    "calcium",
    "hemoglobin",
    "blood_pressure",
    "temperature",
    "weight",
]

UnitType = Literal[
    "mg/dL",
    "mmol/L",
    "umol/L",
    "µmol/L",
    "%",
    "mmol/mol",
    "g/dL",
    "g/L",
    "mmHg",
    "F",
    "C",
    "lbs",
    "kg",
]

GradeCertainty = Literal["high", "moderate", "low", "very_low"]
EffectMeasureType = Literal["raw_counts", "hazard_ratio", "odds_ratio", "risk_ratio"]
ReviewStatusType = Literal[
    "ai_draft",
    "clinician_reviewed",
    "approved_for_patient_use",
    "clinician_verified",
]
EvidenceCompletenessType = Literal["full_text", "abstract_only", "local_pdf"]

StudyDesignType = Literal[
    "rct",
    "systematic_review_meta_analysis",
    "cohort_observational",
    "case_control",
    "cross_sectional",
    "preclinical_animal_or_cell",
    "case_report",
]


class RetractionInfo(BaseModel):
    status: Literal["clean", "corrected", "expression_of_concern", "retracted", "unknown"] = "unknown"
    sources_checked: list[str] = Field(default_factory=list)
    notices: list[str] = Field(default_factory=list)


class ClinicianSignOff(BaseModel):
    """Tamper-evident clinical governance attestation bound to deterministic content_sha256."""

    reviewer_name: str = Field(..., min_length=2)
    credentials: str = Field(..., min_length=2, description="e.g. 'MBBS, MRCP' or 'PharmD'")
    institution: str = ""
    reviewed_at_utc: str = Field(..., description="ISO-8601 UTC timestamp, e.g. 2026-12-15T01:00:00Z")
    approved_status: Literal["clinician_reviewed", "approved_for_patient_use"] = "clinician_reviewed"
    checklist_items: dict[str, bool] = Field(
        default_factory=lambda: {
            "absolute_risk_numbers_verified": True,
            "harms_and_exclusions_verified": True,
            "grade_certainty_verified": True,
            "backtranslation_safety_verified": True,
            "patient_actions_safe": True,
        }
    )
    content_sha256: str = Field(..., min_length=64, max_length=64)
    notes: str = ""


class FundingAndCOI(BaseModel):
    """Structured transparency disclosure extracted from PubMed <GrantList>/<CoiStatement> & Crossref funders."""
    funders: list[str] = Field(default_factory=list)
    industry_sponsored_flag: bool = False
    coi_statement: str = ""
    plain_funding_summary: str = Field(
        default="Funding source was not reported in the available public metadata."
    )


class CohortDemographics(BaseModel):
    """Structured 'Were People Like Me Included?' card to surface trial generalizability & exclusions."""
    age_summary: str = Field(..., description="e.g. 'Adults aged 40 to 80 (average age 66)'")
    sex_breakdown: str = Field(..., description="e.g. '77% male, 23% female'")
    region_and_ancestry: str = Field(..., description="e.g. '20 countries; 23% Asian, 70% White, 5% Black'")
    asian_representation_note: str = Field(
        default="",
        description="Plain note on whether Asian/local populations were meaningfully represented",
    )
    top_exclusions: list[str] = Field(
        default_factory=list,
        description="Key groups left out of the study (e.g. pregnancy, severe kidney disease, age <18)",
    )


class ContinuousOutcomeMetric(BaseModel):
    """Before-vs.-After Continuous Outcome & Minimal Clinically Important Difference (MCID) Gauge."""
    metric_name: str = Field(..., description="e.g. '3-Month Average Blood Sugar (HbA1c)' or 'Systolic Blood Pressure'")
    unit: str = Field(..., description="e.g. '%', 'mmol/mol', 'mmHg', 'points (0-10 pain scale)'")
    secondary_unit_note: str = Field(default="", description="Optional SI/conventional dual-unit note")
    baseline_value: float
    control_end_value: float
    treatment_end_value: float
    mean_difference: float = Field(..., description="Treatment end minus control end")
    direction_good: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
    mcid_threshold: float = Field(..., gt=0, description="Smallest change patients or guidelines notice as meaningful")
    mcid_source_note: str = Field(default="", description="e.g. 'NICE guideline: 0.5% (5 mmol/mol) HbA1c'")
    exceeds_mcid: bool
    scale_min: float
    scale_max: float
    plain_interpretation: str


class ClinicalMeasurement(BaseModel):
    analyte: AnalyteType
    value: float
    unit: UnitType
    label: str = Field(default="", description="Patient-facing label, e.g. 'Fasting blood sugar threshold'")


class ConvertedMeasurement(BaseModel):
    analyte: AnalyteType
    label: str
    source_value: float
    source_unit: str
    si_value: float
    si_unit: str
    conventional_value: float
    conventional_unit: str
    display_si_first: str = Field(..., description="SI primary, e.g. '7.0 mmol/L (126 mg/dL)'")
    display_us_first: str = Field(..., description="Conventional primary, e.g. '126 mg/dL (7.0 mmol/L)'")
    eag_mg_dl: float | None = Field(default=None, description="Estimated Average Glucose in mg/dL for HbA1c")
    eag_mmol_l: float | None = Field(default=None, description="Estimated Average Glucose in mmol/L for HbA1c")
    formula_note: str


class IconArrayComparison(BaseModel):
    denominator: Literal[100, 1000] = 100
    control_events_per_denom: int = Field(..., ge=0)
    treatment_events_per_denom: int = Field(..., ge=0)
    events_prevented_per_denom: int = Field(..., description="Positive = benefit; negative = net harm")
    no_event_either_way: int = Field(..., ge=0)
    adverse_events_per_denom: int = Field(default=0, ge=0)
    natural_frequency_control: str
    natural_frequency_treatment: str
    plain_delta_sentence: str


class TimeHorizonPoint(BaseModel):
    label: str = Field(..., description="e.g. 'Year 1', 'Year 3', 'Year 5'")
    years: float = Field(..., gt=0)
    control_risk_pct: float = Field(..., ge=0, le=100)
    treatment_risk_pct: float = Field(..., ge=0, le=100)
    control_per_100: int = Field(..., ge=0, le=100)
    treatment_per_100: int = Field(..., ge=0, le=100)
    events_prevented_per_100: int
    is_extrapolated: bool = Field(
        default=False,
        description="True when projected beyond the study's actual follow-up window (clearly disclosed to patients)",
    )


class SecondaryOutcomeArray(BaseModel):
    outcome_id: str
    label: str = Field(..., description="e.g. 'Daily Fatigue / Energy' or 'Mild Dehydration Side Effect'")
    domain: Literal["clinical_event", "quality_of_life", "side_effect"] = "quality_of_life"
    direction_good: Literal["lower_is_better", "higher_is_better"] = "lower_is_better"
    control_per_100: int = Field(..., ge=0, le=100)
    treatment_per_100: int = Field(..., ge=0, le=100)
    time_frame: str
    plain_summary: str


class MechanismNode(BaseModel):
    node_id: str
    title: str = Field(..., max_length=42, description="Short everyday title, max 42 chars")
    detail: str = Field(..., max_length=110, description="Plain-language step explanation")
    stage_role: Literal["problem", "intervention", "body_response", "patient_outcome"] = "body_response"


class MechanismDiagramSpec(BaseModel):
    """Capped at 3-5 everyday steps (Mayer Coherence/Segmenting + W3C COGA cognitive load)."""
    title: str
    accessible_description: str
    nodes: list[MechanismNode] = Field(..., min_length=3, max_length=5)
    mermaid_code: str = ""
    inline_svg: str = ""


class HigherLevelEvidenceItem(BaseModel):
    source: Literal["Cochrane Database Syst Rev", "PubMed Systematic Review", "OpenAlex Review"]
    pmid: str | None = None
    doi: str | None = None
    title: str
    year: int | None = None
    url: str
    plain_context_note: str = ""


class RiskCalculationResult(BaseModel):
    outcome_name: str
    followup_window: str
    effect_measure_source: EffectMeasureType = "raw_counts"
    source_effect_ratio: float | None = Field(default=None, description="Input HR, OR, or RR if ratio-derived")
    ratio_ci_low: float | None = None
    ratio_ci_high: float | None = None
    control_events: int = Field(..., ge=0)
    control_n: int = Field(..., gt=0)
    treatment_events: int = Field(..., ge=0)
    treatment_n: int = Field(..., gt=0)
    control_risk_pct: float
    treatment_risk_pct: float
    absolute_risk_reduction_pct: float = Field(
        ..., description="Control risk minus treatment risk in percentage points (positive = benefit)"
    )
    relative_risk_reduction_pct: float | None
    nnt_or_nnh: float | None = Field(
        default=None, description="Number Needed to Treat (positive) or Harm (negative)"
    )
    formula_provenance: str = "Direct 2x2 arm counts"
    icon_array_100: IconArrayComparison
    icon_array_1000: IconArrayComparison
    time_horizons: list[TimeHorizonPoint] = Field(default_factory=list)
    measurements_converted: list[ConvertedMeasurement] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_counts(self) -> RiskCalculationResult:
        if self.control_events > self.control_n:
            raise ValueError("control_events cannot exceed control_n")
        if self.treatment_events > self.treatment_n:
            raise ValueError("treatment_events cannot exceed treatment_n")
        return self


class ClinicalStoryIR(BaseModel):
    """Typed Intermediate Representation consumed by Gemini Mini / Neon and the Fat-MCP compiler."""

    source_url: str
    pmid: str | None = None
    pmcid: str | None = None
    doi: str | None = None
    nct_id: str | None = None
    title: str
    journal: str = ""
    publication_year: int | None = None
    study_design: StudyDesignType
    evidence_completeness: EvidenceCompletenessType = "full_text"
    sample_size_total: int = Field(..., ge=0)
    followup_window: str
    population_summary: str
    cohort_demographics: CohortDemographics | None = None
    intervention_summary: str
    comparator_summary: str
    primary_outcome: RiskCalculationResult
    continuous_outcomes: list[ContinuousOutcomeMetric] = Field(default_factory=list)
    secondary_outcomes: list[SecondaryOutcomeArray] = Field(default_factory=list)
    mechanism_diagram: MechanismDiagramSpec | None = None
    higher_level_evidence: list[HigherLevelEvidenceItem] = Field(default_factory=list)
    funding_and_coi: FundingAndCOI | None = None
    key_harms: list[str] = Field(default_factory=list)
    grade_certainty: GradeCertainty
    grade_plain_reason: str
    retraction: RetractionInfo = Field(default_factory=RetractionInfo)
    review_status: ReviewStatusType = "ai_draft"
    clinician_signoff: ClinicianSignOff | None = None
    news_hype_delta: str | None = Field(
        default=None,
        description="Plain-language correction when a news headline exaggerates the underlying paper",
    )
    medical_disclaimer: str = (
        "This story explains one medical study in plain language. "
        "It is not personal medical advice. Always talk with your doctor or pharmacist "
        "before starting, stopping, or changing any medicine."
    )
