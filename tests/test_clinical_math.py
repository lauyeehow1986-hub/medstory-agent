from mcp_server.schemas.clinical_ir import ClinicalMeasurement
from mcp_server.tools.clinical_math import (
    compute_clinical_risk_and_units,
    convert_clinical_measurement,
    convert_hr_or_to_absolute_risk,
)


def test_glucose_mgdl_to_mmol_and_back():
    res = convert_clinical_measurement(ClinicalMeasurement(analyte="glucose", value=126.0, unit="mg/dL"))
    assert res.si_value == 7.0
    assert res.si_unit == "mmol/L"
    assert res.display_si_first == "7.0 mmol/L (126 mg/dL)"

    rev = convert_clinical_measurement(ClinicalMeasurement(analyte="glucose", value=5.5, unit="mmol/L"))
    assert rev.conventional_value == 99.1


def test_lipids_and_triglycerides_never_collide():
    ldl = convert_clinical_measurement(ClinicalMeasurement(analyte="ldl", value=130.0, unit="mg/dL"))
    tg = convert_clinical_measurement(ClinicalMeasurement(analyte="triglycerides", value=150.0, unit="mg/dL"))
    assert ldl.si_value == 3.36
    assert tg.si_value == 1.69
    assert abs(tg.si_value - 3.88) > 2.0


def test_creatinine_and_hba1c():
    cr = convert_clinical_measurement(ClinicalMeasurement(analyte="creatinine_serum", value=1.0, unit="mg/dL"))
    assert cr.si_value == 88.4
    assert cr.si_unit == "µmol/L"

    a1c = convert_clinical_measurement(ClinicalMeasurement(analyte="hba1c", value=7.0, unit="%"))
    assert a1c.si_value == 53.0
    assert a1c.si_unit == "mmol/mol"
    assert a1c.eag_mg_dl == 154.0


def test_v02_expanded_analytes():
    bili = convert_clinical_measurement(ClinicalMeasurement(analyte="bilirubin", value=1.0, unit="mg/dL"))
    assert bili.si_value == 17.1
    assert bili.si_unit == "µmol/L"

    ua = convert_clinical_measurement(ClinicalMeasurement(analyte="uric_acid", value=6.0, unit="mg/dL"))
    assert ua.si_value == 356.9
    assert ua.si_unit == "µmol/L"

    ca = convert_clinical_measurement(ClinicalMeasurement(analyte="calcium", value=10.0, unit="mg/dL"))
    assert ca.si_value == 2.5
    assert ca.si_unit == "mmol/L"

    hb = convert_clinical_measurement(ClinicalMeasurement(analyte="hemoglobin", value=12.5, unit="g/dL"))
    assert hb.si_value == 125.0
    assert hb.si_unit == "g/L"

    bp = convert_clinical_measurement(ClinicalMeasurement(analyte="blood_pressure", value=130.0, unit="mmHg"))
    assert bp.display_si_first == "130 mmHg"


def test_cochrane_ch15_odds_ratio_to_absolute_risk():
    # Cochrane Handbook Section 15.4.4.3 worked example: OR = 0.73, ACR = 30% -> 62 fewer per 1,000
    res = convert_hr_or_to_absolute_risk(
        outcome_name="hospitalization",
        followup_window="1 year",
        baseline_risk_pct=30.0,
        effect_ratio=0.73,
        measure_type="odds_ratio",
    )
    assert res.effect_measure_source == "odds_ratio"
    assert res.icon_array_1000.events_prevented_per_denom == 62
    assert res.icon_array_100.control_events_per_denom == 30
    assert res.icon_array_100.treatment_events_per_denom == 24
    assert res.icon_array_100.events_prevented_per_denom == 6


def test_hazard_ratio_survival_conversion():
    # Bossuyt 2011 / MAGICapp: CER = 20%, HR = 0.75 -> EER = 1 - 0.80^0.75 = 15.41%
    res = convert_hr_or_to_absolute_risk(
        outcome_name="cardiovascular death",
        followup_window="3 years",
        baseline_risk_pct=20.0,
        effect_ratio=0.75,
        measure_type="hazard_ratio",
        ratio_ci_low=0.65,
        ratio_ci_high=0.86,
        adverse_excess_pct=2.0,
    )
    assert res.effect_measure_source == "hazard_ratio"
    assert res.treatment_risk_pct == 15.41
    assert res.absolute_risk_reduction_pct == 4.59
    assert res.icon_array_100.events_prevented_per_denom == 5
    assert res.icon_array_100.adverse_events_per_denom == 2


def test_risk_calculation_and_icon_arrays():
    r = compute_clinical_risk_and_units(
        outcome_name="major stroke",
        followup_window="5 years",
        control_events=100,
        control_n=1000,
        treatment_events=40,
        treatment_n=1000,
        measurements=[ClinicalMeasurement(analyte="glucose", value=126.0, unit="mg/dL", label="Fasting glucose")],
    )
    assert r.control_risk_pct == 10.0
    assert r.treatment_risk_pct == 4.0
    assert r.absolute_risk_reduction_pct == 6.0
    assert r.relative_risk_reduction_pct == 60.0
    assert r.nnt_or_nnh == 16.7
    assert r.icon_array_100.control_events_per_denom == 10
    assert r.icon_array_100.treatment_events_per_denom == 4
    assert r.icon_array_100.events_prevented_per_denom == 6
    assert r.measurements_converted[0].si_value == 7.0
