# AI Pulse

# 20_ARCHITECTURE_DECISIONS.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document records the major Architecture Decision Records (ADRs) for
AI Pulse.

Every significant technical decision should be documented with:

-   Context
-   Decision
-   Alternatives
-   Consequences

This prevents future contributors from unknowingly reversing important
architectural choices.

------------------------------------------------------------------------

# ADR-001: Monorepo

## Context

Frontend and backend evolve together.

## Decision

Use a single Git repository containing:

-   frontend/
-   backend/
-   docs/

## Why

-   Easier versioning
-   Shared documentation
-   Unified CI/CD

------------------------------------------------------------------------

# ADR-002: FastAPI

## Decision

Backend uses FastAPI.

## Alternatives

-   Django
-   Flask
-   NestJS

## Reason

-   Excellent async support
-   Automatic OpenAPI generation
-   Strong typing
-   Easy integration with AI workflows

------------------------------------------------------------------------

# ADR-003: Next.js

## Decision

Frontend uses Next.js App Router.

## Why

-   Server rendering
-   SEO
-   Performance
-   Modern React ecosystem

------------------------------------------------------------------------

# ADR-004: PostgreSQL

## Decision

Use PostgreSQL as the primary datastore.

## Reason

-   ACID compliance
-   Full-text search
-   JSON support
-   Mature ecosystem

------------------------------------------------------------------------

# ADR-005: Hybrid Data Collection

## Decision

Collect data using:

1.  Official APIs
2.  RSS Feeds
3.  Trusted Scrapers

## Rule

Never scrape when an official API exists.

------------------------------------------------------------------------

# ADR-006: AI Enrichment Pipeline

## Decision

Never expose raw collected content directly.

Every item must pass through:

-   Validation
-   Normalization
-   Deduplication
-   AI enrichment

------------------------------------------------------------------------

# ADR-007: Service-Oriented Backend

Business logic lives in services.

Routers remain thin.

Repositories own SQL.

------------------------------------------------------------------------

# ADR-008: Prompt Versioning

AI prompts are stored as versioned files.

Never hardcode prompts inside services.

Benefits:

-   Easier evaluation
-   Rollback support
-   Prompt experimentation

------------------------------------------------------------------------

# ADR-009: Search Strategy

Phase 1

-   PostgreSQL Full-Text Search

Phase 2

-   Meilisearch

Phase 3

-   Hybrid semantic search

Reason:

Keep MVP free while allowing future scaling.

------------------------------------------------------------------------

# ADR-010: Deployment

Frontend

-   Vercel

Backend

-   Railway / Render

Database

-   Neon

Reason:

Reliable free tiers with straightforward deployment.

------------------------------------------------------------------------

# Decision Process

Every future ADR should include:

1.  Problem
2.  Constraints
3.  Options considered
4.  Final decision
5.  Trade-offs
6.  Date
7.  Author

------------------------------------------------------------------------

# Engineering Rule

Architecture decisions are intentional.

Do not change them without creating a new ADR explaining why the
previous decision no longer fits the product.

------------------------------------------------------------------------

Next Suggested Document:

21_PROMPT_LIBRARY.md
