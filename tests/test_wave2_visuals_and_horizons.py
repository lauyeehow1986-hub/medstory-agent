from mcp_server.schemas.clinical_ir import MechanismNode
from mcp_server.tools.clinical_math import project_time_horizons
from mcp_server.tools.mechanism_diagram import build_mechanism_diagram
from mcp_server.tools.pictograms import get_pictogram_catalog, get_pictogram_svg


def test_time_horizon_exponential_projection_and_extrapolation_flags():
    # Observed 21.2% control vs 16.3% treatment over 1.5 years (18 months)
    pts = project_time_horizons(
        control_risk_pct=21.2,
        treatment_risk_pct=16.3,
        observed_years=1.5,
        target_years=[1.0, 3.0, 5.0],
    )
    assert len(pts) == 3
    assert pts[0].label == "Year 1" and pts[0].is_extrapolated is False
    assert pts[1].label == "Year 3" and pts[1].is_extrapolated is True
    assert pts[2].label == "Year 5" and pts[2].is_extrapolated is True
    # Risk increases monotonically across longer horizons
    assert pts[0].control_risk_pct < pts[1].control_risk_pct < pts[2].control_risk_pct
    assert pts[0].treatment_risk_pct < pts[1].treatment_risk_pct < pts[2].treatment_risk_pct
    # Benefit persists at every horizon
    assert all(p.events_prevented_per_100 > 0 for p in pts)


def test_biological_mechanism_diagram_mermaid_and_accessible_svg():
    nodes = [
        MechanismNode(node_id="n1", title="Extra Fluid & Sugar", detail="Kidneys hold onto excess sugar and sodium.", stage_role="problem"),
        MechanismNode(node_id="n2", title="Daily SGLT2 Pill", detail="Gently blocks sugar reabsorption in the kidneys.", stage_role="intervention"),
        MechanismNode(node_id="n3", title="Lower Heart Strain", detail="Extra fluid leaves in urine, easing pressure on heart.", stage_role="body_response"),
        MechanismNode(node_id="n4", title="Fewer Hospital Stays", detail="About 5 fewer people in 100 have a major setback.", stage_role="patient_outcome"),
    ]
    spec = build_mechanism_diagram(
        title="How an SGLT2 Pill Helps a Weakened Heart",
        accessible_description="Four-step flow showing how blocking excess sugar and sodium reabsorption lowers fluid strain on the heart.",
        nodes=nodes,
    )
    assert "accTitle: How an SGLT2 Pill Helps a Weakened Heart" in spec.mermaid_code
    assert "accDescr:" in spec.mermaid_code
    assert 'role="img"' in spec.inline_svg
    assert "<title id=\"mech-svg-title\">" in spec.inline_svg
    assert "<desc id=\"mech-svg-desc\">" in spec.inline_svg


def test_standardized_clinical_pictogram_catalog():
    cat = get_pictogram_catalog()
    assert len(cat) >= 10
    for key in ("take_daily", "watch_dehydration", "do_not_stop_abruptly", "talk_to_doctor", "seek_urgent_care"):
        assert key in cat
        svg = get_pictogram_svg(key)
        assert svg.startswith("<svg") and 'aria-hidden="true"' in svg
    # Unknown key gracefully falls back to general_instruction
    assert get_pictogram_svg("nonexistent_id") == cat["general_instruction"]["svg"]
