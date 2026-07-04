"""
Unit tests for database session and SQLAlchemy models schema.
"""

from datetime import datetime, timezone, date
import uuid
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.models.base import Base
from backend.models.core import (
    User, Source, Category, Tag, NewsArticle, ResearchPaper,
    Company, AIModel, GitHubProject, Bookmark, DailyDigest,
    WeeklyDigest
)
from backend.models.staging import RawIngestedItem

# Use SQLite in-memory database for fast, isolated model validation testing
TEST_DATABASE_URL = "sqlite://"


def test_model_mappings() -> None:
    """
    Verify that all SQLAlchemy core models mapping properties compile
    successfully and allow standard CRUD operations on an in-memory database.
    """
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, class_=Session)
    session = SessionLocal()

    try:
        # 1. Create Source, Category, and Tag
        source = Source(name="OpenAI Blog", type="rss", url="https://openai.com/blog/rss")
        category = Category(name="LLM", slug="llm")
        tag = Tag(name="Reasoning")
        session.add_all([source, category, tag])
        session.commit()

        # 2. Create Company and Model
        company = Company(name="OpenAI", website="https://openai.com")
        session.add(company)
        session.commit()

        model = AIModel(name="GPT-4o", provider=company, release_date=date(2024, 5, 13))
        session.add(model)
        session.commit()

        # 3. Create NewsArticle with associations
        article = NewsArticle(
            title="GPT-4o Released",
            slug="gpt-4o-released",
            summary="A new flagship model by OpenAI.",
            canonical_url="https://openai.com/blog/gpt-4o",
            source=source,
            category=category,
            importance_score=95,
            published_at=datetime.now(timezone.utc)
        )
        article.tags.append(tag)
        article.companies.append(company)
        article.models.append(model)
        session.add(article)
        session.commit()

        # 4. Create User and Bookmark
        user_uuid = uuid.uuid4()
        user = User(id=user_uuid, email="student@example.com", name="AI Student")
        session.add(user)
        session.commit()

        bookmark = Bookmark(user=user, content_type="news", content_id=article.id)
        session.add(bookmark)
        session.commit()

        # 5. Assert database queries and relationships
        queried_article = session.query(NewsArticle).filter_by(slug="gpt-4o-released").first()
        assert queried_article is not None
        assert queried_article.title == "GPT-4o Released"
        assert queried_article.source.name == "OpenAI Blog"
        assert queried_article.category.name == "LLM"
        assert queried_article.tags[0].name == "Reasoning"
        assert queried_article.companies[0].name == "OpenAI"
        assert queried_article.models[0].name == "GPT-4o"
        assert len(user.bookmarks) == 1
        assert user.bookmarks[0].content_id == article.id

    finally:
        session.close()
        Base.metadata.drop_all(engine)
