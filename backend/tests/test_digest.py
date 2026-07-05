"""
Unit tests for the DigestService.

Uses an in-memory SQLite database for persistence tests and mocked AIClient
for all AI generation tests.
"""

from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch
from typing import Any, Dict, List

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from backend.models.base import Base
from backend.models.core import DailyDigest, WeeklyDigest
from backend.services.digest import (
    DigestService,
    DigestResult,
    _rank_articles,
    _group_by_category,
    _extract_trending,
    _format_articles_text,
    _validate_schema,
    DAILY_REQUIRED_FIELDS,
    WEEKLY_REQUIRED_FIELDS,
    DAILY_TOP_N,
)
from backend.ai.client import LLMServiceError, JSONParsingError


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def db() -> Session:
    """In-memory SQLite session for persistence tests."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


def _make_article(
    title: str,
    importance_score: int,
    source: str = "TestSource",
    companies: List[str] = None,
    ai_models: List[str] = None,
    topics: List[str] = None,
    summary: str = "Test summary.",
    url: str = "https://example.com/article",
) -> Dict[str, Any]:
    return {
        "title": title,
        "url": url,
        "source": source,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "importance_score": importance_score,
        "summary": summary,
        "companies": companies or [],
        "ai_models": ai_models or [],
        "topics": topics or ["LLM"],
    }


SAMPLE_ARTICLES = [
    _make_article("GPT-5 Released", 95, companies=["OpenAI"], ai_models=["GPT-5"], topics=["LLM"]),
    _make_article("Claude 4 Announced", 88, companies=["Anthropic"], ai_models=["Claude 4"], topics=["LLM"]),
    _make_article("New arXiv Paper on MoE", 72, topics=["Research"]),
    _make_article("Llama 4 Open Source", 80, companies=["Meta"], ai_models=["Llama 4"], topics=["Open Source"]),
    _make_article("NVIDIA H200 Launch", 65, companies=["NVIDIA"], topics=["MLOps"]),
]

MOCK_DAILY_RESPONSE = {
    "title": "AI Pulse Daily — July 4, 2026",
    "introduction": "A packed day in AI with OpenAI and Anthropic making major announcements.",
    "highlights": [
        {"rank": 1, "title": "GPT-5 Released", "summary": "OpenAI released GPT-5.", "importance_score": 95, "source": "OpenAI", "url": "https://openai.com"}
    ],
    "trending_companies": ["OpenAI", "Anthropic"],
    "trending_models": ["GPT-5", "Claude 4"],
    "research_highlights": [
        {"title": "MoE Scaling Laws", "summary": "Researchers found MoE models scale more efficiently."}
    ],
    "closing_summary": "Tomorrow looks set to continue the AI release cycle.",
}

MOCK_WEEKLY_RESPONSE = {
    "title": "AI Pulse Weekly — Week of June 30, 2026",
    "week_label": "2026-W27",
    "date_range": "June 30 – July 6, 2026",
    "introduction": "A landmark week as two frontier models were announced.",
    "major_releases": [
        {"title": "GPT-5 Released", "summary": "OpenAI's most capable model.", "importance_score": 95, "source": "OpenAI", "url": "https://openai.com"}
    ],
    "research_highlights": [
        {"title": "MoE Scaling Laws", "summary": "Efficiency breakthrough.", "source": "arXiv", "url": "https://arxiv.org"}
    ],
    "trending_companies": ["OpenAI", "Anthropic", "Meta"],
    "trending_models": ["GPT-5", "Claude 4", "Llama 4"],
    "industry_themes": ["Frontier model competition is intensifying.", "Open source models are closing the gap."],
    "company_highlights": [
        {"company": "OpenAI", "summary": "Launched GPT-5 with strong benchmark performance."}
    ],
    "closing_summary": "Next week, expect developer reactions and benchmark deep-dives.",
}


# ---------------------------------------------------------------------------
# Helper function unit tests
# ---------------------------------------------------------------------------

def test_rank_articles_by_importance() -> None:
    """Verify articles are sorted descending by importance_score and capped at top_n."""
    ranked = _rank_articles(SAMPLE_ARTICLES, top_n=3)
    assert len(ranked) == 3
    # First should be highest score
    assert ranked[0]["importance_score"] == 95
    assert ranked[1]["importance_score"] == 88
    assert ranked[2]["importance_score"] == 80


def test_rank_articles_respects_top_n() -> None:
    """Verify ranking never exceeds top_n."""
    ranked = _rank_articles(SAMPLE_ARTICLES, top_n=2)
    assert len(ranked) == 2


def test_rank_articles_empty() -> None:
    """Verify empty input returns empty output without error."""
    assert _rank_articles([], top_n=10) == []


def test_group_by_category() -> None:
    """Verify articles are grouped into the correct topic buckets."""
    groups = _group_by_category(SAMPLE_ARTICLES)
    assert "LLM" in groups
    assert "Research" in groups
    assert "Open Source" in groups
    assert len(groups["LLM"]) == 2  # GPT-5 + Claude


def test_extract_trending_companies() -> None:
    """Verify trending extraction returns most frequent companies."""
    trending = _extract_trending(SAMPLE_ARTICLES, "companies", top_n=3)
    # All companies appear once — should return up to 3
    assert len(trending) <= 3
    assert isinstance(trending, list)


def test_extract_trending_with_repeats() -> None:
    """Verify trending extraction correctly counts frequencies."""
    articles = [
        _make_article("A", 90, companies=["OpenAI"]),
        _make_article("B", 80, companies=["OpenAI", "Anthropic"]),
        _make_article("C", 70, companies=["Anthropic"]),
    ]
    trending = _extract_trending(articles, "companies", top_n=2)
    # OpenAI appears twice, Anthropic twice — order may vary but both should be top
    assert set(trending) == {"OpenAI", "Anthropic"}


def test_format_articles_text() -> None:
    """Verify articles_text output is non-empty and contains article titles."""
    text = _format_articles_text(SAMPLE_ARTICLES[:2])
    assert "GPT-5 Released" in text
    assert "Claude 4 Announced" in text
    assert "95/100" in text


def test_validate_schema_passes() -> None:
    """Verify schema validation passes for complete responses."""
    assert _validate_schema(MOCK_DAILY_RESPONSE, DAILY_REQUIRED_FIELDS) is True
    assert _validate_schema(MOCK_WEEKLY_RESPONSE, WEEKLY_REQUIRED_FIELDS) is True


def test_validate_schema_missing_field() -> None:
    """Verify schema validation fails when a required field is absent."""
    incomplete = {**MOCK_DAILY_RESPONSE}
    del incomplete["introduction"]
    assert _validate_schema(incomplete, DAILY_REQUIRED_FIELDS) is False


def test_validate_schema_empty_field() -> None:
    """Verify schema validation fails when a required field is empty."""
    bad_response = {**MOCK_DAILY_RESPONSE, "highlights": []}
    assert _validate_schema(bad_response, DAILY_REQUIRED_FIELDS) is False


# ---------------------------------------------------------------------------
# Daily digest generation
# ---------------------------------------------------------------------------

def test_generate_daily_success() -> None:
    """Verify successful daily digest generation with mocked AI response."""
    mock_client = MagicMock()
    mock_client.generate.return_value = MOCK_DAILY_RESPONSE

    service = DigestService(db=None, ai_client=mock_client)
    result = service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 4))

    assert isinstance(result, DigestResult)
    assert result.digest_type == "daily"
    assert result.label == "2026-07-04"
    assert result.content["title"] == MOCK_DAILY_RESPONSE["title"]
    assert result.errors == []
    assert result.persisted is False  # No DB provided


def test_generate_daily_no_articles() -> None:
    """Verify empty article list returns early with an error message."""
    service = DigestService(db=None, ai_client=MagicMock())
    result = service.generate_daily([], digest_date=date(2026, 7, 4))

    assert result.content == {}
    assert len(result.errors) == 1
    assert "No articles" in result.errors[0]


def test_generate_daily_ai_failure() -> None:
    """Verify AI failure is captured gracefully without raising."""
    mock_client = MagicMock()
    mock_client.generate.side_effect = LLMServiceError("API down")

    service = DigestService(db=None, ai_client=mock_client)
    result = service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 4))

    assert result.content == {}
    assert any("AI client failed" in e for e in result.errors)


def test_generate_daily_malformed_response() -> None:
    """Verify schema validation failure is captured gracefully."""
    mock_client = MagicMock()
    mock_client.generate.return_value = {"title": "Oops"}  # Missing required fields

    service = DigestService(db=None, ai_client=mock_client)
    result = service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 4))

    assert result.content == {}
    assert any("schema validation" in e for e in result.errors)


def test_generate_daily_orders_by_importance() -> None:
    """Verify that articles passed to the AI are ordered by importance descending."""
    captured_vars: dict = {}

    def capture_call(prompt_name, variables):
        captured_vars.update(variables)
        return MOCK_DAILY_RESPONSE

    mock_client = MagicMock()
    mock_client.generate.side_effect = capture_call

    service = DigestService(db=None, ai_client=mock_client)
    service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 4))

    # The first article in the formatted text should be the highest-scoring one
    articles_text = captured_vars.get("articles_text", "")
    # Score 95 (GPT-5) should appear before score 65 (NVIDIA) in the formatted text
    pos_gpt5 = articles_text.find("95/100")
    pos_nvidia = articles_text.find("65/100")
    assert pos_gpt5 < pos_nvidia


# ---------------------------------------------------------------------------
# Weekly digest generation
# ---------------------------------------------------------------------------

def test_generate_weekly_success() -> None:
    """Verify successful weekly digest generation with mocked AI response."""
    mock_client = MagicMock()
    mock_client.generate.return_value = MOCK_WEEKLY_RESPONSE

    service = DigestService(db=None, ai_client=mock_client)
    result = service.generate_weekly(SAMPLE_ARTICLES, week_label="2026-W27")

    assert isinstance(result, DigestResult)
    assert result.digest_type == "weekly"
    assert result.label == "2026-W27"
    assert result.content["title"] == MOCK_WEEKLY_RESPONSE["title"]
    assert result.errors == []


def test_generate_weekly_no_articles() -> None:
    """Verify empty article list returns early with an error message."""
    service = DigestService(db=None, ai_client=MagicMock())
    result = service.generate_weekly([], week_label="2026-W27")

    assert result.content == {}
    assert len(result.errors) == 1


def test_generate_weekly_ai_failure() -> None:
    """Verify AI failure is captured gracefully."""
    mock_client = MagicMock()
    mock_client.generate.side_effect = JSONParsingError("Bad JSON")

    service = DigestService(db=None, ai_client=mock_client)
    result = service.generate_weekly(SAMPLE_ARTICLES, week_label="2026-W27")

    assert result.content == {}
    assert any("AI client failed" in e for e in result.errors)


# ---------------------------------------------------------------------------
# Database persistence tests
# ---------------------------------------------------------------------------

def test_persist_daily_digest(db: Session) -> None:
    """Verify daily digest is saved to the database correctly."""
    mock_client = MagicMock()
    mock_client.generate.return_value = MOCK_DAILY_RESPONSE

    service = DigestService(db=db, ai_client=mock_client)
    result = service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 1))

    assert result.persisted is True
    saved = db.query(DailyDigest).filter_by(digest_date=date(2026, 7, 1)).first()
    assert saved is not None
    assert saved.content_json["title"] == MOCK_DAILY_RESPONSE["title"]


def test_persist_daily_digest_upsert(db: Session) -> None:
    """Verify re-generating the same date updates rather than duplicates the row."""
    mock_client = MagicMock()
    updated_response = {**MOCK_DAILY_RESPONSE, "title": "AI Pulse Daily — Updated"}
    mock_client.generate.return_value = updated_response

    service = DigestService(db=db, ai_client=mock_client)
    result = service.generate_daily(SAMPLE_ARTICLES, digest_date=date(2026, 7, 1))

    assert result.persisted is True
    rows = db.query(DailyDigest).filter_by(digest_date=date(2026, 7, 1)).all()
    assert len(rows) == 1  # No duplicate
    assert rows[0].content_json["title"] == "AI Pulse Daily — Updated"


def test_persist_weekly_digest(db: Session) -> None:
    """Verify weekly digest is saved to the database correctly."""
    mock_client = MagicMock()
    mock_client.generate.return_value = MOCK_WEEKLY_RESPONSE

    service = DigestService(db=db, ai_client=mock_client)
    result = service.generate_weekly(SAMPLE_ARTICLES, week_label="2026-W27")

    assert result.persisted is True
    saved = db.query(WeeklyDigest).filter_by(week_label="2026-W27").first()
    assert saved is not None
    assert saved.content_json["title"] == MOCK_WEEKLY_RESPONSE["title"]


def test_persist_weekly_digest_upsert(db: Session) -> None:
    """Verify re-generating the same week updates rather than duplicates the row."""
    mock_client = MagicMock()
    updated_response = {**MOCK_WEEKLY_RESPONSE, "title": "AI Pulse Weekly — Updated"}
    mock_client.generate.return_value = updated_response

    service = DigestService(db=db, ai_client=mock_client)
    result = service.generate_weekly(SAMPLE_ARTICLES, week_label="2026-W27")

    assert result.persisted is True
    rows = db.query(WeeklyDigest).filter_by(week_label="2026-W27").all()
    assert len(rows) == 1  # No duplicate
    assert rows[0].content_json["title"] == "AI Pulse Weekly — Updated"
