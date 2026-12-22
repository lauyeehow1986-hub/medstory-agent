import asyncio
import json
from pathlib import Path

from mcp_server.tools.preflight import run_preflight_check

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_mcp_registry_server_json_and_readme_marker():
    srv = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
    assert srv["$schema"].endswith("server.schema.json")
    assert len(srv["description"]) <= 100, "Official MCP Registry rejects descriptions > 100 chars"
    assert srv["packages"][0]["registryType"] == "pypi"
    assert srv["packages"][0]["transport"]["type"] == "stdio"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert f"mcp-name: {srv['name']}" in readme


def test_fastmcp_and_multi_agent_configs_valid_json():
    for rel in (
        "fastmcp.json",
        ".agents/mcp.json",
        ".gemini/settings.json",
        ".mcp.json",
        ".cursor/mcp.json",
        ".vscode/mcp.json",
    ):
        data = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
        assert isinstance(data, dict) and len(data) > 0


def test_offline_preflight_readiness_passes():
    report = asyncio.run(run_preflight_check(check_live_network=False, run_eval=True))
    assert report["ready_for_real_world_test"] is True
    assert report["clinical_safety_eval"]["passed_cases"] == 20
    assert all(report["manifests_and_assets"].values())


def test_release_metadata_versions_and_roadmap_consistent():
    srv = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pkg = json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8"))

    assert "your-org" not in json.dumps(srv)
    assert "your-org" not in readme
    assert srv["version"] == srv["packages"][0]["version"] == pkg["version"] == "0.8.0"
    assert 'version = "0.8.0"' in pyproject
    assert "https://raw.githubusercontent.com/lauyeehow1986-hub/medstory-agent/main/docs/assets/preview-storyboard.png" in readme
    assert "https://raw.githubusercontent.com/lauyeehow1986-hub/medstory-agent/main/docs/assets/preview-handout.png" in readme
    assert "](docs/" not in readme
    assert "](LICENSE)" not in readme

    for rel in (
        "docs/ROADMAP.md",
        "docs/assets/preview-storyboard.png",
        "docs/assets/preview-handout.png",
    ):
        asset = REPO_ROOT / rel
        assert asset.exists() and asset.stat().st_size > 0, f"Missing or empty {rel}"


def test_phase2_evidence_library_and_issue_template_present():
    expected_slugs = (
        "dapa-tavi-rct",
        "preview-hba1c-mcid",
        "tirzepatide-news-check",
        "prostate-ferroptosis",
    )
    index_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "onclick=" not in index_html
    assert (REPO_ROOT / "docs" / "library.js").exists()
    assert (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "request-guide.yml").exists()

    for slug in expected_slugs:
        assert slug in index_html, f"docs/index.html missing guide card for {slug}"
        bundle_dir = REPO_ROOT / "docs" / slug
        assert (bundle_dir / "index.html").exists()
        assert (bundle_dir / "handout.html").exists()
        assert (bundle_dir / "story-data.json").exists()

    dapa_data = json.loads((REPO_ROOT / "docs" / "dapa-tavi-rct" / "story-data.json").read_text(encoding="utf-8"))
    for loc in ("en", "zh-Hans", "ms", "ta", "ar"):
        assert loc in dapa_data["bundles"], f"dapa-tavi-rct missing locale {loc}"


