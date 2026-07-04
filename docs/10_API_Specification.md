# AI Pulse

# 10_API_Specification.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the REST API contract between the frontend and
backend.

All endpoints return JSON.

Base URL:

    /api/v1

------------------------------------------------------------------------

# API Principles

-   RESTful
-   Versioned
-   Stateless
-   Predictable
-   Pagination by default
-   Consistent error format

------------------------------------------------------------------------

# Authentication

MVP:

Public read APIs

Protected:

-   Bookmarks
-   Profile
-   Preferences

Future:

JWT / Clerk.

------------------------------------------------------------------------

# Response Format

Successful response

``` json
{
  "success": true,
  "data": {},
  "meta": {}
}
```

Error response

``` json
{
  "success": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found"
  }
}
```

------------------------------------------------------------------------

# News APIs

## GET /news

Returns latest news feed.

Query:

-   page
-   limit
-   category
-   company
-   model
-   search

------------------------------------------------------------------------

## GET /news/{id}

Returns enriched article.

Includes:

-   summary
-   why_it_matters
-   related papers
-   related repositories
-   source list

------------------------------------------------------------------------

# Papers

GET /papers

GET /papers/{id}

------------------------------------------------------------------------

# Models

GET /models

GET /models/{id}

------------------------------------------------------------------------

# Companies

GET /companies

GET /companies/{id}

------------------------------------------------------------------------

# GitHub

GET /repositories

GET /repositories/{id}

------------------------------------------------------------------------

# Search

GET /search

Parameters

-   q
-   category
-   sort
-   page

Returns unified search across:

-   news
-   papers
-   companies
-   models
-   repositories

------------------------------------------------------------------------

# Daily Digest

GET /digests/daily

Returns today's digest.

------------------------------------------------------------------------

# Weekly Digest

GET /digests/weekly

Returns latest weekly digest.

------------------------------------------------------------------------

# Bookmarks

POST /bookmarks

GET /bookmarks

DELETE /bookmarks/{id}

Authentication required.

------------------------------------------------------------------------

# Preferences (Future)

GET /preferences

PATCH /preferences

------------------------------------------------------------------------

# Health

GET /health

Returns:

-   database
-   scheduler
-   collectors
-   AI provider

------------------------------------------------------------------------

# Admin APIs

POST /admin/collect

POST /admin/rebuild-digest

POST /admin/reprocess/{id}

Protected.

------------------------------------------------------------------------

# Pagination

``` json
{
 "page":1,
 "limit":20,
 "total":325
}
```

------------------------------------------------------------------------

# HTTP Status Codes

200 Success

201 Created

400 Bad Request

401 Unauthorized

403 Forbidden

404 Not Found

409 Conflict

422 Validation Error

429 Rate Limited

500 Internal Error

------------------------------------------------------------------------

# Versioning

All breaking changes require:

    /api/v2

------------------------------------------------------------------------

# Rules

-   Never expose internal database IDs unnecessarily.
-   Validate every request.
-   Paginate list endpoints.
-   Document every endpoint with OpenAPI.

------------------------------------------------------------------------

Next:

11_Frontend_Architecture.md
