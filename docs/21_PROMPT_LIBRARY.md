# AI Pulse

# 21_PROMPT_LIBRARY.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines every AI prompt used by AI Pulse.

Prompts are treated as production assets.

They must be:

-   Versioned
-   Tested
-   Documented
-   Reusable

Never hardcode prompts inside business logic.

------------------------------------------------------------------------

# Prompt Architecture

All prompts live under:

``` text
backend/
  prompts/
    news/
    papers/
    entities/
    ranking/
    digests/
    validation/
```

Every prompt contains:

-   Purpose
-   Inputs
-   Expected Output
-   JSON Schema
-   Failure Handling
-   Version

------------------------------------------------------------------------

# Prompt 1 --- News Summarization

## Purpose

Convert raw news into a concise educational summary.

## Inputs

-   Title
-   Source
-   Raw content
-   URL

## Output

``` json
{
  "summary": "",
  "why_it_matters": "",
  "reading_time": 2
}
```

Rules:

-   No hallucinations
-   Preserve facts
-   Maximum 150 words

------------------------------------------------------------------------

# Prompt 2 --- Research Paper Summary

Output:

-   Plain-English summary
-   Key contribution
-   Applications
-   Limitations
-   Difficulty

------------------------------------------------------------------------

# Prompt 3 --- Entity Extraction

Extract:

-   Companies
-   Models
-   Frameworks
-   Libraries
-   People
-   Datasets
-   Conferences

Return structured JSON only.

------------------------------------------------------------------------

# Prompt 4 --- Topic Classification

Assign one or more topics:

-   LLM
-   AI Agents
-   Robotics
-   Vision
-   Speech
-   MLOps
-   Research
-   Startups

------------------------------------------------------------------------

# Prompt 5 --- Importance Scoring

Return:

``` json
{
  "score": 0,
  "reason": ""
}
```

Factors:

-   Official source
-   Research impact
-   Community interest
-   Company significance
-   Freshness

------------------------------------------------------------------------

# Prompt 6 --- Related Content

Recommend:

-   News
-   Papers
-   GitHub
-   Companies
-   Models

------------------------------------------------------------------------

# Prompt 7 --- Daily Digest

Generate:

-   Top 10 stories
-   Balanced categories
-   Short introduction

------------------------------------------------------------------------

# Prompt 8 --- Weekly Digest

Generate:

-   Weekly recap
-   Major releases
-   Research highlights
-   Industry timeline

------------------------------------------------------------------------

# Prompt 9 --- Quality Validation

Verify:

-   Valid JSON
-   No empty fields
-   Source preserved
-   Summary quality
-   No unsupported claims

Reject malformed outputs.

------------------------------------------------------------------------

# Prompt Versioning

Every prompt includes:

-   id
-   version
-   created_at
-   author
-   changelog

Store prompts as Markdown alongside implementation.

------------------------------------------------------------------------

# Evaluation

Track:

-   Parse success rate
-   Hallucination rate
-   User feedback
-   Latency
-   Token usage

------------------------------------------------------------------------

# Engineering Rules

-   Prompts are code.
-   Review prompt changes.
-   Test before deployment.
-   Never silently modify production prompts.

------------------------------------------------------------------------

Next Suggested Document:

22_DATA_MODEL_REFERENCE.md
