"""
SLA Health Content Automation — Configuration
All sensitive values loaded from environment variables.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

# ── WordPress ──────────────────────────────────────────────────────────────────
WP_URL = os.environ.get("WP_URL", "https://slahealth.co.uk")
WP_USER = os.environ.get("WP_USER", "MrClaude")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD", "")  # Application Password

# ── Anthropic ─────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")

# ── NCBI / PubMed ─────────────────────────────────────────────────────────────
NCBI_API_KEY = os.environ.get("NCBI_API_KEY", "")          # Optional but recommended
NCBI_EMAIL = os.environ.get("NCBI_EMAIL", "automation@slahealth.co.uk")
PUBMED_MAX_RESULTS = int(os.environ.get("PUBMED_MAX_RESULTS", "10"))
PUBMED_RATE_LIMIT = float(os.environ.get("PUBMED_RATE_LIMIT", "0.34"))  # ~3 req/sec

# ── Content ───────────────────────────────────────────────────────────────────
# JSON file tracking already-processed PMIDs (dedup store)
PROCESSED_PMIDS_FILE = BASE_DIR / "processed_pmids.json"

READING_LEVELS = ["novice", "educated", "technical"]

PATHWAY_TAGS = ["pharmaceutical", "fsmp", "nutraceutical"]

# Auto-disclaimer appended to all AI-generated posts
AI_DISCLAIMER = (
    "<hr><p><em><strong>Editorial note:</strong> This content is AI-assisted "
    "and subject to editorial review before publication. It does not constitute "
    "medical advice. Always consult a qualified healthcare professional.</em></p>"
)

# ── Post type → REST slug map ─────────────────────────────────────────────────
CPT_ENDPOINTS = {
    "news": "news",
    "research": "research",
    "oped": "oped",
    "infographic": "infographic",
    "course": "course",
    "whitepaper": "whitepaper",
    "podcast": "podcast",
    "webinar": "webinar",
    "review": "review",
}

# ── Pipeline search queries ───────────────────────────────────────────────────
NEWS_QUERY = (
    "gut microbiome OR gastrointestinal OR IBD OR IBS OR "
    "Crohn's disease OR ulcerative colitis OR colorectal"
)
REVIEW_QUERY = (
    "gut microbiome[MeSH] AND ("
    "randomized controlled trial[pt] OR systematic review[pt] OR meta-analysis[pt])"
)
OPINION_QUERY = "gastrointestinal OR gut microbiome"  # used for ClinicalTrials
