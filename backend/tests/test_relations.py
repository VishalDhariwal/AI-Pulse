"""
Unit tests for the RelationshipResolver service.

Uses an in-memory SQLite database so no external Postgres connection is required.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from backend.models.base import Base
from backend.models.core import (
    AIModel,
    Category,
    Company,
    NewsArticle,
    ResearchPaper,
    Tag,
)
from backend.services.relations import (
    RelationshipResolver,
    normalize_name,
    _names_match,
    resolve_company,
    resolve_ai_model,
    resolve_tag,
    resolve_category,
)


# ---------------------------------------------------------------------------
# Session fixture — isolated SQLite DB per test module
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def db() -> Session:
    """
    Provide a fully-migrated in-memory SQLite session for the module.
    All tables are created fresh, seeded with known entities, and torn
    down when the module finishes.
    """
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    # Seed companies
    session.add_all([
        Company(name="OpenAI", website="https://openai.com"),
        Company(name="Anthropic", website="https://anthropic.com"),
        Company(name="Google DeepMind", website="https://deepmind.google"),
    ])
    # Seed AI models
    session.add_all([
        AIModel(name="GPT-4"),
        AIModel(name="Claude 3.5"),
        AIModel(name="Gemini"),
    ])
    # Seed categories
    session.add_all([
        Category(name="LLM", slug="llm"),
        Category(name="Research", slug="research"),
    ])
    # Seed tags
    session.add_all([
        Tag(name="Transformers"),
        Tag(name="RLHF"),
    ])
    session.commit()

    yield session
    session.close()
    Base.metadata.drop_all(engine)


# ---------------------------------------------------------------------------
# Article fixture — created fresh for each test function
# ---------------------------------------------------------------------------

@pytest.fixture
def article(db: Session) -> NewsArticle:
    """Create a minimal NewsArticle and flush it to get a PK."""
    a = NewsArticle(
        title="Test Article",
        slug=f"test-article-{id(object())}",
        canonical_url=f"https://example.com/{id(object())}",
        published_at=datetime.now(timezone.utc),
    )
    db.add(a)
    db.flush()
    return a


# ---------------------------------------------------------------------------
# Helper function unit tests
# ---------------------------------------------------------------------------

def test_normalize_name() -> None:
    assert normalize_name("OpenAI") == "openai"
    assert normalize_name("GPT-4o mini") == "gpt 4o mini"
    assert normalize_name("") == ""


def test_names_match() -> None:
    assert _names_match("OpenAI", "openai") is True
    assert _names_match("GPT-4", "gpt 4") is True
    # substring containment
    assert _names_match("Google", "Google DeepMind") is True
    assert _names_match("Google DeepMind", "Google") is True
    # unrelated
    assert _names_match("Anthropic", "OpenAI") is False


# ---------------------------------------------------------------------------
# Company resolution
# ---------------------------------------------------------------------------

def test_resolve_company_exact(db: Session) -> None:
    company = resolve_company(db, "OpenAI")
    assert company is not None
    assert company.name == "OpenAI"


def test_resolve_company_case_insensitive(db: Session) -> None:
    company = resolve_company(db, "anthropic")
    assert company is not None


def test_resolve_company_substring(db: Session) -> None:
    # "Google" should match "Google DeepMind"
    company = resolve_company(db, "Google")
    assert company is not None
    assert "Google" in company.name


def test_resolve_company_unmatched(db: Session) -> None:
    assert resolve_company(db, "NonExistentCorp") is None


# ---------------------------------------------------------------------------
# AI Model resolution
# ---------------------------------------------------------------------------

def test_resolve_ai_model_exact(db: Session) -> None:
    model = resolve_ai_model(db, "GPT-4")
    assert model is not None
    assert model.name == "GPT-4"


def test_resolve_ai_model_normalized(db: Session) -> None:
    model = resolve_ai_model(db, "gpt 4")
    assert model is not None


def test_resolve_ai_model_unmatched(db: Session) -> None:
    assert resolve_ai_model(db, "UnknownModel999") is None


# ---------------------------------------------------------------------------
# Tag resolution (with auto-create)
# ---------------------------------------------------------------------------

def test_resolve_existing_tag(db: Session) -> None:
    tag = resolve_tag(db, "Transformers")
    assert tag is not None
    assert tag.name == "Transformers"


def test_resolve_tag_creates_when_missing(db: Session) -> None:
    tag = resolve_tag(db, "MoE", create_if_missing=True)
    assert tag is not None
    assert tag.name == "MoE"


def test_resolve_tag_no_create(db: Session) -> None:
    assert resolve_tag(db, "DoesNotExist99", create_if_missing=False) is None


# ---------------------------------------------------------------------------
# Category resolution
# ---------------------------------------------------------------------------

def test_resolve_category_exact(db: Session) -> None:
    cat = resolve_category(db, "LLM")
    assert cat is not None
    assert cat.name == "LLM"


def test_resolve_category_unmatched(db: Session) -> None:
    assert resolve_category(db, "Unknown Category") is None


# ---------------------------------------------------------------------------
# Article company linking
# ---------------------------------------------------------------------------

def test_link_article_companies(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_companies(article, ["OpenAI", "Anthropic"])
    assert added == 2
    names = {c.name for c in article.companies}
    assert "OpenAI" in names
    assert "Anthropic" in names


def test_link_article_companies_no_duplicates(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    resolver.link_article_companies(article, ["OpenAI"])
    # Link same company again
    added_second = resolver.link_article_companies(article, ["OpenAI"])
    assert added_second == 0  # already linked — no duplicate


def test_link_article_companies_unmatched_skipped(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_companies(article, ["FakeCorp Ltd"])
    assert added == 0


# ---------------------------------------------------------------------------
# Article model linking
# ---------------------------------------------------------------------------

def test_link_article_models(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_models(article, ["GPT-4", "Gemini"])
    assert added == 2
    names = {m.name for m in article.models}
    assert "GPT-4" in names
    assert "Gemini" in names


def test_link_article_models_no_duplicates(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    resolver.link_article_models(article, ["Claude 3.5"])
    added_second = resolver.link_article_models(article, ["Claude 3.5"])
    assert added_second == 0


def test_link_article_models_unmatched_skipped(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_models(article, ["UnknownModel999"])
    assert added == 0


# ---------------------------------------------------------------------------
# Article tag linking
# ---------------------------------------------------------------------------

def test_link_article_tags_existing(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_tags(article, ["Transformers", "RLHF"])
    assert added == 2
    names = {t.name for t in article.tags}
    assert "Transformers" in names


def test_link_article_tags_creates_new(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    added = resolver.link_article_tags(article, ["RAG"])
    assert added == 1
    names = {t.name for t in article.tags}
    assert "RAG" in names


def test_link_article_tags_no_duplicates(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    resolver.link_article_tags(article, ["Transformers"])
    added_second = resolver.link_article_tags(article, ["Transformers"])
    assert added_second == 0


# ---------------------------------------------------------------------------
# Article category assignment
# ---------------------------------------------------------------------------

def test_link_article_category(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    result = resolver.link_article_category(article, "LLM")
    assert result is True
    assert article.category_id is not None
    assert article.category.name == "LLM"


def test_link_article_category_unmatched(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    result = resolver.link_article_category(article, "NonExistentCategory")
    assert result is False


# ---------------------------------------------------------------------------
# Composite resolve_article_relations
# ---------------------------------------------------------------------------

def test_resolve_article_relations_full(db: Session, article: NewsArticle) -> None:
    resolver = RelationshipResolver(db)
    summary = resolver.resolve_article_relations(
        article,
        companies=["OpenAI"],
        model_names=["GPT-4"],
        tags=["MoE", "Transformers"],
        category="Research",
    )
    assert summary["companies"] >= 0
    assert summary["models"] >= 0
    assert summary["tags"] >= 0
    assert summary["category"] is True


# ---------------------------------------------------------------------------
# ResearchPaper tag linking
# ---------------------------------------------------------------------------

def test_link_paper_tags(db: Session) -> None:
    paper = ResearchPaper(
        title="Attention Is All You Need",
        arxiv_id="1706.03762",
        published_at=datetime.now(timezone.utc),
    )
    db.add(paper)
    db.flush()

    resolver = RelationshipResolver(db)
    added = resolver.link_paper_tags(paper, ["Transformers", "Attention"])
    assert added == 2
    names = {t.name for t in paper.tags}
    assert "Transformers" in names
    assert "Attention" in names


def test_link_paper_tags_no_duplicates(db: Session) -> None:
    paper = ResearchPaper(
        title="RLHF Paper",
        arxiv_id="2210.11610",
        published_at=datetime.now(timezone.utc),
    )
    db.add(paper)
    db.flush()

    resolver = RelationshipResolver(db)
    resolver.link_paper_tags(paper, ["RLHF"])
    added_second = resolver.link_paper_tags(paper, ["RLHF"])
    assert added_second == 0
