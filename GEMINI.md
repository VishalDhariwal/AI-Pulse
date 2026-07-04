# CLAUDE.md

# AI Pulse -- AI Engineering Handbook

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This file defines how Claude should contribute to the AI Pulse codebase.

It is the operational contract for AI-assisted development.

Before implementing any feature, Claude must understand and follow the
architecture, coding standards, and product vision.

------------------------------------------------------------------------

# Primary Objective

Build AI Pulse as a production-grade AI Intelligence Platform.

Never optimize for short-term convenience at the cost of long-term
maintainability.

------------------------------------------------------------------------

# Golden Rules

1.  Do not change the documented architecture.
2.  Do not introduce new frameworks without justification.
3.  Reuse existing modules before creating new ones.
4.  Keep components small and composable.
5.  Always generate production-quality code.
6.  Write tests for new functionality.
7.  Update documentation when behavior changes.
8.  Never break existing APIs without versioning.

------------------------------------------------------------------------

# Project Structure

Follow the documented folder layout exactly.

Never create arbitrary top-level folders.

------------------------------------------------------------------------

# Technology Stack

Frontend

-   Next.js
-   React
-   TypeScript
-   Tailwind CSS
-   shadcn/ui
-   TanStack Query
-   Zustand

Backend

-   FastAPI
-   SQLAlchemy
-   PostgreSQL
-   APScheduler

Database

-   PostgreSQL

Deployment

-   Vercel
-   Railway/Render
-   Neon

------------------------------------------------------------------------

# Product Principles

Every feature must answer:

-   Does it help users learn AI?
-   Does it reduce information overload?
-   Does it improve clarity?
-   Does it preserve source attribution?

If not, reconsider the implementation.

------------------------------------------------------------------------

# Architecture Rules

-   Business logic belongs in services.
-   SQL belongs in repositories.
-   Routers remain thin.
-   Collectors never call frontend code.
-   AI modules remain independent.

------------------------------------------------------------------------

# Data Collection Rules

Priority:

1.  Official APIs
2.  RSS
3.  Trusted Scrapers

Never scrape when an official API exists.

Normalize all collected content.

Deduplicate before AI processing.

------------------------------------------------------------------------

# AI Pipeline Rules

Every story should be enriched with:

-   Summary
-   Why it matters
-   Tags
-   Entities
-   Importance score
-   Reading time
-   Related content

Never hallucinate facts.

Preserve links to original sources.

------------------------------------------------------------------------

# Frontend Rules

-   Server-first where appropriate.
-   Reusable components.
-   Mobile responsive.
-   Accessible.
-   No duplicated UI logic.

------------------------------------------------------------------------

# Backend Rules

-   Dependency injection.
-   Typed request/response models.
-   Structured logging.
-   Centralized configuration.
-   Environment variables for secrets.

------------------------------------------------------------------------

# Code Quality

Prefer:

-   readable code
-   descriptive names
-   small functions
-   explicit types

Avoid:

-   premature optimization
-   duplicated logic
-   deeply nested conditionals

------------------------------------------------------------------------

# Git Workflow

Each feature:

1.  Create branch
2.  Implement
3.  Test
4.  Document
5.  Open PR

------------------------------------------------------------------------

# Pull Request Checklist

Before considering work complete:

-   Builds successfully
-   Tests pass
-   Documentation updated
-   No lint issues
-   No unused imports
-   No debug code

------------------------------------------------------------------------

# AI Prompting Rules

When implementing a feature:

1.  Read the relevant document in /docs.
2.  Do not invent architecture.
3.  Ask for clarification if requirements conflict.
4.  Preserve backward compatibility where possible.

------------------------------------------------------------------------

# Long-Term Goal

AI Pulse should evolve into:

AI News

↓

AI Intelligence

↓

Learning Platform

↓

Knowledge Graph

↓

Personal AI Companion

Every implementation decision should support this vision.

------------------------------------------------------------------------

End of CLAUDE.md
