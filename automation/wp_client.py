"""
WordPress REST API client using Application Password authentication.

Metadata strategy:
  - reading_level, pathway_tag, ai_generated are stored as post tags
    (e.g. "rl:novice", "path:pharmaceutical", "ai-generated")
    using a namespace prefix so they don't pollute general tag lists.
  - source_doi and source_pmid are embedded in the post content as a
    structured citation block before the disclaimer.
  - Once sla-automation-fields.php plugin is installed and active, the
    meta fields become available via REST and this client will use them
    in addition to tags.
"""
import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import config

# Tag namespace prefixes
_TAG_NS = {
    "reading_level": "rl",
    "pathway_tag": "path",
}


def _auth_header() -> str:
    creds = f"{config.WP_USER}:{config.WP_APP_PASSWORD}"
    return "Basic " + base64.b64encode(creds.encode()).decode()


def _request(
    path: str,
    method: str = "GET",
    body: dict | None = None,
    retries: int = 3,
) -> dict | list:
    url = f"{config.WP_URL}/wp-json/wp/v2/{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", _auth_header())
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")

    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            err_body = e.read().decode(errors="replace")
            try:
                err = json.loads(err_body)
            except Exception:
                err = {"raw": err_body}
            if attempt < retries - 1 and e.code in (429, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            raise RuntimeError(
                f"WP API {method} {url} → HTTP {e.code}: {err}"
            ) from e
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise


def get(path: str) -> Any:
    return _request(path, "GET")


def post(path: str, body: dict) -> dict:
    return _request(path, "POST", body)


def delete(path: str) -> dict:
    return _request(path, "DELETE")


# ── Tag helpers ───────────────────────────────────────────────────────────────

_tag_cache: dict[str, int] = {}


def get_or_create_tag(name: str) -> int:
    """Return the WP tag ID for *name*, creating it if it doesn't exist."""
    if name in _tag_cache:
        return _tag_cache[name]
    slug = name.lower().replace(" ", "-").replace(":", "-")
    try:
        tags = get(f"tags?slug={slug}&per_page=1")
        if tags:
            _tag_cache[name] = tags[0]["id"]
            return tags[0]["id"]
    except Exception:
        pass
    result = post("tags", {"name": name, "slug": slug})
    _tag_cache[name] = result["id"]
    return result["id"]


def get_or_create_category(name: str) -> int:
    """Return category ID, creating it if absent."""
    slug = name.lower().replace(" ", "-")
    try:
        cats = get(f"categories?slug={slug}&per_page=1")
        if cats:
            return cats[0]["id"]
    except Exception:
        pass
    result = post("categories", {"name": name, "slug": slug})
    return result["id"]


# ── Citation block ────────────────────────────────────────────────────────────

def _citation_block(doi: str, pmid: str) -> str:
    if not doi and not pmid:
        return ""
    parts = []
    if pmid:
        parts.append(f'PubMed PMID: <a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/" rel="nofollow noopener">{pmid}</a>')
    if doi:
        parts.append(f'DOI: <a href="https://doi.org/{doi}" rel="nofollow noopener">{doi}</a>')
    return (
        "\n\n<p class='sla-source-citation'><small><strong>Source:</strong> "
        + " | ".join(parts)
        + "</small></p>"
    )


# ── High-level helpers ────────────────────────────────────────────────────────

def create_draft(
    cpt: str,
    title: str,
    content: str,
    reading_level: str = "",
    pathway_tag: str = "",
    source_doi: str = "",
    source_pmid: str = "",
    ai_generated: bool = True,
    categories: list[int] | None = None,
    extra_tags: list[int] | None = None,
    excerpt: str = "",
) -> dict:
    """
    POST a new draft to a custom post type endpoint.

    Metadata is stored via tags (always works) and via registered meta
    (works once sla-automation-fields.php plugin is active).

    Returns the full API response (includes id, link, etc.).
    """
    endpoint = config.CPT_ENDPOINTS.get(cpt, cpt)

    # Build tag IDs for metadata
    tag_ids: list[int] = list(extra_tags or [])
    if reading_level:
        tag_ids.append(get_or_create_tag(f"rl:{reading_level}"))
    if pathway_tag:
        tag_ids.append(get_or_create_tag(f"path:{pathway_tag}"))
    if ai_generated:
        tag_ids.append(get_or_create_tag("ai-generated"))

    # Embed citation + disclaimer in content
    full_content = (
        content
        + _citation_block(source_doi, source_pmid)
        + config.AI_DISCLAIMER
    )

    payload: dict = {
        "title": title,
        "content": full_content,
        "status": "draft",
        "excerpt": excerpt,
        "tags": tag_ids,
    }
    if categories:
        payload["categories"] = categories

    return post(endpoint, payload)
