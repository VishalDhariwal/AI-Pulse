# AI Pulse

# 16_Deployment.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines how AI Pulse is deployed from local development to
a production environment while remaining within free-tier limits for the
MVP.

------------------------------------------------------------------------

# Deployment Goals

-   Low cost
-   Easy setup
-   Automated deployments
-   Scalable architecture
-   Minimal maintenance

------------------------------------------------------------------------

# MVP Infrastructure

Frontend: - Vercel

Backend: - Railway (preferred) - Render (alternative)

Database: - Neon PostgreSQL

Version Control: - GitHub

CI/CD: - GitHub Actions

------------------------------------------------------------------------

# Deployment Architecture

``` text
Developer
    │
    ▼
GitHub Repository
    │
    ├─────────────┐
    ▼             ▼
GitHub Actions  Vercel
    │             │
    ▼             ▼
Railway/Render  Frontend
        │
        ▼
Neon PostgreSQL
```

------------------------------------------------------------------------

# Environment Variables

Frontend:

-   NEXT_PUBLIC_API_URL

Backend:

-   DATABASE_URL
-   GEMINI_API_KEY
-   GROQ_API_KEY
-   SECRET_KEY
-   ENVIRONMENT

Never commit secrets.

------------------------------------------------------------------------

# CI/CD Pipeline

On every push to main:

1.  Run tests
2.  Build frontend
3.  Build backend
4.  Deploy frontend
5.  Deploy backend

------------------------------------------------------------------------

# Database

Use Alembic migrations.

Deployment steps:

-   Backup (future)
-   Apply migrations
-   Verify schema

------------------------------------------------------------------------

# Monitoring

Track:

-   API uptime
-   Collector failures
-   Scheduler health
-   Database connectivity
-   AI provider availability

Future:

-   Better Stack
-   Grafana

------------------------------------------------------------------------

# Logging

Store:

-   API logs
-   Scheduler logs
-   Collector logs
-   AI pipeline logs

------------------------------------------------------------------------

# Scaling Strategy

Phase 1: - Single backend instance

Phase 2: - Multiple workers - Redis cache

Phase 3: - Queue workers - CDN - Object storage

------------------------------------------------------------------------

# Rollback

Every deployment should allow:

-   Previous frontend restore
-   Previous backend release
-   Database migration rollback

------------------------------------------------------------------------

# Security

-   HTTPS everywhere
-   Secure headers
-   Environment secrets
-   Rate limiting
-   Dependency updates

------------------------------------------------------------------------

# Backup Strategy

-   Database snapshots (future)
-   Export digests
-   Preserve source metadata

------------------------------------------------------------------------

# Engineering Rules

-   Infrastructure as code where possible.
-   Zero manual production changes.
-   Every deployment must be reproducible.
-   Keep MVP within free-tier limits.

------------------------------------------------------------------------

Next:

17_Testing.md
