# SLA Health — Content Automation Plan

## Site Overview

**URL:** https://slahealth.co.uk
**Platform:** Self-hosted WordPress (custom theme: `sla-health-hub`)
**Niche:** Clinical longevity & gastrointestinal (gut) health
**Audience:** Dual — patients and healthcare practitioners
**Founded:** 2025 (early-stage, currently ~16 published posts)

---

## Content Architecture (Custom Post Types)

| Post Type | REST Endpoint | Current Posts | Description |
|---|---|---|---|
| Healthcare News | `/wp-json/wp/v2/news` | 5 | Daily GI news summaries |
| Clinical Reviews | `/wp-json/wp/v2/research` | 4 | Peer-reviewed study analyses |
| Expert Opinions | `/wp-json/wp/v2/oped` | 3 | Commentary and opinion pieces |
| Infographic Gallery | `/wp-json/wp/v2/infographic` | 2 | Visual explainers |
| Education Courses | `/wp-json/wp/v2/course` | 1 | Structured learning modules |
| Tools & Resources | `/wp-json/wp/v2/whitepaper` | 1 | White papers, tools |
| Media Library | `/wp-json/wp/v2/podcast` | 0 | Podcasts |
| Webinars | `/wp-json/wp/v2/webinar` | 0 | Webinar recordings |
| Product Reviews | `/wp-json/wp/v2/review` | 0 | Product/intervention reviews |

**Reading levels supported:** Novice / Educated / Technical
**Pathway tags:** Pharmaceutical / FSMP / Nutraceutical

---

## Automation Strategy

### Recommended Toolchain

| Layer | Tool | Purpose |
|---|---|---|
| Research sourcing | **PubMed MCP** (`mcp__PubMed__search_articles`, `mcp__PubMed__get_article_metadata`) | Pull latest GI/gut microbiome studies |
| Clinical trial monitoring | **ClinicalTrials MCP** (`mcp__Clinical_Trials__search_trials`, `mcp__Clinical_Trials__analyze_endpoints`) | Track active GI trials, pipeline intel |
| Content generation | **Claude API** (`claude-sonnet-4-6`) | Draft all content types at multiple reading levels |
| Publishing | **WordPress REST API** | POST drafts directly to site CPTs |
| Design assets | **Canva MCP** (`mcp__Canva__generate-design-structured`) | Auto-generate infographic visuals |
| Scheduling | **WordPress Action Scheduler** (plugin) | Cron-based daily/weekly runs |
| Editorial workflow | **PublishPress** (plugin) | Review queue before publishing |

---

## Automation Pipelines

### Pipeline 1: Daily Healthcare News (highest priority — 5 existing posts)

**Cadence:** Twice daily (morning + afternoon runs)
**Source:** PubMed (edat filter for last 12h) + RSS feeds from BMJ, Gastroenterology journal, Gut journal

**Steps:**
1. `mcp__PubMed__search_articles` — query: `"gut microbiome OR gastrointestinal OR IBD OR IBS OR Crohn's OR colitis"`, sort by `edat`, filter last 12h, max 10 results per run
2. `mcp__PubMed__get_article_metadata` — enrich top 1 article per run with abstract, DOI, authors, journal
3. Claude API call → generate news summary at three reading levels (Novice / Educated / Technical) using structured prompt (see Prompts section)
4. POST draft to `/wp-json/wp/v2/news` with:
   - `status: draft`
   - `categories: [content-healthcare-news]`
   - `meta: { reading_level, pathway_tag, source_doi }`
5. Editorial review → publish

**Expected output:** 2 news posts/day (14/week)

---

### Pipeline 2: Clinical Reviews (weekly)

**Cadence:** Weekly (Monday)
**Source:** PubMed — high-impact RCTs, systematic reviews, meta-analyses

**Steps:**
1. `mcp__PubMed__search_articles` — query: `"gut microbiome[MeSH] AND (randomized controlled trial[pt] OR systematic review[pt] OR meta-analysis[pt])"`, date_from last 7 days, max 5 results
2. `mcp__PubMed__get_article_metadata` — get full metadata for top 2 articles
3. `mcp__PubMed__get_full_text_article` — retrieve full text where open-access
4. Claude API → generate structured clinical review:
   - Background / Study design / Key findings / Clinical implications / Limitations
   - At Technical reading level primarily; Educated summary added
