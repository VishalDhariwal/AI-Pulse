# AI Pulse

# 06_Database_Design.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the logical database architecture for AI Pulse.

The database must support: - AI news - Research papers - Companies -
Models - GitHub repositories - Digests - User personalization

PostgreSQL is the primary database.

------------------------------------------------------------------------

# Design Principles

-   Normalize core entities.
-   Avoid duplicated content.
-   Support future personalization.
-   Store AI-enriched metadata.
-   Keep raw source data for auditing.

------------------------------------------------------------------------

# Core Entities

1.  users
2.  news_articles
3.  research_papers
4.  companies
5.  ai_models
6.  github_projects
7.  sources
8.  categories
9.  tags
10. bookmarks
11. daily_digests
12. weekly_digests

------------------------------------------------------------------------

# users

Fields

-   id (UUID)
-   email
-   name
-   avatar_url
-   created_at
-   updated_at

Future

-   preferences
-   onboarding_completed
-   streak_count

------------------------------------------------------------------------

# news_articles

Fields

-   id
-   title
-   slug
-   summary
-   why_it_matters
-   content
-   canonical_url
-   image_url
-   source_id
-   importance_score
-   reading_time
-   published_at
-   created_at

Relationships

Many-to-many:

-   tags
-   companies
-   models

------------------------------------------------------------------------

# research_papers

Fields

-   id
-   title
-   abstract
-   ai_summary
-   authors
-   pdf_url
-   code_url
-   arxiv_id
-   difficulty
-   published_at

------------------------------------------------------------------------

# companies

Examples

-   OpenAI
-   Anthropic
-   Google DeepMind
-   Meta
-   NVIDIA

Fields

-   id
-   name
-   description
-   website
-   logo_url

------------------------------------------------------------------------

# ai_models

Examples

-   GPT
-   Claude
-   Gemini
-   Llama
-   DeepSeek

Fields

-   id
-   name
-   provider_company
-   release_date
-   context_window
-   pricing_reference

------------------------------------------------------------------------

# github_projects

Fields

-   id
-   repository
-   owner
-   stars
-   language
-   summary
-   repository_url

------------------------------------------------------------------------

# categories

Examples

-   LLM
-   Agents
-   Vision
-   Robotics
-   Speech
-   Funding

------------------------------------------------------------------------

# tags

Flexible taxonomy.

Examples

-   RAG
-   MoE
-   RLHF
-   MCP
-   Transformers

------------------------------------------------------------------------

# bookmarks

Fields

-   id
-   user_id
-   content_type
-   content_id
-   created_at

------------------------------------------------------------------------

# digests

daily_digests

-   id
-   digest_date
-   content_json

weekly_digests

-   id
-   week_label
-   content_json

------------------------------------------------------------------------

# Junction Tables

-   article_tags
-   article_companies
-   article_models
-   paper_tags

------------------------------------------------------------------------

# Index Strategy

Create indexes on:

-   published_at
-   importance_score
-   slug
-   source_id
-   category_id
-   company_id
-   model_id

Use GIN indexes for PostgreSQL full-text search.

------------------------------------------------------------------------

# Soft Delete

Future support:

deleted_at

Never permanently remove production content.

------------------------------------------------------------------------

# Audit Fields

Every table should include:

-   created_at
-   updated_at

Critical tables may also include:

-   created_by
-   updated_by

------------------------------------------------------------------------

# Migration Strategy

Use Alembic.

Each schema change:

-   one migration
-   reversible
-   reviewed

------------------------------------------------------------------------

# Future Expansion

Planned entities:

-   notifications
-   learning_paths
-   user_preferences
-   achievements
-   reading_history
-   semantic_embeddings

Current schema should not prevent future additions.

------------------------------------------------------------------------

# Database Rules

-   Never duplicate articles.
-   Store canonical URLs.
-   Preserve raw content.
-   AI summaries are generated fields.
-   Foreign keys required wherever applicable.

------------------------------------------------------------------------

Next document:

07_Backend_Architecture.md
