import json
from pathlib import Path

from mcp_server.tools.eval_harness import run_clinical_safety_eval
from mcp_server.tools.qr_svg import encode_qr_matrix, generate_qr_svg


def test_qr_encoder_and_accessible_svg():
    url = "https://medstory.github.io/demos/sglt2-heart-failure/index.html"
    mat = encode_qr_matrix(url)
    assert len(mat) == len(mat[0])
    assert len(mat) in (21, 25, 29, 33, 37, 41, 45, 49, 53, 57)

    svg = generate_qr_svg(url, label="Clinic Story QR")
    assert 'class="clinic-qr-svg"' in svg
    assert 'role="img"' in svg
    assert "<title>Clinic Story QR</title>" in svg
    assert "<path d=" in svg


def test_10_case_clinical_safety_eval_harness(tmp_path: Path):
    summary = run_clinical_safety_eval(report_dir=str(tmp_path))
    assert summary["total_cases"] == 14
    assert summary["passed_cases"] == 14
    assert summary["all_passed"] is True
    assert (tmp_path / "report.json").exists()
    assert (tmp_path / "report.md").exists()
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["pass_rate_pct"] == 100.0
