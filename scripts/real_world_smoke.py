"""
Real-world live smoke tester for any pasted PubMed URL, PMID, DOI, or health news article URL.
Usage:
  uv run python scripts/real_world_smoke.py https://pubmed.ncbi.nlm.nih.gov/31535829/
"""
from __future__ import annotations

import asyncio
import json
import sys
from mcp_server.tools.evidence_context import find_higher_level_evidence
from mcp_server.tools.ingest import ingest_medical_source


async def main(url_or_id: str) -> None:
    print(f"1) Ingesting source: {url_or_id}")
    ingested = await ingest_medical_source(url_or_id)
    meta = ingested.get("study_metadata") or {}
    title = meta.get("title") or "(No title parsed)"
    print(f"   Kind:       {ingested['source_kind']}")
    print(f"   PMID/DOI:   {ingested.get('pmid')} / {ingested.get('doi')} / {ingested.get('pmcid')}")
    print(f"   Title:      {title[:110]}")
    print(f"   Retraction: {ingested['retraction']['status']} (checked: {ingested['retraction']['sources_checked']})")
    if ingested.get("clinical_trial"):
        print(f"   Trial v2:   {ingested['clinical_trial']}")

    query = " ".join(title.split()[:6]) if title != "(No title parsed)" else url_or_id
    print(f"\n2) Checking Cochrane & PubMed systematic[sb] context for: {query}")
    ev = await find_higher_level_evidence(query, max_results=3)
    print(f"   Found {ev['count']} higher-level review(s):")
    for item in ev["higher_level_evidence"]:
        print(f"   - [{item['source']} {item.get('year')}] {item['title'][:95]} ({item['url']})")

    out_file = "real_world_ingest_preview.json"
    with open(out_file, "w", encoding="utf-8") as fh:
        json.dump({"ingested": ingested, "higher_level_evidence": ev}, fh, ensure_ascii=False, indent=2)
    print(f"\nSaved full diagnostic JSON to {out_file}. Ready for Antigravity Neon / Gemini Mini storytelling!")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/real_world_smoke.py <PubMed-URL | PMID | DOI | News-URL>")
        sys.exit(2)
    asyncio.run(main(sys.argv[1]))
