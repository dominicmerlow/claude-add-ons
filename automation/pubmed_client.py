"""
PubMed / NCBI Entrez client.
Uses the NCBI E-utilities REST API directly (no external dependencies).
Respects NCBI rate limits: 3 req/sec without API key, 10 req/sec with key.
"""
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from typing import Any

import config

EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _get(endpoint: str, params: dict) -> dict:
    if config.NCBI_API_KEY:
        params["api_key"] = config.NCBI_API_KEY
    params["email"] = config.NCBI_EMAIL
    params["tool"] = "slahealth-automation"
    url = f"{EUTILS_BASE}/{endpoint}?{urllib.parse.urlencode(params)}"
    time.sleep(config.PUBMED_RATE_LIMIT)  # honour rate limit
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def search(
    query: str,
    max_results: int | None = None,
    hours_back: int | None = None,
    date_from: str | None = None,
) -> list[str]:
    """
    Run an esearch and return a list of PMIDs.

    Args:
        query:       PubMed search string.
        max_results: Maximum PMIDs to return.
        hours_back:  If set, filters for articles added in last N hours (edat).
        date_from:   ISO date string (YYYY/MM/DD) as lower bound for edat filter.

    Returns:
        List of PMID strings, most recent first.
    """
    n = max_results or config.PUBMED_MAX_RESULTS
    params: dict = {
        "db": "pubmed",
        "term": query,
        "retmax": n,
        "retmode": "json",
        "sort": "date",
        "usehistory": "y",
    }
    if hours_back:
        cutoff = datetime.utcnow() - timedelta(hours=hours_back)
        params["mindate"] = cutoff.strftime("%Y/%m/%d")
        params["datetype"] = "edat"
    elif date_from:
        params["mindate"] = date_from
        params["datetype"] = "edat"

    data = _get("esearch.fcgi", params)
    return data.get("esearchresult", {}).get("idlist", [])


def fetch_metadata(pmids: list[str]) -> list[dict]:
    """
    Fetch summary metadata for a list of PMIDs via esummary.

    Returns list of dicts with keys: pmid, title, authors, journal,
    pub_date, doi, abstract_available.
    """
    if not pmids:
        return []
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "json",
    }
    data = _get("esummary.fcgi", params)
    results = []
    for pmid in pmids:
        doc = data.get("result", {}).get(pmid, {})
        if not doc or pmid == "uids":
            continue
        authors = [a.get("name", "") for a in doc.get("authors", [])]
        doi = ""
        for art_id in doc.get("articleids", []):
            if art_id.get("idtype") == "doi":
                doi = art_id.get("value", "")
                break
        results.append({
            "pmid": pmid,
            "title": doc.get("title", ""),
            "authors": authors,
            "journal": doc.get("fulljournalname", doc.get("source", "")),
            "pub_date": doc.get("pubdate", ""),
            "doi": doi,
            "abstract_available": bool(doc.get("hasabstract", 0)),
        })
    return results


def fetch_abstract(pmid: str) -> str:
    """
    Fetch the abstract text for a single PMID via efetch.
    Returns empty string if not available.
    """
    params = {
        "db": "pubmed",
        "id": pmid,
        "rettype": "abstract",
        "retmode": "text",
    }
    if config.NCBI_API_KEY:
        params["api_key"] = config.NCBI_API_KEY
    params["email"] = config.NCBI_EMAIL
    params["tool"] = "slahealth-automation"
    url = f"{EUTILS_BASE}/efetch.fcgi?{urllib.parse.urlencode(params)}"
    time.sleep(config.PUBMED_RATE_LIMIT)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            text = r.read().decode(errors="replace")
        # Strip the header lines (citation block) and return abstract body
        lines = text.strip().splitlines()
        # Abstract usually starts after a blank line following the citation header
        abstract_lines = []
        in_abstract = False
        for line in lines:
            if line.strip().startswith("AB  -") or line.strip().startswith("AB-"):
                in_abstract = True
                abstract_lines.append(line.split("-", 1)[-1].strip())
            elif in_abstract and line.startswith("      "):
                abstract_lines.append(line.strip())
            elif in_abstract:
                break
        return " ".join(abstract_lines) if abstract_lines else text[:2000]
    except Exception:
        return ""


def fetch_enriched(pmids: list[str]) -> list[dict]:
    """
    Fetch metadata AND abstract for each PMID.
    Returns list of enriched dicts.
    """
    articles = fetch_metadata(pmids)
    for article in articles:
        if article["abstract_available"]:
            article["abstract"] = fetch_abstract(article["pmid"])
        else:
            article["abstract"] = ""
    return articles
