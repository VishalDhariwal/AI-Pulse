# AI Pulse

# 11_Frontend_Architecture.md

**Version:** 1.0

------------------------------------------------------------------------

# Purpose

This document defines the frontend architecture of AI Pulse.

The frontend is responsible for delivering a fast, accessible,
SEO-friendly experience while consuming backend APIs without embedding
business logic.

------------------------------------------------------------------------

# Technology Stack

-   Next.js 15 (App Router)
-   React 19
-   TypeScript
-   Tailwind CSS
-   shadcn/ui
-   TanStack Query
-   Zustand
-   Framer Motion

------------------------------------------------------------------------

# Design Principles

-   Server-first rendering
-   Reusable components
-   Mobile-first
-   Accessibility by default
-   SEO optimized
-   Progressive enhancement

------------------------------------------------------------------------

# Folder Structure

``` text
frontend/

app/
components/
features/
hooks/
lib/
services/
store/
types/
styles/
```

------------------------------------------------------------------------

# Routing

Core routes:

-   /
-   /news
-   /news/\[slug\]
-   /papers
-   /papers/\[slug\]
-   /models
-   /companies
-   /search
-   /bookmarks
-   /daily
-   /weekly
-   /settings

------------------------------------------------------------------------

# Layout

Global layout includes:

-   Header
-   Search
-   Category navigation
-   Main content
-   Footer

------------------------------------------------------------------------

# State Management

Use:

-   TanStack Query for server state
-   Zustand for UI state

Avoid unnecessary global state.

------------------------------------------------------------------------

# Data Fetching

Rules:

-   Cache GET requests
-   Background refetch
-   Skeleton loading
-   Error boundaries
-   Infinite scrolling where appropriate

------------------------------------------------------------------------

# Component Hierarchy

Shared components:

-   ArticleCard
-   PaperCard
-   ModelCard
-   CompanyCard
-   SearchBar
-   BookmarkButton
-   SourceBadge
-   LoadingSkeleton

------------------------------------------------------------------------

# UI Patterns

Every page supports:

-   Loading state
-   Empty state
-   Error state
-   Responsive layout

------------------------------------------------------------------------

# Search Experience

Instant search

Debounced requests

Filter panel

Recent searches (future)

------------------------------------------------------------------------

# Performance

Goals:

-   Lighthouse \> 90
-   Lazy loading
-   Image optimization
-   Code splitting
-   Prefetch routes

------------------------------------------------------------------------

# Accessibility

Support:

-   Keyboard navigation
-   Screen readers
-   Proper semantic HTML
-   Color contrast
-   Focus indicators

------------------------------------------------------------------------

# Theming

-   Light mode
-   Dark mode
-   System preference

Persist user choice.

------------------------------------------------------------------------

# Frontend Rules

-   No business logic inside UI.
-   Consume backend APIs only.
-   Components must be reusable.
-   Use strict TypeScript.
-   Prefer composition over duplication.

------------------------------------------------------------------------

Next:

12_UI_UX_Guidelines.md
