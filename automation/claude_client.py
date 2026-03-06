"""
Claude API content generation client.
Loads system prompts from prompts/ directory and calls claude-sonnet-4-6.
"""
import json
import re
from pathlib import Path
from typing import Any

import anthropic

import config

_client: anthropic.Anthropic | None = None
PROMPTS_DIR = Path(__file__).parent / "prompts"


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _client


def _load_prompt(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.txt"
    return path.read_text(encoding="utf-8").strip()


def _extract_json(text: str) -> Any:
    """Extract JSON from a Claude response that may include surrounding prose."""
    # Try full parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try to find JSON array or object within the text
    for pattern in (r"(\[.*?\])", r"(\{.*?\})"):
        m = re.search(pattern, text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    raise ValueError(f"Could not extract JSON from response:\n{text[:500]}")


def generate_news_summaries(article: dict) -> list[dict]:
    """
    Generate novice / educated / technical news summaries for one PubMed article.

    Args:
        article: Enriched article dict from pubmed_client.fetch_enriched()

    Returns:
        List of 3 dicts, each with keys:
        reading_level, title, content (HTML), key_takeaway
    """
    system = _load_prompt("news_system")
    user_message = (
        f"Title: {article['title']}\n"
        f"Journal: {article['journal']}\n"
        f"Publication date: {article['pub_date']}\n"
        f"Authors: {', '.join(article['authors'][:5])}\n"
        f"DOI: {article.get('doi', 'N/A')}\n"
        f"PMID: {article['pmid']}\n\n"
        f"Abstract:\n{article.get('abstract', 'Abstract not available.')}"
    )

    resp = _get_client().messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    raw = resp.content[0].text
    return _extract_json(raw)


def generate_clinical_review(article: dict, full_text: str = "") -> dict:
    """
    Generate a structured clinical review for one high-impact article.

    Returns dict with keys: title, content (HTML), excerpt
    """
    system = _load_prompt("review_system")
    user_message = (
        f"Title: {article['title']}\n"
        f"Journal: {article['journal']} ({article['pub_date']})\n"
        f"Authors: {', '.join(article['authors'][:5])}\n"
        f"DOI: {article.get('doi', 'N/A')}\n"
        f"PMID: {article['pmid']}\n\n"
        f"Abstract:\n{article.get('abstract', '')}\n\n"
        + (f"Full text excerpt:\n{full_text[:4000]}" if full_text else "")
    )

    resp = _get_client().messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=3000,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    raw = resp.content[0].text
    return _extract_json(raw)


def generate_expert_opinion(topic: str, supporting_articles: list[dict]) -> dict:
    """
    Generate an expert opinion article on a clinical topic.

    Args:
        topic:               Topic string (e.g., from ClinicalTrials trend).
        supporting_articles: List of enriched PubMed article dicts for citation.

    Returns dict with keys: title, content (HTML), excerpt
    """
    system = _load_prompt("opinion_system")
    refs = "\n".join(
        f"- {a['title']} (PMID {a['pmid']}, DOI {a.get('doi', 'N/A')})"
        for a in supporting_articles[:3]
    )
    user_message = (
        f"Topic: {topic}\n\n"
        f"Supporting references:\n{refs}\n\n"
        "Write the expert opinion article now."
    )

    resp = _get_client().messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=2000,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    raw = resp.content[0].text
    return _extract_json(raw)
