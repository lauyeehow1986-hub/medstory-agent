from __future__ import annotations

import logging
from typing import Any

import httpx

from mcp_server.schemas.clinical_ir import HigherLevelEvidenceItem
from mcp_server.tools.http_client import contact_email, ncbi_api_key, openalex_api_key, resilient_get

logger = logging.getLogger(__name__)

NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
OPENALEX_BASE = "https://api.openalex.org/works"


async def find_higher_level_evidence(
    pico_keywords: str,
    max_results: int = 3,
) -> dict[str, Any]:
    """
    Searches PubMed using NLM's official Systematic Reviews filter (`systematic[sb]`) and
    `"Cochrane Database Syst Rev"[Journal]`, plus OpenAlex review fallback (2026 api_key aware).
    """
    query_clean = " ".join(pico_keywords.strip().split())
    if not query_clean:
        raise ValueError("pico_keywords cannot be empty")

    items: list[HigherLevelEvidenceItem] = []
    sources_checked: list[str] = []

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        queries = [
            ("Cochrane Database Syst Rev", f'({query_clean}) AND "Cochrane Database Syst Rev"[Journal]'),
            ("PubMed Systematic Review", f"({query_clean}) AND systematic[sb]"),
        ]
        seen_pmids: set[str] = set()
        sources_checked.append("PubMed E-utilities (systematic[sb] & Cochrane)")

        for src_label, term in queries:
            if len(items) >= max_results:
                break
            try:
                es_params: dict[str, Any] = {
                    "db": "pubmed",
                    "term": term,
                    "retmax": max_results,
                    "sort": "relevance",
                    "retmode": "json",
                    "tool": "medstory-mcp",
                    "email": contact_email(),
                }
                if key := ncbi_api_key():
                    es_params["api_key"] = key

                es = await resilient_get(client, f"{NCBI_BASE}/esearch.fcgi", params=es_params, is_ncbi=True)
                if es.status_code != 200:
                    continue
                pmids = [p for p in es.json().get("esearchresult", {}).get("idlist", []) if p not in seen_pmids]
                if not pmids:
                    continue

                sm_params: dict[str, Any] = {
                    "db": "pubmed",
                    "id": ",".join(pmids),
                    "retmode": "json",
                    "tool": "medstory-mcp",
                    "email": contact_email(),
                }
                if key := ncbi_api_key():
                    sm_params["api_key"] = key

                sm = await resilient_get(client, f"{NCBI_BASE}/esummary.fcgi", params=sm_params, is_ncbi=True)
                if sm.status_code != 200:
                    continue
                res_map = sm.json().get("result", {})
                for pmid in pmids:
                    if len(items) >= max_results:
                        break
                    meta = res_map.get(pmid)
                    if not isinstance(meta, dict):
                        continue
                    seen_pmids.add(pmid)
                    pubdate = str(meta.get("pubdate", ""))
                    year = int(pubdate[:4]) if pubdate[:4].isdigit() else None
                    doi = None
                    for aid in meta.get("articleids", []):
                        if aid.get("idtype") == "doi":
                            doi = aid.get("value")
                    items.append(
                        HigherLevelEvidenceItem(
                            source=src_label,  # type: ignore[arg-type]
                            pmid=pmid,
                            doi=doi,
                            title=str(meta.get("title", "")).strip().rstrip("."),
                            year=year,
                            url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                            plain_context_note=(
                                "Independent Cochrane systematic review combining multiple clinical studies."
                                if src_label == "Cochrane Database Syst Rev"
                                else "Systematic review pooling multiple studies on this topic."
                            ),
                        )
                    )
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                logger.debug("PubMed systematic review lookup skipped for %s: %s", src_label, exc)
                continue

        if len(items) < max_results:
            sources_checked.append("OpenAlex Reviews")
            try:
                oa_params: dict[str, Any] = {
                    "search": query_clean,
                    "filter": "type:review",
                    "per-page": max_results - len(items),
                }
                if key := openalex_api_key():
                    oa_params["api_key"] = key
                oa = await resilient_get(client, OPENALEX_BASE, params=oa_params)
                if oa.status_code == 200:
                    for w in oa.json().get("results", []):
                        doi_url = w.get("doi") or ""
                        doi_clean = doi_url.replace("https://doi.org/", "") if doi_url else None
                        items.append(
                            HigherLevelEvidenceItem(
                                source="OpenAlex Review",
                                doi=doi_clean,
                                title=str(w.get("title", "")).strip(),
                                year=w.get("publication_year"),
                                url=doi_url or str(w.get("id", "")),
                                plain_context_note="Broader review article indexed in OpenAlex.",
                            )
                        )
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                logger.debug("OpenAlex review fallback skipped: %s", exc)

    return {
        "query": query_clean,
        "sources_checked": sources_checked,
        "count": len(items),
        "higher_level_evidence": [it.model_dump(mode="json") for it in items],
    }
