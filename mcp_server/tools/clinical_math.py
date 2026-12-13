from __future__ import annotations

from typing import Literal

from mcp_server.schemas.clinical_ir import (
    AnalyteType,
    ClinicalMeasurement,
    ContinuousOutcomeMetric,
    ConvertedMeasurement,
    IconArrayComparison,
    RiskCalculationResult,
    TimeHorizonPoint,
)

# Exact molecular-weight / AMA Manual of Style SI conversion factors:
#   Glucose (C6H12O6, MW 180.18 g/mol): mmol/L = mg/dL / 18.018
#   Cholesterol total / LDL / HDL (C27H46O, MW 386.65 g/mol): mmol/L = mg/dL / 38.67
#   Triglycerides (triolein, MW 885.7 g/mol): mmol/L = mg/dL / 88.57  (NEVER 38.67!)
#   Serum Creatinine (MW 113.12 g/mol): µmol/L = mg/dL * 88.4
#   Total/Direct Bilirubin (MW 584.66 g/mol): µmol/L = mg/dL * 17.104
#   Uric Acid / Urate (C5H4N4O3, MW 168.11 g/mol): µmol/L = mg/dL * 59.48
#   Total Calcium (MW 40.08 g/mol): mmol/L = mg/dL * 0.2495
#   Hemoglobin: g/L = g/dL * 10
#   HbA1c (NGSP % <-> IFCC mmol/mol): IFCC = (10.93 * NGSP) - 23.50; NGSP = (0.09148 * IFCC) + 2.152
#   HbA1c eAG: eAG(mg/dL) = (28.7 * NGSP) - 46.7

GLUCOSE_FACTOR = 18.018
CHOLESTEROL_FACTOR = 38.67
TRIGLYCERIDE_FACTOR = 88.57
CREATININE_UMOL_FACTOR = 88.4
BILIRUBIN_UMOL_FACTOR = 17.104
URIC_ACID_UMOL_FACTOR = 59.48
CALCIUM_MMOL_FACTOR = 0.2495
HEMOGLOBIN_GL_FACTOR = 10.0
LBS_TO_KG_FACTOR = 0.45359237