5. POST draft to `/wp-json/wp/v2/research` with category `content-clinical-reviews`

**Expected output:** 2 clinical reviews/week

---

### Pipeline 3: Expert Opinion Articles (bi-weekly)

**Cadence:** Bi-weekly (Wednesday)
**Source:** Trending topics from ClinicalTrials + emerging PubMed themes

**Steps:**
1. `mcp__Clinical_Trials__search_trials` — search for newly registered GI trials to surface hot topics
2. Claude API → identify top 1 opinion-worthy trend from trial data
3. Claude API → generate 600–900 word expert opinion piece with:
   - Strong position statement
   - Evidence citations (PubMed PMIDs)
   - Practical clinical takeaway
4. POST draft to `/wp-json/wp/v2/oped` with category `content-expert-opinions`

**Expected output:** 2 opinion pieces/month

---

### Pipeline 4: Infographic Generation (weekly)

**Cadence:** Weekly, tied to a top Clinical Review
**Source:** Extracted key statistics from Pipeline 2

**Steps:**
1. Extract 3–5 key data points from the week's top clinical review
2. `mcp__Canva__generate-design-structured` — generate infographic using SLA Health brand kit
3. `mcp__Canva__export-design` — export as PNG/PDF
4. Upload to WordPress Media Library
5. POST to `/wp-json/wp/v2/infographic` with category `content-infographic`

**Expected output:** 1 infographic/week

---

### Pipeline 5: Clinical Trial Monitoring (weekly digest)

**Cadence:** Weekly (Friday)
**Source:** ClinicalTrials.gov via MCP

**Steps:**
1. `mcp__Clinical_Trials__search_trials` — query gut health conditions, filter newly registered or recently updated
2. `mcp__Clinical_Trials__analyze_endpoints` — compare primary endpoints across similar trials
3. `mcp__Clinical_Trials__search_investigators` — surface key opinion leaders / active PIs
4. Claude API → generate "Trial Watch" digest (Tools & Resources post type)
5. POST draft to `/wp-json/wp/v2/whitepaper`

**Expected output:** 1 trial digest/week

---

## WordPress Plugins Required

| Plugin | Purpose | Priority |
|---|---|---|
| **Advanced Custom Fields (ACF)** | Expose `reading_level`, `pathway`, `source_doi` meta fields to REST API | Critical |
| **PublishPress / PublishPress Planner** | Editorial calendar, draft review workflow, role-based approvals | Critical |
| **Action Scheduler** (bundled with WooCommerce / standalone) | Reliable cron for daily/weekly pipeline triggers | Critical |
| **Rank Math SEO** | Auto-generate SEO title/meta for each post type via REST | High |
| **JWT Authentication for WP REST API** | Secure token auth for automation scripts | High |
| **Complianz** | Already installed — ensure compliance tagging for AI-generated content | Medium |
| **PublishPress Revisions** | Track AI draft vs. human-edited versions | Medium |

---

## Content Generation Prompts (Claude API)

### Healthcare News — System Prompt
```
You are a clinical content writer for SLA Health, a gastrointestinal health platform.
Given a PubMed article abstract and metadata, write a healthcare news summary.
Output three versions:
1. NOVICE (150 words, plain language, no jargon)
2. EDUCATED (250 words, informed patient / general practitioner level)
3. TECHNICAL (400 words, full clinical detail, cite DOI)

Format each version as JSON: { "reading_level": "novice|educated|technical", "title": "...", "content": "...", "key_takeaway": "..." }
Always include: source citation with DOI, publication date, journal name.
Never make therapeutic claims. Flag if study is preliminary.
```

### Clinical Review — System Prompt
```
You are a clinical researcher writing for SLA Health's practitioner audience.
Given a peer-reviewed paper abstract (and full text if available), write a structured clinical review.
Sections: Background | Study Design | Population | Interventions | Key Findings | Clinical Implications | Limitations | Bottom Line
Target reading level: Technical (clinician/researcher). Add a 100-word Educated summary at the top.
Include PMID and DOI. Word count: 600–900 words.
```

