# AI Pulse

# 07_Backend_Architecture.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the backend architecture for AI Pulse.

The backend is responsible for:

-   Data collection orchestration
-   AI enrichment
-   Search
-   Feed generation
-   User management
-   Background jobs
-   REST APIs

Technology Stack:

-   FastAPI
-   SQLAlchemy
-   PostgreSQL
-   APScheduler
-   Pydantic v2

------------------------------------------------------------------------

# Architectural Principles

-   Service-oriented modules
-   Thin API routers
-   Business logic in services
-   Repository pattern for database access
-   Dependency injection
-   Stateless API servers

------------------------------------------------------------------------

# Folder Structure

``` text
backend/

api/
    news.py
    papers.py
    models.py
    companies.py
    search.py
    bookmarks.py
    digest.py

services/
    news_service.py
    paper_service.py
    search_service.py
    digest_service.py

collectors/
    api/
    rss/
    scrapers/

repositories/
    news_repository.py
    paper_repository.py

ai/
    summarizer.py
    tagger.py
    entity_extractor.py

scheduler/

db/

models/

schemas/

utils/
```

------------------------------------------------------------------------

# Layer Responsibilities

## API Layer

Responsibilities:

-   Request validation
-   Authentication
-   Response formatting
-   Error handling

Routers must never contain business logic.

------------------------------------------------------------------------

## Service Layer

Handles:

-   Feed generation
-   Search orchestration
-   AI processing coordination
-   Bookmark logic
-   Digest generation

------------------------------------------------------------------------

## Repository Layer

Responsibilities:

-   Database CRUD
-   Pagination
-   Transactions
-   Query optimization

No SQL should appear inside services.

------------------------------------------------------------------------

## AI Layer

Modules:

-   Summarizer
-   Importance scorer
-   Tag generator
-   Entity extractor
-   Recommendation builder

Each module is independent.

------------------------------------------------------------------------

## Collector Layer

Responsibilities:

-   Fetch external data
-   Normalize format
-   Validate records

Collectors never write directly to the frontend.

------------------------------------------------------------------------

# API Request Flow

Client

↓

FastAPI Router

↓

Service

↓

Repository

↓

PostgreSQL

↓

Response DTO

↓

Frontend

------------------------------------------------------------------------

# Background Job Flow

Scheduler

↓

Collector

↓

Normalizer

↓

Deduplicator

↓

AI Pipeline

↓

Database

↓

Feed APIs

------------------------------------------------------------------------

# Error Handling

Use global exception handlers.

Return consistent JSON:

-   message
-   code
-   details
-   timestamp

------------------------------------------------------------------------

# Validation

Pydantic validates:

-   Requests
-   Responses
-   Internal DTOs

------------------------------------------------------------------------

# Configuration

Environment variables:

-   Database URL
-   AI API keys
-   Scheduler settings
-   Feature flags

Never hardcode secrets.

------------------------------------------------------------------------

# Logging

Structured logging required.

Log:

-   execution time
-   source
-   endpoint
-   errors
-   retries

------------------------------------------------------------------------

# Testing Strategy

-   Unit tests
-   Integration tests
-   API tests

Collectors should support mock responses.

------------------------------------------------------------------------

# Scalability

Future-ready for:

-   Multiple workers
-   Queue system
-   Redis cache
-   Object storage
-   Horizontal API scaling

------------------------------------------------------------------------

# Backend Rules

-   Routers stay thin.
-   Services own business logic.
-   Repositories own SQL.
-   Collectors never call AI directly.
-   AI layer never accesses HTTP requests.

------------------------------------------------------------------------

Next document:

08_Data_Collection.md