def convert_clinical_measurement(measurement: ClinicalMeasurement) -> ConvertedMeasurement:
    """Deterministically converts clinical lab or biometric values between conventional (US) and SI units."""
    analyte: AnalyteType = measurement.analyte
    val = measurement.value
    unit = measurement.unit
    label = measurement.label or analyte.replace("_", " ").title()

    if analyte == "glucose":
        if unit == "mg/dL":
            conv_val = round(val, 1)
            si_val = round(val / GLUCOSE_FACTOR, 1)
        elif unit == "mmol/L":
            si_val = round(val, 1)
            conv_val = round(val * GLUCOSE_FACTOR, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for glucose; expected 'mg/dL' or 'mmol/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="mmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.1f} mmol/L ({conv_val:.0f} mg/dL)",
            display_us_first=f"{conv_val:.0f} mg/dL ({si_val:.1f} mmol/L)",
            formula_note="Glucose MW 180.18 g/mol: mmol/L = mg/dL / 18.018",
        )

    if analyte in ("cholesterol_total", "ldl", "hdl"):
        if unit == "mg/dL":
            conv_val = round(val, 1)
            si_val = round(val / CHOLESTEROL_FACTOR, 2)
        elif unit == "mmol/L":
            si_val = round(val, 2)
            conv_val = round(val * CHOLESTEROL_FACTOR, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for {analyte}; expected 'mg/dL' or 'mmol/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="mmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.2f} mmol/L ({conv_val:.0f} mg/dL)",
            display_us_first=f"{conv_val:.0f} mg/dL ({si_val:.2f} mmol/L)",
            formula_note="Cholesterol MW 386.65 g/mol: mmol/L = mg/dL / 38.67",
        )

    if analyte == "triglycerides":
        if unit == "mg/dL":
            conv_val = round(val, 1)
            si_val = round(val / TRIGLYCERIDE_FACTOR, 2)
        elif unit == "mmol/L":
            si_val = round(val, 2)
            conv_val = round(val * TRIGLYCERIDE_FACTOR, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for triglycerides; expected 'mg/dL' or 'mmol/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="mmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.2f} mmol/L ({conv_val:.0f} mg/dL)",
            display_us_first=f"{conv_val:.0f} mg/dL ({si_val:.2f} mmol/L)",
            formula_note="Triglycerides (triolein MW 885.7 g/mol): mmol/L = mg/dL / 88.57",
        )

    if analyte == "creatinine_serum":
        if unit == "mg/dL":
            conv_val = round(val, 2)
            si_val = round(val * CREATININE_UMOL_FACTOR, 1)
        elif unit in ("umol/L", "µmol/L"):
            si_val = round(val, 1)
            conv_val = round(val / CREATININE_UMOL_FACTOR, 2)
        elif unit == "mmol/L":
            si_val = round(val * 1000.0, 1)
            conv_val = round(si_val / CREATININE_UMOL_FACTOR, 2)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for creatinine_serum")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="µmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.1f} µmol/L ({conv_val:.2f} mg/dL)",
            display_us_first=f"{conv_val:.2f} mg/dL ({si_val:.1f} µmol/L)",
            formula_note="Serum creatinine MW 113.12 g/mol (AMA 11th ed.): µmol/L = mg/dL * 88.4",
        )

    if analyte == "bilirubin":
        if unit == "mg/dL":
            conv_val = round(val, 2)
            si_val = round(val * BILIRUBIN_UMOL_FACTOR, 1)
        elif unit in ("umol/L", "µmol/L"):
            si_val = round(val, 1)
            conv_val = round(val / BILIRUBIN_UMOL_FACTOR, 2)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for bilirubin; expected 'mg/dL' or 'µmol/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="µmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.1f} µmol/L ({conv_val:.2f} mg/dL)",
            display_us_first=f"{conv_val:.2f} mg/dL ({si_val:.1f} µmol/L)",
            formula_note="Bilirubin MW 584.66 g/mol: µmol/L = mg/dL * 17.104",
        )

    if analyte == "uric_acid":
        if unit == "mg/dL":
            conv_val = round(val, 2)
            si_val = round(val * URIC_ACID_UMOL_FACTOR, 1)
        elif unit in ("umol/L", "µmol/L"):
            si_val = round(val, 1)
            conv_val = round(val / URIC_ACID_UMOL_FACTOR, 2)
        elif unit == "mmol/L":
            si_val = round(val * 1000.0, 1)
            conv_val = round(si_val / URIC_ACID_UMOL_FACTOR, 2)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for uric_acid")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="µmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.0f} µmol/L ({conv_val:.1f} mg/dL)",
            display_us_first=f"{conv_val:.1f} mg/dL ({si_val:.0f} µmol/L)",
            formula_note="Uric acid MW 168.11 g/mol: µmol/L = mg/dL * 59.48",
        )

    if analyte == "calcium":
        if unit == "mg/dL":
            conv_val = round(val, 2)
            si_val = round(val * CALCIUM_MMOL_FACTOR, 2)
        elif unit == "mmol/L":
            si_val = round(val, 2)
            conv_val = round(val / CALCIUM_MMOL_FACTOR, 2)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for calcium; expected 'mg/dL' or 'mmol/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="mmol/L",
            conventional_value=conv_val,
            conventional_unit="mg/dL",
            display_si_first=f"{si_val:.2f} mmol/L ({conv_val:.1f} mg/dL)",
            display_us_first=f"{conv_val:.1f} mg/dL ({si_val:.2f} mmol/L)",
            formula_note="Total calcium MW 40.08 g/mol: mmol/L = mg/dL * 0.2495",
        )

    if analyte == "hemoglobin":
        if unit == "g/dL":
            conv_val = round(val, 1)
            si_val = round(val * HEMOGLOBIN_GL_FACTOR, 0)
        elif unit == "g/L":
            si_val = round(val, 0)
            conv_val = round(val / HEMOGLOBIN_GL_FACTOR, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for hemoglobin; expected 'g/dL' or 'g/L'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="g/L",
            conventional_value=conv_val,
            conventional_unit="g/dL",
            display_si_first=f"{si_val:.0f} g/L ({conv_val:.1f} g/dL)",
            display_us_first=f"{conv_val:.1f} g/dL ({si_val:.0f} g/L)",
            formula_note="Hemoglobin: g/L = g/dL * 10",
        )

    if analyte == "blood_pressure":
        if unit != "mmHg":
            raise ValueError(f"Unsupported unit '{unit}' for blood_pressure; expected 'mmHg'")
        rounded = round(val, 0)
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit="mmHg",
            si_value=rounded,
            si_unit="mmHg",
            conventional_value=rounded,
            conventional_unit="mmHg",
            display_si_first=f"{rounded:.0f} mmHg",
            display_us_first=f"{rounded:.0f} mmHg",
            formula_note="Blood pressure uses mmHg internationally",
        )

    if analyte == "hba1c":
        if unit == "%":
            ngsp_pct = round(val, 1)
            ifcc_mmol_mol = round((10.93 * val) - 23.50, 1)
        elif unit == "mmol/mol":
            ifcc_mmol_mol = round(val, 1)
            ngsp_pct = round((0.09148 * val) + 2.152, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for hba1c; expected '%' or 'mmol/mol'")
        eag_mg_dl = round((28.7 * ngsp_pct) - 46.7, 0)
        eag_mmol_l = round(eag_mg_dl / GLUCOSE_FACTOR, 1)
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=ifcc_mmol_mol,
            si_unit="mmol/mol",
            conventional_value=ngsp_pct,
            conventional_unit="%",
            display_si_first=f"{ifcc_mmol_mol:.0f} mmol/mol ({ngsp_pct:.1f}%)",
            display_us_first=f"{ngsp_pct:.1f}% ({ifcc_mmol_mol:.0f} mmol/mol)",
            eag_mg_dl=eag_mg_dl,
            eag_mmol_l=eag_mmol_l,
            formula_note="NGSP/IFCC master equation: IFCC = (10.93 * NGSP) - 23.50; eAG(mg/dL) = 28.7 * NGSP - 46.7",
        )

    if analyte == "temperature":
        if unit == "F":
            conv_val = round(val, 1)
            si_val = round((val - 32.0) * 5.0 / 9.0, 1)
        elif unit == "C":
            si_val = round(val, 1)
            conv_val = round((val * 9.0 / 5.0) + 32.0, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for temperature; expected 'F' or 'C'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="°C",
            conventional_value=conv_val,
            conventional_unit="°F",
            display_si_first=f"{si_val:.1f} °C ({conv_val:.1f} °F)",
            display_us_first=f"{conv_val:.1f} °F ({si_val:.1f} °C)",
            formula_note="C = (F - 32) * 5 / 9",
        )

    if analyte == "weight":
        if unit == "lbs":
            conv_val = round(val, 1)
            si_val = round(val * LBS_TO_KG_FACTOR, 1)
        elif unit == "kg":
            si_val = round(val, 1)
            conv_val = round(val / LBS_TO_KG_FACTOR, 1)
        else:
            raise ValueError(f"Unsupported unit '{unit}' for weight; expected 'lbs' or 'kg'")
        return ConvertedMeasurement(
            analyte=analyte,
            label=label,
            source_value=val,
            source_unit=unit,
            si_value=si_val,
            si_unit="kg",
            conventional_value=conv_val,
            conventional_unit="lbs",
            display_si_first=f"{si_val:.1f} kg ({conv_val:.1f} lbs)",
            display_us_first=f"{conv_val:.1f} lbs ({si_val:.1f} kg)",
            formula_note="kg = lbs * 0.45359237",
        )

    raise ValueError(f"Unknown analyte: {analyte}")


