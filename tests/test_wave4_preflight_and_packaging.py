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
    assert report["clinical_safety_eval"]["passed_cases"] == 14
    assert all(report["manifests_and_assets"].values())
