# AI Pulse

# 09_AI_Pipeline.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

The AI Pipeline is the intelligence engine of AI Pulse.

It transforms raw collected content into structured, educational,
searchable knowledge.

Unlike a traditional news application, AI Pulse does not simply display
collected articles. Every item passes through multiple AI enrichment
stages before becoming visible to users.

------------------------------------------------------------------------

# Objectives

-   Explain AI news in simple language.
-   Reduce information overload.
-   Connect related knowledge.
-   Preserve links to official sources.
-   Generate consistent educational content.

------------------------------------------------------------------------

# End-to-End Pipeline

``` text
Collectors
(API + RSS + Scrapers)
        │
        ▼
Raw Content Store
        │
        ▼
Content Validation
        │
        ▼
Normalization
        │
        ▼
Duplicate Detection
        │
        ▼
Canonical Story Builder
        │
        ▼
AI Enrichment
        │
        ▼
Quality Validation
        │
        ▼
Database
        │
        ▼
Daily Feed
```

------------------------------------------------------------------------

# Stage 1 --- Validation

Verify:

-   Required fields
-   Reachable URL
-   Publish date
-   Supported language
-   Minimum content length

Invalid items are quarantined for review.

------------------------------------------------------------------------

# Stage 2 --- Normalization

Standardize:

-   Dates (UTC)
-   Company names
-   Model names
-   Categories
-   Source metadata
-   Author information

------------------------------------------------------------------------

# Stage 3 --- Duplicate Detection

Stories from multiple sources are merged into one canonical record.

Priority:

1.  Canonical URL
2.  Similar title
3.  Embedding similarity
4.  Publication timestamp

Store all source URLs for attribution.

------------------------------------------------------------------------

# Stage 4 --- AI Enrichment

Each canonical story generates:

-   Headline cleanup
-   Executive summary
-   Why it matters
-   Beginner explanation
-   Technical explanation
-   Difficulty level
-   Estimated reading time
-   Categories
-   Tags
-   Companies mentioned
-   Models mentioned
-   People mentioned
-   Related technologies

------------------------------------------------------------------------

# Stage 5 --- Educational Layer

Generate:

## Prerequisites

Example:

-   Transformers
-   Attention
-   Tokenization

## Learn Next

Recommend:

-   Papers
-   Documentation
-   Tutorials
-   GitHub repositories

------------------------------------------------------------------------

# Stage 6 --- Entity Extraction

Extract:

-   Companies
-   AI models
-   Frameworks
-   Datasets
-   Research topics
-   Conferences

These entities power search and recommendations.

------------------------------------------------------------------------

# Stage 7 --- Importance Scoring

Each story receives a score from 0--100.

Signals include:

-   Official announcement
-   Number of trusted sources
-   Community discussion
-   Research impact
-   Company importance
-   Freshness

Higher scores appear earlier in the feed.

------------------------------------------------------------------------

# Stage 8 --- Topic Classification

Supported topics:

-   LLMs
-   AI Agents
-   Robotics
-   Computer Vision
-   Speech
-   MLOps
-   Research
-   Open Source
-   Startups
-   Funding

Stories may belong to multiple topics.

------------------------------------------------------------------------

# Stage 9 --- Related Content

Automatically connect:

-   Related news
-   Related papers
-   Related GitHub repositories
-   Related companies
-   Related models

This creates a knowledge graph over time.

------------------------------------------------------------------------

# Stage 10 --- Digest Generation

Daily Digest

Generated every morning using:

-   Top importance score
-   Diversity across categories
-   Freshness

Weekly Digest

Generated every Sunday.

Includes:

-   Biggest releases
-   Most influential papers
-   Trending repositories
-   Company highlights

------------------------------------------------------------------------

# AI Models

Preferred:

-   Gemini Flash (primary)
-   Groq (fallback)

Prompts are versioned inside:

backend/prompts/

Never hardcode prompts in business logic.

------------------------------------------------------------------------

# Prompt Rules

The AI must:

-   Never hallucinate facts.
-   Preserve source attribution.
-   Use simple language.
-   Avoid marketing language.
-   Explain technical terms.

------------------------------------------------------------------------

# Quality Checks

Reject enrichment if:

-   Summary is empty.
-   Sources missing.
-   Output malformed.
-   Hallucination confidence high.

Fallback to deterministic summary where needed.

------------------------------------------------------------------------

# Outputs Stored

For every story persist:

-   Summary
-   Why it matters
-   Tags
-   Entities
-   Difficulty
-   Reading time
-   Importance score
-   Related content IDs

------------------------------------------------------------------------

# Future Enhancements

-   Semantic embeddings
-   Personalized ranking
-   User interest profiles
-   Multi-language summaries
-   Audio summaries
-   AI tutor conversations

------------------------------------------------------------------------

# Engineering Rules

-   AI never replaces source data.
-   Raw content is immutable.
-   Every generated field is traceable.
-   Prompt versions are stored.
-   AI failures must not block ingestion.

------------------------------------------------------------------------

Next document:

10_API_Specification.md