def _build_icon_array(
    control_risk: float,
    treatment_risk: float,
    adverse_risk: float,
    denom: Literal[100, 1000],
    outcome_name: str,
    followup_window: str,
) -> IconArrayComparison:
    ctrl_per = round(control_risk * denom)
    tx_per = round(treatment_risk * denom)
    adv_per = round(adverse_risk * denom)
    prevented = ctrl_per - tx_per
    no_event = max(0, denom - max(ctrl_per, tx_per))

    if prevented > 0:
        delta_sentence = (
            f"Over {followup_window}, acting prevents {prevented} {outcome_name} "
            f"out of every {denom} people ({tx_per} in {denom} instead of {ctrl_per} in {denom})."
        )
    elif prevented < 0:
        delta_sentence = (
            f"Over {followup_window}, the intervention was linked to {abs(prevented)} more {outcome_name} "
            f"per {denom} people ({tx_per} in {denom} versus {ctrl_per} in {denom})."
        )
    else:
        delta_sentence = (
            f"Over {followup_window}, rates were virtually identical ({tx_per} in {denom} vs {ctrl_per} in {denom})."
        )

    return IconArrayComparison(
        denominator=denom,
        control_events_per_denom=ctrl_per,
        treatment_events_per_denom=tx_per,
        events_prevented_per_denom=prevented,
        no_event_either_way=no_event,
        adverse_events_per_denom=adv_per,
        natural_frequency_control=f"{ctrl_per} out of {denom} people",
        natural_frequency_treatment=f"{tx_per} out of {denom} people",
        plain_delta_sentence=delta_sentence,
    )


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
    """Computes deterministic ARR, RRR, NNT/NNH, 100- & 1000-person natural frequency arrays, and unit conversions."""
    if control_n <= 0 or treatment_n <= 0:
        raise ValueError("Sample sizes control_n and treatment_n must be > 0")
    if control_events < 0 or treatment_events < 0:
        raise ValueError("Event counts cannot be negative")
    if control_events > control_n or treatment_events > treatment_n:
        raise ValueError("Event counts cannot exceed sample sizes")

    ctrl_risk = control_events / control_n
    tx_risk = treatment_events / treatment_n
    arr = ctrl_risk - tx_risk
    rrr = (arr / ctrl_risk) if ctrl_risk > 0 else None
    nnt_or_nnh = round(1.0 / arr, 1) if abs(arr) >= 1e-9 else None

    adv_excess = max(0.0, (adverse_events_tx / treatment_n) - (adverse_events_ctrl / control_n))
    converted = [convert_clinical_measurement(m) for m in (measurements or [])]

    return RiskCalculationResult(
        outcome_name=outcome_name,
        followup_window=followup_window,
        effect_measure_source="raw_counts",
        control_events=control_events,
        control_n=control_n,
        treatment_events=treatment_events,
        treatment_n=treatment_n,
        control_risk_pct=round(ctrl_risk * 100.0, 2),
        treatment_risk_pct=round(tx_risk * 100.0, 2),
        absolute_risk_reduction_pct=round(arr * 100.0, 2),
        relative_risk_reduction_pct=round(rrr * 100.0, 2) if rrr is not None else None,
        nnt_or_nnh=nnt_or_nnh,
        formula_provenance="Direct 2x2 trial counts (ARR = CER - EER)",
        icon_array_100=_build_icon_array(ctrl_risk, tx_risk, adv_excess, 100, outcome_name, followup_window),
        icon_array_1000=_build_icon_array(ctrl_risk, tx_risk, adv_excess, 1000, outcome_name, followup_window),
        measurements_converted=converted,
    )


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
    """
    Converts a reported Hazard Ratio (HR), Odds Ratio (OR), or Risk Ratio (RR) plus an assumed
    baseline comparator risk (%) into exact 100-person and 1,000-person absolute icon arrays:
      - Odds Ratio (Cochrane Handbook Section 15.4.4.3 / Laupacis 1988):
          EER = (OR * CER) / (1 - CER + OR * CER)
      - Hazard Ratio (Bossuyt 2011 / MAGICapp proportional hazards event rate):
          EER = 1 - (1 - CER) ** HR
      - Risk Ratio (Cochrane Handbook Section 15.4.4.2):
          EER = min(1.0, CER * RR)
    """
    if not (0.0 < baseline_risk_pct < 100.0):
        raise ValueError("baseline_risk_pct must be strictly between 0 and 100")
    if effect_ratio <= 0.0:
        raise ValueError("effect_ratio (HR, OR, or RR) must be > 0")

    cer = baseline_risk_pct / 100.0
    if measure_type == "odds_ratio":
        eer = (effect_ratio * cer) / (1.0 - cer + (effect_ratio * cer))
        provenance = "Cochrane Handbook Ch. 15.4.4.3 Odds Ratio conversion: EER = (OR * CER) / (1 - CER + OR * CER)"
    elif measure_type == "hazard_ratio":
        eer = 1.0 - ((1.0 - cer) ** effect_ratio)
        provenance = "Proportional Hazards event conversion (Bossuyt 2011 / MAGICapp): EER = 1 - (1 - CER)^HR"
    elif measure_type == "risk_ratio":
        eer = min(1.0, max(0.0, cer * effect_ratio))
        provenance = "Cochrane Handbook Ch. 15.4.4.2 Risk Ratio conversion: EER = CER * RR"
    else:
        raise ValueError(f"Unsupported measure_type: {measure_type}")

    arr = cer - eer
    rrr = (arr / cer) if cer > 0 else None
    nnt_or_nnh = round(1.0 / arr, 1) if abs(arr) >= 1e-9 else None
    adv_excess = max(0.0, min(1.0, adverse_excess_pct / 100.0))

    ctrl_events_1000 = round(cer * 1000)
    tx_events_1000 = round(eer * 1000)
    converted = [convert_clinical_measurement(m) for m in (measurements or [])]

    return RiskCalculationResult(
        outcome_name=outcome_name,
        followup_window=followup_window,
        effect_measure_source=measure_type,
        source_effect_ratio=round(effect_ratio, 4),
        ratio_ci_low=ratio_ci_low,
        ratio_ci_high=ratio_ci_high,
        control_events=ctrl_events_1000,
        control_n=1000,
        treatment_events=tx_events_1000,
        treatment_n=1000,
        control_risk_pct=round(cer * 100.0, 2),
        treatment_risk_pct=round(eer * 100.0, 2),
        absolute_risk_reduction_pct=round(arr * 100.0, 2),
        relative_risk_reduction_pct=round(rrr * 100.0, 2) if rrr is not None else None,
        nnt_or_nnh=nnt_or_nnh,
        formula_provenance=provenance,
        icon_array_100=_build_icon_array(cer, eer, adv_excess, 100, outcome_name, followup_window),
        icon_array_1000=_build_icon_array(cer, eer, adv_excess, 1000, outcome_name, followup_window),
        measurements_converted=converted,
    )


