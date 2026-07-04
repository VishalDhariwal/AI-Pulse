# AI Pulse

# 08_Data_Collection.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document specifies how AI Pulse continuously collects AI-related
information from trusted sources using a hybrid ingestion architecture.

The collection layer is responsible for discovering content, validating
it, normalizing it into a common format, and delivering it to the AI
enrichment pipeline.

------------------------------------------------------------------------

# Design Principles

-   Official APIs first
-   RSS second
-   Web scraping only when necessary
-   Source attribution required
-   Idempotent collection
-   Fault tolerant
-   Easily extensible

------------------------------------------------------------------------

# Collection Architecture

``` text
Scheduler
    │
    ▼
+-----------------------------+
| API Collectors              |
| RSS Collectors              |
| Scraper Collectors          |
+-----------------------------+
            │
            ▼
Normalization Service
            │
            ▼
Validation
            │
            ▼
Deduplication
            │
            ▼
AI Enrichment Queue
            │
            ▼
PostgreSQL
```

------------------------------------------------------------------------

# Source Priority

## Tier 1 -- Official APIs

Examples:

-   arXiv API
-   GitHub API
-   Hacker News API

Preferred because they are structured and reliable.

------------------------------------------------------------------------

## Tier 2 -- RSS

Examples:

-   OpenAI Blog
-   Anthropic
-   Google DeepMind
-   Hugging Face
-   NVIDIA
-   Microsoft AI

------------------------------------------------------------------------

## Tier 3 -- Trusted Scrapers

Only when no API/RSS exists.

Examples:

-   TechCrunch AI
-   VentureBeat AI
-   Company engineering blogs

Use `requests + BeautifulSoup` first.

Use Playwright only for JavaScript-rendered pages.

------------------------------------------------------------------------

# Collector Interface

Every collector must implement:

-   fetch()
-   normalize()
-   validate()

Output must match the canonical content schema.

------------------------------------------------------------------------

# Canonical Content Schema

Each collected item contains:

-   source
-   source_type
-   title
-   description
-   url
-   image_url
-   published_at
-   author
-   category
-   raw_content
-   metadata

------------------------------------------------------------------------

# Normalization

Normalize:

-   dates (UTC)
-   URLs
-   categories
-   company names
-   model names

------------------------------------------------------------------------

# Validation

Reject items when:

-   title missing
-   URL invalid
-   duplicate URL
-   unsupported language
-   empty content

------------------------------------------------------------------------

# Deduplication

Duplicate checks use:

1.  Canonical URL
2.  Title similarity
3.  Content similarity
4.  Publication time

Multiple sources may point to one canonical article.

------------------------------------------------------------------------

# Scheduling

Recommended intervals:

-   Breaking news: every 30 min
-   RSS: every hour
-   GitHub: every 6 hours
-   Research papers: hourly

------------------------------------------------------------------------

# Retry Policy

-   Exponential backoff
-   Maximum 3 retries
-   Log every failure

------------------------------------------------------------------------

# Rate Limiting

Collectors respect source limits.

Never aggressively scrape websites.

------------------------------------------------------------------------

# Monitoring

Track:

-   successful runs
-   failed runs
-   new items
-   duplicate rate
-   average duration

------------------------------------------------------------------------

# Security

-   Respect robots.txt where applicable.
-   Store only public content.
-   Always preserve source URLs.

------------------------------------------------------------------------

# Extensibility

Adding a new source requires:

1.  Create collector
2.  Register collector
3.  Add scheduler entry
4.  No existing collector changes

------------------------------------------------------------------------

# Engineering Rules

-   Never scrape when an official API exists.
-   Never modify raw collected content.
-   AI processing starts only after validation.
-   Collectors must be independent modules.

------------------------------------------------------------------------

Next document:

09_AI_Pipeline.md