### Expert Opinion — System Prompt
```
You are a gastroenterology expert contributing an opinion piece to SLA Health.
Given a trending clinical topic or newly registered trial, write a 700-word opinion article.
Structure: Opening position statement | Evidence base (cite 2–3 PubMed sources) | Counter-arguments | Clinical implications | Conclusion
Tone: authoritative, evidence-based, not promotional.
Flag this content as "Expert Opinion — AI Assisted Draft" for editorial review.
```

---

## Implementation Phases

### Phase 1 — Foundation (Week 1–2)
- [ ] Install and configure required WordPress plugins (ACF, PublishPress, JWT Auth, Rank Math)
- [ ] Extend ACF fields for `reading_level`, `pathway_tag`, `source_doi`, `ai_generated` flag on all CPTs
- [ ] Create WordPress application password / JWT token for API access
- [ ] Build Python automation script skeleton with PubMed MCP + Claude API integration
- [ ] Test Pipeline 1 (Healthcare News) end-to-end in draft mode

### Phase 2 — Core Pipelines (Week 3–4)
- [ ] Deploy Pipeline 1 (Daily News) — schedule via Action Scheduler
- [ ] Deploy Pipeline 2 (Weekly Clinical Reviews)
- [ ] Set up PublishPress editorial workflow for AI drafts (requires human approval before publish)
- [ ] Configure Rank Math SEO auto-generation for each CPT

### Phase 3 — Enrichment (Month 2)
- [ ] Deploy Pipeline 3 (Expert Opinions)
- [ ] Deploy Pipeline 4 (Infographics via Canva MCP)
- [ ] Deploy Pipeline 5 (Clinical Trial Digest)
- [ ] Add Apollo.io CRM integration for practitioner outreach on new content

### Phase 4 — Scale & Optimise (Month 3+)
- [ ] A/B test reading-level variants for engagement
- [ ] Add ClinicalTrials investigator matching to surface guest contributor opportunities
- [ ] Build internal linking automation (Claude suggests related posts on publish)
- [ ] Explore podcast auto-generation (text-to-speech for Media Library CPT)

---

## Content Volume Targets

| Content Type | Manual (current) | Automated (target) |
|---|---|---|
| Healthcare News | ~0/week | 2/day (14/week) |
| Clinical Reviews | ~1/month | 2/week |
| Expert Opinions | ~1/month | 2/month |
| Infographics | ~1/month | 1/week |
| Trial Digests | 0 | 1/week |

---

## Key Risks & Mitigations

| Risk | Mitigation |
|---|---|
| AI hallucination in clinical content | Always cite source DOI; flag all AI drafts for mandatory editorial review before publish |
| PubMed rate limits | Use NCBI API key; cache results; respect 3 req/sec limit |
| WordPress REST API auth exposure | Use JWT tokens with short expiry; never expose credentials in client-side code |
| Duplicate content | Store published PMIDs in a tracked list; skip already-processed articles |
| Regulatory / disclaimer requirements | Add automatic disclaimer footer to all AI-generated posts: "This content is AI-assisted and subject to editorial review. Not medical advice." |

---

## Files To Build

```
/automation/
  pipeline_news.py          # Pipeline 1: Daily healthcare news
  pipeline_reviews.py       # Pipeline 2: Weekly clinical reviews
  pipeline_opinions.py      # Pipeline 3: Expert opinions
  pipeline_infographics.py  # Pipeline 4: Canva infographic generation
  pipeline_trials.py        # Pipeline 5: ClinicalTrials digest
  wp_client.py              # WordPress REST API client (JWT auth)
  pubmed_client.py          # PubMed MCP wrapper
  claude_client.py          # Claude API content generation
  scheduler.py              # Action Scheduler / cron entry points
  config.py                 # ENV-based configuration
  prompts/
    news_system.txt
    review_system.txt
    opinion_system.txt
  .env.example              # Template for WP_URL, WP_JWT_TOKEN, ANTHROPIC_API_KEY, NCBI_API_KEY
```

---

## Next Steps

1. Confirm WordPress admin access and create application password
2. Install Phase 1 plugins
3. Begin building `wp_client.py` and `pubmed_client.py`
4. Run first Pipeline 1 test with a real PubMed article
