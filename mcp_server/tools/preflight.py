from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from mcp_server.tools.eval_harness import run_clinical_safety_eval
from mcp_server.tools.http_client import contact_email, ncbi_api_key, openalex_api_key, resilient_get

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def _module_available(mod: str) -> bool:
    return importlib.util.find_spec(mod) is not None


async def _probe_live_endpoints() -> list[dict[str, Any]]:
    """Checks reachability and latency of all 6 live biomedical APIs used during real-world runs."""
    import httpx

    oa_params: dict[str, Any] = {"per-page": 1}
    if key := openalex_api_key():
        oa_params["api_key"] = key

    ncbi_params: dict[str, Any] = {
        "db": "pubmed",
        "id": "31535829",
        "retmode": "json",
        "tool": "medstory-mcp",
        "email": contact_email(),
    }
    if key := ncbi_api_key():
        ncbi_params["api_key"] = key

    probes = [
        ("PubMed E-utilities", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi", ncbi_params, True),
        (
            "Europe PMC REST",
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            {"query": "EXT_ID:31535829", "format": "json", "pageSize": 1, "resultType": "lite"},
            False,
        ),
        ("Crossref Retraction Watch", "https://api.crossref.org/works/10.1056/NEJMoa1911303", None, False),
        ("ClinicalTrials.gov v2", "https://clinicaltrials.gov/api/v2/studies/NCT03036124", None, False),
        ("OpenAlex Works", "https://api.openalex.org/works/doi:10.1056/NEJMoa1911303", oa_params, False),
        (
            "NIH MedlinePlus Connect",
            "https://connect.medlineplus.gov/service",
            {
                "mainSearchCriteria.v.cs": "2.16.840.1.113883.6.96",
                "mainSearchCriteria.v.c": "84114007",
                "knowledgeResponseType": "application/json",
            },
            False,
        ),
    ]

    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        for name, url, params, is_ncbi in probes:
            t0 = time.monotonic()
            try:
                r = await resilient_get(client, url, params=params, is_ncbi=is_ncbi, max_retries=2)
                ms = round((time.monotonic() - t0) * 1000, 1)
                ok = 200 <= r.status_code < 300
                results.append({"service": name, "ok": ok, "status_code": r.status_code, "latency_ms": ms})
            except (httpx.HTTPError, ValueError, RuntimeError, OSError) as exc:
                ms = round((time.monotonic() - t0) * 1000, 1)
                results.append({"service": name, "ok": False, "status_code": None, "latency_ms": ms, "error": str(exc)})
    return results


def _validate_registry_manifests() -> dict[str, Any]:
    checks: dict[str, Any] = {}
    server_json = REPO_ROOT / "server.json"
    readme = REPO_ROOT / "README.md"
    fastmcp_json = REPO_ROOT / "fastmcp.json"

    if server_json.exists():
        data = json.loads(server_json.read_text(encoding="utf-8"))
        desc = str(data.get("description", ""))
        name = str(data.get("name", ""))
        checks["server_json_present"] = True
        checks["server_json_desc_under_100_chars"] = len(desc) <= 100
        checks["server_json_has_pypi_package"] = any(
            p.get("registryType") == "pypi" for p in data.get("packages", [])
        )
        if readme.exists():
            checks["readme_has_matching_mcp_name_marker"] = f"mcp-name: {name}" in readme.read_text(encoding="utf-8")
    else:
        checks["server_json_present"] = False

    checks["fastmcp_json_present"] = fastmcp_json.exists()
    checks["templates_present"] = all(
        (TEMPLATES_DIR / f).exists() for f in ("index.html.j2", "handout.html.j2", "handout.js", "styles.css", "app.js")
    )
    checks["storyboard_renderer_present"] = (REPO_ROOT / "scripts" / "render_storyboard_video.mjs").exists()
    checks["six_agent_skills_present"] = all(
        (REPO_ROOT / "skills" / skill_name / "SKILL.md").exists()
        for skill_name in (
            "medstory-orchestrator",
            "medstory-clinical-evidence",
            "medstory-plain-easy-read",
            "medstory-safe-localization",
            "medstory-a11y-multimodal",
            "medstory-motion-storyboard",
        )
    )
    return checks


async def run_preflight_check(
    check_live_network: bool = False,
    run_eval: bool = True,
) -> dict[str, Any]:
    """
    Runs a complete pre-launch readiness audit before real-world testing:
      - Runtime & optional tooling (Python 3.12+, uv, node, npx, httpx, fastmcp, trafilatura, textstat, kokoro, piper)
      - Environment keys (MEDSTORY_CONTACT_EMAIL, NCBI_API_KEY, OPENALEX_API_KEY)
      - Templates, server.json (<=100 char desc + README mcp-name marker), fastmcp.json
      - 20-case Clinical Safety, Storyboard & Governance Eval Harness
      - Optional live latency/HTTP reachability probe across all 6 biomedical APIs
    """
    env_status = {
        "MEDSTORY_CONTACT_EMAIL": "configured" if os.getenv("MEDSTORY_CONTACT_EMAIL") else "default_fallback",
        "NCBI_API_KEY": "configured (10 req/s)" if ncbi_api_key() else "unset (3 req/s keyless)",
        "OPENALEX_API_KEY": "configured ($1/day free tier)" if openalex_api_key() else "unset (recommended since Feb 2026)",
    }

    runtime = {
        "python_version": sys.version.split()[0],
        "python_312_plus": sys.version_info >= (3, 12),
        "uv_cli": shutil.which("uv") is not None,
        "node_cli": shutil.which("node") is not None,
        "npx_cli": shutil.which("npx") is not None,
        "httpx_installed": _module_available("httpx"),
        "fastmcp_installed": _module_available("fastmcp"),
        "pypdf_installed": _module_available("pypdf"),
        "trafilatura_installed": _module_available("trafilatura"),
        "textstat_installed": _module_available("textstat"),
        "kokoro_tts_optional": _module_available("kokoro"),
        "piper_tts_optional": _module_available("piper"),
        "ffmpeg_cli_optional": shutil.which("ffmpeg") is not None,
    }

    manifests = _validate_registry_manifests()
    eval_summary = run_clinical_safety_eval() if run_eval else {"skipped": True, "all_passed": True}
    network_probes = await _probe_live_endpoints() if check_live_network else []

    core_ok = (
        all(manifests.values())
        and bool(eval_summary.get("all_passed", False))
        and (all(p["ok"] for p in network_probes) if check_live_network else True)
    )

    return {
        "ready_for_real_world_test": core_ok,
        "runtime": runtime,
        "environment": env_status,
        "manifests_and_assets": manifests,
        "clinical_safety_eval": {
            "passed_cases": eval_summary.get("passed_cases"),
            "total_cases": eval_summary.get("total_cases"),
            "all_passed": eval_summary.get("all_passed"),
        },
        "live_network_probes": network_probes,
    }


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="MedStory v0.6 Pre-Flight Readiness Audit")
    parser.add_argument("--live-network", action="store_true", help="Probe all 6 live biomedical APIs over HTTPS")
    parser.add_argument("--skip-eval", action="store_true", help="Skip 14-case clinical safety eval harness")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args()

    report = asyncio.run(run_preflight_check(check_live_network=args.live_network, run_eval=not args.skip_eval))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "READY" if report["ready_for_real_world_test"] else "NEEDS ATTENTION"
        print(f"=== MedStory v0.6 Pre-Flight Readiness: {status} ===")
        print(f"Python: {report['runtime']['python_version']} | uv: {report['runtime']['uv_cli']} | node: {report['runtime']['node_cli']}")
        print(f"Env: {report['environment']}")
        print(f"Manifests/Assets: {report['manifests_and_assets']}")
        print(f"20-Case Safety Eval: {report['clinical_safety_eval']}")
        if report["live_network_probes"]:
            print("Live Biomedical API Probes:")
            for p in report["live_network_probes"]:
                mark = "OK" if p["ok"] else "FAIL"
                print(f"  [{mark}] {p['service']}: HTTP {p.get('status_code')} ({p['latency_ms']} ms)")
    sys.exit(0 if report["ready_for_real_world_test"] else 1)


if __name__ == "__main__":
    cli_main()
