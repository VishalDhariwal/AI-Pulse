# 22_DATA_MODEL_REFERENCE.md

## Purpose

Defines the canonical data models shared across collectors, AI pipeline,
backend APIs and frontend.

### Core Models

-   Article
-   ResearchPaper
-   Company
-   AIModel
-   GitHubRepository
-   Source
-   Tag
-   Digest
-   User
-   Bookmark

For each model define: - Required fields - Optional fields - Validation
rules - Relationships - JSON example - Ownership - Lifecycle

Rule: Every service must use these canonical models.
