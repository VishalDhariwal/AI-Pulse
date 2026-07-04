"""
Core database models for AI Pulse mapping the normalized and staging schemas.
"""

from datetime import datetime, date, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID as UUID_TYPE
from sqlalchemy import (
    String, Text, Boolean, Integer, Date, DateTime, JSON, ForeignKey, Table, Column, UUID
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.models.base import Base, TimestampMixin

# Many-to-Many Association Tables
article_tags = Table(
    "article_tags",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
)

article_companies = Table(
    "article_companies",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), primary_key=True),
    Column("company_id", Integer, ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True)
)

article_models = Table(
    "article_models",
    Base.metadata,
    Column("article_id", Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), primary_key=True),
    Column("model_id", Integer, ForeignKey("ai_models.id", ondelete="CASCADE"), primary_key=True)
)

paper_tags = Table(
    "paper_tags",
    Base.metadata,
    Column("paper_id", Integer, ForeignKey("research_papers.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
)


class User(Base, TimestampMixin):
    """
    User model for profiles, preferences, and authentication logs.
    """
    __tablename__ = "users"

    id: Mapped[UUID_TYPE] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    bookmarks: Mapped[List["Bookmark"]] = relationship(
        "Bookmark", back_populates="user", cascade="all, delete-orphan"
    )


class Source(Base, TimestampMixin):
    """
    Ingestion sources catalog model defining feed routes and trust criteria.
    """
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # api, rss, scraper
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    articles: Mapped[List["NewsArticle"]] = relationship("NewsArticle", back_populates="source")
    raw_items: Mapped[List["RawIngestedItem"]] = relationship("RawIngestedItem", back_populates="source")


class Category(Base, TimestampMixin):
    """
    Static classification categories for organized browsing layouts.
    """
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    articles: Mapped[List["NewsArticle"]] = relationship("NewsArticle", back_populates="category")


class Tag(Base, TimestampMixin):
    """
    Flexible indexing taxonomy tags.
    """
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)


class NewsArticle(Base, TimestampMixin):
    """
    Enriched canonical news entries created by AI enrichment processes.
    """
    __tablename__ = "news_articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    slug: Mapped[str] = mapped_column(String(512), unique=True, index=True, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    why_it_matters: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    canonical_url: Mapped[str] = mapped_column(String(1024), unique=True, index=True, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    importance_score: Mapped[int] = mapped_column(Integer, default=0, index=True, nullable=False)
    reading_time: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    source: Mapped[Optional[Source]] = relationship("Source", back_populates="articles")
    category: Mapped[Optional[Category]] = relationship("Category", back_populates="articles")
    tags: Mapped[List[Tag]] = relationship("Tag", secondary=article_tags)
    companies: Mapped[List["Company"]] = relationship("Company", secondary=article_companies)
    models: Mapped[List["AIModel"]] = relationship("AIModel", secondary=article_models)


class ResearchPaper(Base, TimestampMixin):
    """
    Research papers summaries model tracking contributions and difficulty scales.
    """
    __tablename__ = "research_papers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    authors: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pdf_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    code_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    arxiv_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(50), default="Intermediate", nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    tags: Mapped[List[Tag]] = relationship("Tag", secondary=paper_tags)


class Company(Base, TimestampMixin):
    """
    Tech companies driving AI developments.
    """
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    models: Mapped[List["AIModel"]] = relationship("AIModel", back_populates="provider")


class AIModel(Base, TimestampMixin):
    """
    AI core releases (LLMs, reasoning systems) details list.
    """
    __tablename__ = "ai_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    provider_company_id: Mapped[Optional[int]] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    release_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    context_window: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    pricing_reference: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    provider: Mapped[Optional[Company]] = relationship("Company", back_populates="models")


class GitHubProject(Base, TimestampMixin):
    """
    Open-source repositories lists from collector pipelines.
    """
    __tablename__ = "github_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    owner: Mapped[str] = mapped_column(String(255), nullable=False)
    stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    language: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    repository_url: Mapped[str] = mapped_column(String(1024), nullable=False)


class Bookmark(Base):
    """
    User bookmark junction entries mapping saved items.
    """
    __tablename__ = "bookmarks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[UUID_TYPE] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)  # news, paper, model, repo
    content_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped[User] = relationship("User", back_populates="bookmarks")


class DailyDigest(Base, TimestampMixin):
    """
    Stored Morning digests records for historical querying logs.
    """
    __tablename__ = "daily_digests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    digest_date: Mapped[date] = mapped_column(Date, unique=True, index=True, nullable=False)
    content_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)


class WeeklyDigest(Base, TimestampMixin):
    """
    Sunday weekly highlight compilation logs.
    """
    __tablename__ = "weekly_digests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_label: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    content_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)



