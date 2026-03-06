"""
Pipeline 1: Daily Healthcare News
Cadence: Run twice daily (morning + afternoon).
Source:   PubMed — last 12 hours of GI/gut microbiome publications.

Usage:
    python pipeline_news.py [--hours-back N] [--dry-run]

Environment variables required:
    WP_USER, WP_APP_PASSWORD
    ANTHROPIC_API_KEY
    NCBI_API_KEY (optional, recommended)
"""
import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

import config
import pubmed_client
import claude_client
import wp_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

PROCESSED_FILE = config.PROCESSED_PMIDS_FILE


def load_processed() -> set[str]:
    if PROCESSED_FILE.exists():
        return set(json.loads(PROCESSED_FILE.read_text()))
    return set()


def save_processed(pmids: set[str]) -> None:
    PROCESSED_FILE.write_text(json.dumps(sorted(pmids)))


def run(hours_back: int = 12, dry_run: bool = False) -> None:
    log.info("=== Pipeline 1: Healthcare News | hours_back=%d | dry_run=%s ===",
             hours_back, dry_run)

    # 1. Search PubMed
    log.info("Searching PubMed for recent GI articles...")
    pmids = pubmed_client.search(
        query=config.NEWS_QUERY,
        max_results=config.PUBMED_MAX_RESULTS,
        hours_back=hours_back,
    )
    log.info("Found %d PMIDs: %s", len(pmids), pmids)

    # 2. Filter already-processed
    processed = load_processed()
    new_pmids = [p for p in pmids if p not in processed]
    log.info("%d new (unprocessed) PMIDs", len(new_pmids))
    if not new_pmids:
        log.info("Nothing new to process. Exiting.")
        return

    # 3. Take the single most-recent article per run (plan spec)
    target_pmid = new_pmids[0]
    log.info("Processing PMID: %s", target_pmid)

    # 4. Enrich with metadata + abstract
    articles = pubmed_client.fetch_enriched([target_pmid])
    if not articles:
        log.warning("Could not fetch metadata for PMID %s", target_pmid)
        return
    article = articles[0]
    log.info("Article: %s", article["title"])

    # 5. Generate summaries via Claude
    log.info("Generating content via Claude API...")
    summaries = claude_client.generate_news_summaries(article)
    log.info("Generated %d reading-level variants", len(summaries))

    # 6. Post one draft per reading level  (or just the 'educated' one — adjust as needed)
    # For now: post all three as separate drafts so editors can pick/merge
    for summary in summaries:
        level = summary.get("reading_level", "unknown")
        title = summary.get("title", article["title"])
        content = summary.get("content", "")
        key_takeaway = summary.get("key_takeaway", "")

        if key_takeaway:
            content += f"\n\n<p><strong>Key takeaway:</strong> {key_takeaway}</p>"

        meta = {
            "reading_level": level,
            "source_doi": article.get("doi", ""),
            "source_pmid": article["pmid"],
            "ai_generated": True,
        }

        if dry_run:
            log.info("[DRY RUN] Would post: '%s' (level=%s)", title, level)
            continue

        try:
            result = wp_client.create_draft(
                cpt="news",
                title=title,
                content=content,
                meta=meta,
                excerpt=key_takeaway,
            )
            log.info("Created draft id=%s | %s | level=%s", result["id"], title, level)
            log.info("  Preview: %s", result.get("link", ""))
        except RuntimeError as e:
            log.error("Failed to post draft: %s", e)

    # 7. Mark PMID as processed
    processed.add(target_pmid)
    save_processed(processed)
    log.info("Marked %s as processed.", target_pmid)


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline 1: Healthcare News")
    parser.add_argument("--hours-back", type=int, default=12,
                        help="Fetch articles published in last N hours (default: 12)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate content but do not post to WordPress")
    args = parser.parse_args()

    if not config.WP_APP_PASSWORD and not args.dry_run:
        log.error("WP_APP_PASSWORD not set. Set env var or use --dry-run.")
        sys.exit(1)
    if not config.ANTHROPIC_API_KEY:
        log.error("ANTHROPIC_API_KEY not set.")
        sys.exit(1)

    run(hours_back=args.hours_back, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