def project_time_horizons(
    control_risk_pct: float,
    treatment_risk_pct: float,
    observed_years: float,
    target_years: list[float] | None = None,
) -> list[TimeHorizonPoint]:
    """
    Projects observed cumulative risks across standardized time horizons (e.g. Year 1, Year 3, Year 5)
    under constant exponential hazard:
      R(t) = 1 - (1 - R_obs) ** (t / t_obs)
    Explicitly marks horizons beyond observed_years with is_extrapolated=True for IPDAS 5.0 transparency.
    """
    if observed_years <= 0:
        raise ValueError("observed_years must be > 0")
    if not (0.0 < control_risk_pct < 100.0) or not (0.0 <= treatment_risk_pct < 100.0):
        raise ValueError("Risks must satisfy 0 < control_risk_pct < 100 and 0 <= treatment_risk_pct < 100")

    horizons = target_years or [1.0, 3.0, 5.0]
    r_ctrl = control_risk_pct / 100.0
    r_tx = treatment_risk_pct / 100.0

    points: list[TimeHorizonPoint] = []
    for yrs in horizons:
        if yrs <= 0:
            continue
        ratio = yrs / observed_years
        c_proj = 1.0 - ((1.0 - r_ctrl) ** ratio)
        t_proj = 1.0 - ((1.0 - r_tx) ** ratio)
        c_100 = round(c_proj * 100.0)
        t_100 = round(t_proj * 100.0)
        lbl = f"Year {int(yrs)}" if float(yrs).is_integer() else f"{yrs:.1f} Years"
        points.append(
            TimeHorizonPoint(
                label=lbl,
                years=float(yrs),
                control_risk_pct=round(c_proj * 100.0, 2),
                treatment_risk_pct=round(t_proj * 100.0, 2),
                control_per_100=c_100,
                treatment_per_100=t_100,
                events_prevented_per_100=c_100 - t_100,
                is_extrapolated=(yrs > observed_years + 1e-6),
            )
        )
    return points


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
    """
    Deterministically computes the treatment-vs.-control mean difference for continuous clinical outcomes
    (e.g., HbA1c, systolic blood pressure, 0-10 pain score, weight) and checks whether the change exceeds
    the Minimal Clinically Important Difference (MCID) — preventing statistically significant but tiny
    differences from being overstated to patients.
    """
    if mcid_threshold <= 0:
        raise ValueError("mcid_threshold must be > 0")

    diff = round(treatment_end_value - control_end_value, 2)
    beneficial_magnitude = (-diff) if direction_good == "lower_is_better" else diff
    exceeds = beneficial_magnitude >= mcid_threshold

    vals = [baseline_value, control_end_value, treatment_end_value]
    span = max(mcid_threshold * 2.0, (max(vals) - min(vals)) * 1.5, 1.0)
    s_min = scale_min if scale_min is not None else round(min(vals) - span * 0.25, 2)
    s_max = scale_max if scale_max is not None else round(max(vals) + span * 0.25, 2)
    if s_max <= s_min:
        s_max = s_min + 1.0

    change_verb = "dropped by" if diff < 0 else "rose by"
    if beneficial_magnitude <= 0:
        interp = (
            f"{metric_name} did not improve compared with standard care "
            f"({treatment_end_value:g} vs {control_end_value:g} {unit})."
        )
    elif exceeds:
        interp = (
            f"Compared with standard care, {metric_name} {change_verb} {abs(diff):g} {unit} "
            f"(to {treatment_end_value:g} vs {control_end_value:g} {unit}), which meets or exceeds the "
            f"clinically meaningful threshold of {mcid_threshold:g} {unit}."
        )
    else:
        interp = (
            f"Compared with standard care, {metric_name} {change_verb} {abs(diff):g} {unit} "
            f"(to {treatment_end_value:g} vs {control_end_value:g} {unit}). That is smaller than the "
            f"{mcid_threshold:g} {unit} change usually considered noticeable in daily life."
        )

    return ContinuousOutcomeMetric(
        metric_name=metric_name,
        unit=unit,
        secondary_unit_note=secondary_unit_note,
        baseline_value=baseline_value,
        control_end_value=control_end_value,
        treatment_end_value=treatment_end_value,
        mean_difference=diff,
        direction_good=direction_good,
        mcid_threshold=mcid_threshold,
        mcid_source_note=mcid_source_note,
        exceeds_mcid=exceeds,
        scale_min=s_min,
        scale_max=s_max,
        plain_interpretation=interp,
    )
