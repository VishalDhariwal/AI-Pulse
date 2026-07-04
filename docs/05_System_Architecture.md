# AI Pulse

# 05_System_Architecture.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the high-level architecture of AI Pulse. It
explains how data flows from external sources to the user interface and
establishes the engineering boundaries that every implementation must
follow.

------------------------------------------------------------------------

# Architectural Principles

-   Modular services
-   API-first design
-   Free-tier friendly
-   Horizontal scalability
-   Fault tolerance
-   Source attribution
-   AI enrichment as an independent pipeline

------------------------------------------------------------------------

# High-Level Architecture

``` text
External Sources
      │
      ▼
Collectors
(API + RSS + Scrapers)
      │
      ▼
Normalization
      │
      ▼
Deduplication
      │
      ▼
AI Enrichment
      │
      ▼
PostgreSQL
      │
      ▼
FastAPI
      │
      ▼
Next.js Frontend
```

------------------------------------------------------------------------

# Frontend

Technology

-   Next.js
-   TypeScript
-   Tailwind CSS
-   shadcn/ui
-   TanStack Query

Responsibilities

-   Rendering
-   Search
-   Bookmarks
-   Daily Digest
-   SEO
-   Responsive UI

------------------------------------------------------------------------

# Backend

Technology

-   FastAPI
-   SQLAlchemy
-   Alembic
-   APScheduler

Responsibilities

-   REST APIs
-   Authentication
-   Search
-   Feed generation
-   AI orchestration

------------------------------------------------------------------------

# Data Collection Layer

Three independent collectors:

## API Collectors

Examples:

-   arXiv
-   GitHub
-   Hacker News

## RSS Collectors

Examples:

-   OpenAI
-   Anthropic
-   Google DeepMind
-   Hugging Face

## Scraper Collectors

Examples:

-   TechCrunch AI
-   VentureBeat AI
-   Company blogs

Playwright should only be used when static HTML scraping fails.

------------------------------------------------------------------------

# Processing Pipeline

1.  Fetch
2.  Normalize
3.  Validate
4.  Deduplicate
5.  Rank
6.  AI Enrich
7.  Persist
8.  Publish

Each stage is isolated into its own service.

------------------------------------------------------------------------

# AI Enrichment

For every item generate:

-   Summary
-   Why it matters
-   Tags
-   Companies
-   Models
-   Topics
-   Difficulty
-   Reading time

------------------------------------------------------------------------

# Database Layer

Primary datastore:

PostgreSQL (Neon)

Future additions:

-   Redis (optional)
-   Meilisearch (optional)

------------------------------------------------------------------------

# Background Jobs

Scheduler intervals

-   News every 30 minutes
-   Papers every hour
-   GitHub every 6 hours
-   Daily digest every morning
-   Weekly digest every Sunday

------------------------------------------------------------------------

# API Layer

Responsibilities

-   Feed
-   Search
-   News
-   Papers
-   Companies
-   Models
-   Bookmarks
-   Digests

------------------------------------------------------------------------

# Error Handling

Every service should implement:

-   Retry
-   Timeout
-   Logging
-   Metrics
-   Graceful degradation

------------------------------------------------------------------------

# Logging

Structured logs

Include:

-   Source
-   Duration
-   Errors
-   Retry count

------------------------------------------------------------------------

# Deployment

Frontend

-   Vercel

Backend

-   Railway / Render

Database

-   Neon PostgreSQL

------------------------------------------------------------------------

# Future Scaling

When traffic grows:

-   Redis cache
-   Meilisearch
-   Worker queue
-   Object storage
-   CDN

Architecture should require minimal changes.

------------------------------------------------------------------------

# Folder Layout

``` text
backend/
  api/
  collectors/
    api/
    rss/
    scrapers/
  services/
  scheduler/
  ai/
  db/
  models/
  prompts/
  utils/

frontend/
  app/
  components/
  hooks/
  services/
  store/
```

------------------------------------------------------------------------

# Architecture Rules

-   Never bypass the enrichment pipeline.
-   Never scrape if an official API exists.
-   Never duplicate business logic.
-   Every collector must implement the same interface.
-   AI models should never directly access external sources.

------------------------------------------------------------------------

This architecture becomes the engineering contract for every future
implementation.

Next document:

06_Database_Design.md
