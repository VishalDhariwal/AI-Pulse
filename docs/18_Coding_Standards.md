# AI Pulse

# 18_Coding_Standards.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document establishes the coding standards and engineering
conventions for AI Pulse. Every contributor and AI coding assistant must
follow these rules to keep the codebase consistent, maintainable, and
production-ready.

------------------------------------------------------------------------

# General Principles

-   Readability over cleverness
-   Simplicity over complexity
-   Composition over inheritance
-   Reusability over duplication
-   Explicit over implicit

------------------------------------------------------------------------

# Languages

Frontend: - TypeScript (strict mode)

Backend: - Python 3.12+

SQL: - PostgreSQL

------------------------------------------------------------------------

# Project Structure

Frontend and backend must follow the documented folder structures.

Never create new top-level folders without architectural approval.

------------------------------------------------------------------------

# Naming Conventions

## Files

-   kebab-case for frontend files
-   snake_case for Python modules

## Components

PascalCase

Example:

-   ArticleCard.tsx
-   SearchBar.tsx

## Variables

camelCase (TS)

snake_case (Python)

## Constants

UPPER_SNAKE_CASE

------------------------------------------------------------------------

# Functions

-   Keep functions focused.
-   Prefer pure functions.
-   One responsibility per function.
-   Document complex logic.

------------------------------------------------------------------------

# API Rules

-   RESTful endpoints
-   Versioned APIs
-   Typed request/response models
-   Consistent error responses

------------------------------------------------------------------------

# Database Rules

-   Use migrations only.
-   Never edit production schema manually.
-   Foreign keys where applicable.
-   Index frequently queried fields.

------------------------------------------------------------------------

# Logging

Never use print() in production.

Use structured logging.

Log:

-   errors
-   warnings
-   job execution
-   retries

------------------------------------------------------------------------

# Error Handling

Never swallow exceptions.

Return meaningful messages.

Log unexpected failures.

------------------------------------------------------------------------

# Git Workflow

-   Feature branch per task
-   Small commits
-   Descriptive commit messages
-   Pull requests required for main

Commit style:

-   feat:
-   fix:
-   docs:
-   refactor:
-   test:
-   chore:

------------------------------------------------------------------------

# Code Reviews

Every change should verify:

-   Correctness
-   Readability
-   Tests
-   Performance
-   Security

------------------------------------------------------------------------

# Documentation

Every public module should include:

-   Purpose
-   Inputs
-   Outputs

Complex algorithms require inline explanations.

------------------------------------------------------------------------

# AI Coding Rules

When using Claude or other assistants:

-   Never change architecture without approval.
-   Follow existing folder structure.
-   Avoid unnecessary dependencies.
-   Reuse existing services.
-   Generate tests with new features.

------------------------------------------------------------------------

# Performance

-   Avoid N+1 queries.
-   Cache expensive operations.
-   Lazy load where possible.
-   Measure before optimizing.

------------------------------------------------------------------------

# Security

-   Validate all inputs.
-   Escape outputs where needed.
-   Never expose secrets.
-   Store credentials in environment variables.

------------------------------------------------------------------------

# Engineering Rules

-   Main branch must always build.
-   No commented-out dead code.
-   Remove unused imports.
-   Prefer readability over micro-optimizations.

------------------------------------------------------------------------

Next:

19_Roadmap.md
