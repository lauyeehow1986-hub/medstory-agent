from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import httpx

from mcp_server.tools.http_client import contact_email, ncbi_api_key, openalex_api_key, resilient_get

logger = logging.getLogger(__name__)

PMID_URL_RE = re.compile(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", re.IGNORECASE)
PMCID_RE = re.compile(r"\b(PMC\d+)\b", re.IGNORECASE)
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b")
NCT_RE = re.compile(r"\b(NCT\d{8})\b", re.IGNORECASE)

INDUSTRY_KEYWORDS = (
    "astrazeneca", "pfizer", "novartis", "roche", "merck", "sanofi", "eli lilly", "lilly",
    "novo nordisk", "boehringer", "bayer", "gsk", "glaxosmithkline", "janssen", "johnson & johnson",
    "amgen", "abbvie", "gilead", "moderna", "takeda", "bristol-myers", "pharmaceutical", "pharma", "inc.", "ltd",
)

NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
EUROPE_PMC_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
OPENALEX_BASE = "https://api.openalex.org/works"
CROSSREF_BASE = "https://api.crossref.org/works"
CLINICALTRIALS_BASE = "https://clinicaltrials.gov/api/v2/studies"


def _infer_industry_sponsor(funders: list[str], coi_text: str) -> bool:
    haystack = (" ".join(funders) + " " + coi_text).lower()
    return any(k in haystack for k in INDUSTRY_KEYWORDS)


def parse_pubmed_xml_record(xml_text: str, pmid: str) -> dict[str, Any]:
    """Deterministically parses PubMed efetch XML including <GrantList> and <CoiStatement> (NLM DTD 2017+)."""
    root = ET.fromstring(xml_text)
    title_el = root.find(".//ArticleTitle")
    title = "".join(title_el.itertext()) if title_el is not None else ""
    abstract = " ".join("".join(el.itertext()) for el in root.findall(".//AbstractText"))
    journal = root.findtext(".//Journal/Title", default="")
    year_str = root.findtext(".//PubDate/Year") or root.findtext(".//PubDate/MedlineDate", default="")
    year = int(year_str[:4]) if year_str[:4].isdigit() else None
    pub_types = [pt.text or "" for pt in root.findall(".//PublicationType")]

    doi = None
    pmcid = None
    # Scope to PubmedData/ArticleIdList so <ReferenceList> citations never overwrite the primary article's IDs.
    primary_ids = root.findall(".//PubmedData/ArticleIdList/ArticleId")
    for aid in primary_ids:
        id_type = aid.attrib.get("IdType")
        if id_type == "doi" and aid.text and not doi:
            doi = aid.text.strip()
        elif id_type == "pmc" and aid.text and not pmcid:
            pmcid = aid.text.strip()
    if not doi:
        eloc = root.findtext(".//Article/ELocationID[@EIdType='doi']")
        if eloc and eloc.strip():
            doi = eloc.strip()

    # Extract Funding (<GrantList>/<Grant>)
    grants: list[str] = []
    for gr in root.findall(".//GrantList/Grant"):
        agency = (gr.findtext("Agency") or "").strip()
        gid = (gr.findtext("GrantID") or "").strip()
        country = (gr.findtext("Country") or "").strip()
        if agency:
            label = f"{agency} ({gid})" if gid else agency
            if country and country.lower() not in label.lower():
                label = f"{label}, {country}"
            if label not in grants:
                grants.append(label)

    # Extract Conflict of Interest (<CoiStatement>)
    coi_el = root.find(".//CoiStatement")
    coi_statement = " ".join("".join(coi_el.itertext()).split()) if coi_el is not None else ""

    retracted_in_pubmed = any("retract" in pt.lower() for pt in pub_types)
    return {
        "pmid": pmid,
        "pmcid": pmcid,
        "doi": doi,
        "title": title.strip(),
        "abstract": abstract.strip(),
        "journal": journal.strip(),
        "publication_year": year,
        "publication_types": pub_types,
        "pubmed_retraction_flag": retracted_in_pubmed,
        "grants": grants,
        "coi_statement": coi_statement,
    }


async def _fetch_crossref_integrity_and_funders(client: httpx.AsyncClient, doi: str) -> dict[str, Any]:
    notices: list[str] = []
    funders: list[str] = []
    status = "clean"
    try:
        r = await resilient_get(client, f"{CROSSREF_BASE}/{doi}")
        if r.status_code == 200:
            msg = r.json().get("message", {})
            for upd in msg.get("update-to", []) + msg.get("updated-by", []):
                utype = str(upd.get("type", "")).lower()
                src = upd.get("source", "crossref")
                label = upd.get("label", utype)
                notices.append(f"[{src}] {label} ({upd.get('DOI', '')})")
                if "retract" in utype:
                    status = "retracted"
                elif "concern" in utype and status != "retracted":
                    status = "expression_of_concern"
                elif "correct" in utype and status == "clean":
                    status = "corrected"
            for f in msg.get("funder", []):
                fname = str(f.get("name", "")).strip()
                awards = f.get("award") or []
                if fname:
                    entry = f"{fname} ({', '.join(awards[:2])})" if awards else fname
                    if entry not in funders:
                        funders.append(entry)
    except (OSError, ValueError, KeyError) as exc:
        notices.append(f"Crossref lookup warning: {exc}")
        status = "unknown"
    except Exception as exc:  # noqa: BLE001 - network errors vary across httpx transports
        notices.append(f"Crossref lookup warning: {exc}")
        status = "unknown"
    return {"status": status, "notices": notices, "funders": funders}


async def _fetch_pubmed_xml(client: httpx.AsyncClient, pmid: str) -> dict[str, Any]:
    params: dict[str, Any] = {
        "db": "pubmed",
        "id": pmid,
        "retmode": "xml",
        "tool": "medstory-mcp",
        "email": contact_email(),
    }
    if key := ncbi_api_key():
        params["api_key"] = key
    r = await resilient_get(client, f"{NCBI_BASE}/efetch.fcgi", params=params, is_ncbi=True)
    r.raise_for_status()
    return parse_pubmed_xml_record(r.text, pmid)


async def _fetch_europe_pmc_fulltext(client: httpx.AsyncClient, pmcid: str) -> str:
    try:
        r = await resilient_get(client, f"{EUROPE_PMC_BASE}/{pmcid}/fullTextXML")
        if r.status_code == 200:
            root = ET.fromstring(r.text)
            body = root.find(".//body")
            if body is not None:
                return " ".join(" ".join(body.itertext()).split())[:30000]
    except (httpx.HTTPError, OSError, ET.ParseError, ValueError) as exc:
        logger.debug("Europe PMC fullTextXML unavailable for %s: %s", pmcid, exc)
    return ""


async def _fetch_clinicaltrial_v2(client: httpx.AsyncClient, nct_id: str) -> dict[str, Any]:
    try:
        r = await resilient_get(client, f"{CLINICALTRIALS_BASE}/{nct_id.upper()}")
        if r.status_code == 200:
            data = r.json()
            ps = data.get("protocolSection", {})
            status_mod = ps.get("statusModule", {})
            sponsor_mod = ps.get("sponsorCollaboratorsModule", {})
            lead_sponsor = (sponsor_mod.get("leadSponsor") or {}).get("name", "")
            return {
                "nct_id": nct_id.upper(),
                "overall_status": status_mod.get("overallStatus"),
                "brief_title": ps.get("identificationModule", {}).get("briefTitle"),
                "lead_sponsor": lead_sponsor,
                "has_results": data.get("hasResults", False),
            }
    except (httpx.HTTPError, OSError, ValueError, KeyError) as exc:
        logger.debug("ClinicalTrials.gov v2 lookup skipped for %s: %s", nct_id, exc)
    return {}


async def _fetch_openalex_by_doi(client: httpx.AsyncClient, doi: str) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if key := openalex_api_key():
        params["api_key"] = key
    r = await resilient_get(client, f"{OPENALEX_BASE}/doi:{doi}", params=params or None)
    if r.status_code == 200:
        return r.json()
    return {}


def ingest_local_pdf(pdf_path: str, max_pages: int = 30) -> dict[str, Any]:
    """
    Extracts full text, DOI/PMID/NCT identifiers, and funding/COI cues from a local clinical
    publication PDF using pypdf (for paywalled papers supplied directly by a clinician or researcher).
    Never send PHI / patient records to external web APIs.
    """
    p = Path(pdf_path).expanduser().resolve()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    from pypdf import PdfReader

    reader = PdfReader(str(p))
    page_count = len(reader.pages)
    extracted_pages: list[str] = []
    for page in reader.pages[:max_pages]:
        txt = page.extract_text() or ""
        if txt.strip():
            extracted_pages.append(txt.strip())

    full_text = "\n\n".join(extracted_pages)
    doi_match = DOI_RE.search(full_text)
    pmid_match = PMID_URL_RE.search(full_text)
    pmcid_match = PMCID_RE.search(full_text)
    nct_match = NCT_RE.search(full_text)

    # Heuristic snippet extraction for Funding / Conflict of Interest section (handles multi-line headings)
    coi_snippet = ""
    heading_coi_re = re.compile(
        r"(?:^|\n)\s*(?:funding|competing\s+interests?|conflicts?\s+of\s+interest|disclosures?|supported\s+by)\b[\s\S]{15,600}",
        re.IGNORECASE,
    )
    inline_coi_re = re.compile(
        r"(?:conflict[s]?\s+of\s+interest|competing\s+interest|disclosures?|funding|supported\s+by)\b[\s\S]{10,450}",
        re.IGNORECASE,
    )
    if m := heading_coi_re.search(full_text):
        coi_snippet = " ".join(m.group(0).split())[:500]
    elif m := inline_coi_re.search(full_text):
        coi_snippet = " ".join(m.group(0).split())[:450]

    return {
        "source_kind": "local_pdf",
        "evidence_completeness": "local_pdf",
        "file_path": str(p),
        "page_count": page_count,
        "pages_extracted": min(page_count, max_pages),
        "pmid": pmid_match.group(1) if pmid_match else None,
        "pmcid": pmcid_match.group(1).upper() if pmcid_match else None,
        "doi": doi_match.group(1).rstrip(".,);") if doi_match else None,
        "nct_id": nct_match.group(1).upper() if nct_match else None,
        "full_text_excerpt": full_text[:20000],
        "funding_and_coi_hint": coi_snippet,
        "industry_sponsored_hint": _infer_industry_sponsor([], coi_snippet),
    }


def _extract_primary_ids_from_news(news_excerpt: str, raw_html: str) -> tuple[str | None, str | None, str | None]:
    """Extracts PMID/DOI/PMCID from cleaned article prose first, falling back to raw HTML only if absent."""
    pmid = m.group(1) if (m := PMID_URL_RE.search(news_excerpt)) else None
    doi = m.group(1).rstrip(".,);\"'[]") if (m := DOI_RE.search(news_excerpt)) else None
    pmcid = m.group(1).upper() if (m := PMCID_RE.search(news_excerpt)) else None

    if not (pmid or doi or pmcid):
        if m := PMID_URL_RE.search(raw_html):
            pmid = m.group(1)
        if m := DOI_RE.search(raw_html):
            doi = m.group(1).rstrip(".,);\"'[]")
        if not (pmid or doi) and (m := PMCID_RE.search(raw_html)):
            pmcid = m.group(1).upper()
    return pmid, pmcid, doi


async def ingest_medical_source(url_or_id: str) -> dict[str, Any]:
    """
    Ingests a PubMed URL, PMID, PMCID, DOI, or mainstream health-news URL.
    Returns explicit evidence_completeness ('full_text' vs 'abstract_only'), Crossref Retraction Watch,
    ClinicalTrials.gov v2 status, and deterministic Funding/COI metadata.
    """
    raw = url_or_id.strip()
    pmid: str | None = None
    pmcid: str | None = None
    doi: str | None = None
    news_excerpt = ""
    source_kind = "primary_study"

    if raw.isdigit():
        pmid = raw
    elif m := PMID_URL_RE.search(raw):
        pmid = m.group(1)
    elif m := PMCID_RE.search(raw):
        pmcid = m.group(1).upper()
    elif m := DOI_RE.search(raw):
        doi = m.group(1).rstrip(".,);")

    async with httpx.AsyncClient(timeout=35.0, follow_redirects=True) as client:
        if raw.startswith(("http://", "https://")) and not (pmid or pmcid or doi):
            source_kind = "news_article"
            resp = await resilient_get(client, raw)
            resp.raise_for_status()
            html = resp.text
            try:
                import trafilatura
                extracted = trafilatura.extract(html, include_links=True) or ""
            except (ImportError, RuntimeError, ValueError) as exc:
                logger.debug("trafilatura fallback triggered: %s", exc)
                extracted = re.sub(r"<[^>]+>", " ", html)
            news_excerpt = " ".join(extracted.split())[:8000]
            pmid, pmcid, doi = _extract_primary_ids_from_news(news_excerpt, html)

        study: dict[str, Any] = {}
        if pmid:
            study = await _fetch_pubmed_xml(client, pmid)
            doi = doi or study.get("doi")
            pmcid = study.get("pmcid") or (None if source_kind == "news_article" else pmcid)
        elif doi:
            work = await _fetch_openalex_by_doi(client, doi)
            if work:
                ids = work.get("ids", {})
                pmid_url = ids.get("pmid", "")
                if pmid_url:
                    pmid = pmid_url.rstrip("/").split("/")[-1]
                    study = await _fetch_pubmed_xml(client, pmid)
                    pmcid = study.get("pmcid") or (None if source_kind == "news_article" else pmcid)
                else:
                    study = {
                        "doi": doi,
                        "title": work.get("title", ""),
                        "publication_year": work.get("publication_year"),
                        "is_oa": work.get("open_access", {}).get("is_oa"),
                        "best_oa_url": (work.get("best_oa_location") or {}).get("landing_page_url"),
                    }

        full_text = await _fetch_europe_pmc_fulltext(client, pmcid) if pmcid else ""
        evidence_completeness = "full_text" if len(full_text) >= 500 else "abstract_only"

        retraction_status = "clean"
        retraction_notices: list[str] = []
        sources_checked: list[str] = []
        funders: list[str] = list(study.get("grants", []))
        coi_statement = str(study.get("coi_statement", ""))

        if study.get("pubmed_retraction_flag"):
            retraction_status = "retracted"
            retraction_notices.append("[PubMed] PublicationType includes Retraction Notice / Retracted Publication")
        if pmid:
            sources_checked.append("PubMed E-utilities")
        if doi:
            sources_checked.append("Crossref Retraction Watch & Funder Registry")
            cr = await _fetch_crossref_integrity_and_funders(client, doi)
            retraction_notices.extend(cr["notices"])
            for f in cr["funders"]:
                if f not in funders:
                    funders.append(f)
            if cr["status"] == "retracted":
                retraction_status = "retracted"
            elif cr["status"] != "clean" and retraction_status == "clean":
                retraction_status = cr["status"]

        combined_text = " ".join([study.get("abstract", ""), coi_statement, full_text, news_excerpt])
        trial_info: dict[str, Any] = {}
        if nct_match := NCT_RE.search(combined_text):
            sources_checked.append("ClinicalTrials.gov API v2")
            trial_info = await _fetch_clinicaltrial_v2(client, nct_match.group(1))
            lead_sp = trial_info.get("lead_sponsor")
            if lead_sp and lead_sp not in funders:
                funders.append(f"Trial Sponsor: {lead_sp}")

        industry_flag = _infer_industry_sponsor(funders, coi_statement)
        if funders:
            plain_funding = (
                f"Funded or sponsored by: {', '.join(funders[:4])}."
                + (" Includes pharmaceutical or industry sponsorship." if industry_flag else "")
            )
        else:
            plain_funding = "Funding source was not listed in public PubMed/Crossref metadata; check the full paper."

        return {
            "source_kind": source_kind,
            "evidence_completeness": evidence_completeness,
            "input_url_or_id": raw,
            "pmid": pmid,
            "pmcid": pmcid,
            "doi": doi,
            "study_metadata": study,
            "full_text_excerpt": full_text[:12000],
            "news_excerpt": news_excerpt,
            "retraction": {
                "status": retraction_status,
                "sources_checked": sources_checked,
                "notices": retraction_notices,
            },
            "funding_and_coi": {
                "funders": funders,
                "industry_sponsored_flag": industry_flag,
                "coi_statement": coi_statement,
                "plain_funding_summary": plain_funding,
            },
            "clinical_trial": trial_info,
        }
