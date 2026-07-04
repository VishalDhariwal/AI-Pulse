# AI Pulse

# 17_Testing.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the testing strategy for AI Pulse to ensure
reliability, correctness, and maintainability throughout development.

------------------------------------------------------------------------

# Testing Philosophy

-   Test early
-   Automate everything possible
-   Keep tests deterministic
-   Prefer fast feedback
-   Test behavior, not implementation details

------------------------------------------------------------------------

# Test Pyramid

## Unit Tests

Test:

-   Services
-   Utilities
-   AI helpers
-   Ranking logic
-   Deduplication

Frameworks:

-   pytest
-   pytest-asyncio

------------------------------------------------------------------------

## Integration Tests

Verify:

-   Database operations
-   Repository layer
-   API + Database interaction
-   Scheduler integration

------------------------------------------------------------------------

## API Tests

Validate:

-   Request schema
-   Response schema
-   Status codes
-   Authentication
-   Pagination
-   Filtering

------------------------------------------------------------------------

## Collector Tests

Each collector must test:

-   Fetch success
-   Retry behavior
-   Rate limiting
-   Invalid responses
-   Normalization output

Use mocked HTTP responses.

------------------------------------------------------------------------

## AI Pipeline Tests

Validate:

-   Prompt formatting
-   JSON parsing
-   Entity extraction
-   Fallback behavior
-   Duplicate detection
-   Importance scoring

------------------------------------------------------------------------

## Frontend Tests

Frameworks:

-   Vitest
-   React Testing Library

Test:

-   Components
-   Hooks
-   Loading states
-   Error states
-   User interactions

------------------------------------------------------------------------

## End-to-End Tests

Framework:

-   Playwright

Critical flows:

-   Browse feed
-   Search
-   Read article
-   Bookmark
-   Daily digest

------------------------------------------------------------------------

# Performance Testing

Targets:

-   API \<500ms
-   Search \<300ms
-   Homepage \<2s

------------------------------------------------------------------------

# Security Testing

Verify:

-   Authentication
-   Authorization
-   Input validation
-   XSS protection
-   SQL injection protection

------------------------------------------------------------------------

# CI Pipeline

Every pull request should:

1.  Run linting
2.  Run unit tests
3.  Run integration tests
4.  Build frontend
5.  Build backend

Deployment blocked if tests fail.

------------------------------------------------------------------------

# Coverage Goals

-   Services: \>90%
-   Repositories: \>90%
-   API: \>80%
-   Frontend: \>80%

------------------------------------------------------------------------

# Engineering Rules

-   Every bug requires a regression test.
-   New features require tests.
-   No failing tests on main branch.
-   Keep tests isolated and repeatable.

------------------------------------------------------------------------

Next:

18_Coding_Standards.md
