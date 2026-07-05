"""
Unit tests for the EnrichmentPipeline and EnrichedArticle.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
import pytest

from backend.services.enrichment import (
    EnrichmentPipeline,
    EnrichedArticle,
    _clamp_score,
    _validate_summary_response,
    _validate_topic_response,
    _validate_importance_response,
)
from backend.ai.client import LLMServiceError, JSONParsingError

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_ARTICLE = {
    "title": "OpenAI releases GPT-5",
    "url": "https://openai.com/news/gpt-5",
    "source": "OpenAI Blog",
    "published_at": datetime(2026, 7, 4, 10, 0, 0, tzinfo=timezone.utc),
    "raw_content": "OpenAI has released GPT-5, its most capable model yet. "
                   "The model scores top marks on all major benchmarks.",
    "description": "GPT-5 release details.",
}

MOCK_SUMMARY_RESPONSE = {
    "summary": "OpenAI released GPT-5, their most powerful AI model to date.",
    "why_it_matters": "GPT-5 sets a new standard for AI capabilities.",
    "reading_time": 3,
}

MOCK_TOPIC_RESPONSE = {"topics": ["LLM", "Research"]}
MOCK_IMPORTANCE_RESPONSE = {"score": 92, "reason": "Major official release from OpenAI."}


def _make_client(*responses) -> MagicMock:
    """Build an AIClient mock returning responses in sequence."""
    mock = MagicMock()
    mock.generate.side_effect = list(responses)
    return mock


# ---------------------------------------------------------------------------
# Unit tests for helper validators and clamp
# ---------------------------------------------------------------------------

def test_clamp_score() -> None:
    assert _clamp_score(50) == 50
    assert _clamp_score(105) == 100
    assert _clamp_score(-10) == 0
    assert _clamp_score(99.9) == 99
    assert _clamp_score("bad") == 0


def test_validate_summary_response() -> None:
    assert _validate_summary_response(MOCK_SUMMARY_RESPONSE) is True
    assert _validate_summary_response({"summary": "", "why_it_matters": "ok", "reading_time": 2}) is False
    assert _validate_summary_response({"summary": "ok", "why_it_matters": "", "reading_time": 2}) is False
    assert _validate_summary_response({"summary": "ok", "why_it_matters": "ok"}) is False


def test_validate_topic_response() -> None:
    assert _validate_topic_response({"topics": ["LLM", "Research"]}) is True
    assert _validate_topic_response({"topics": []}) is False
    assert _validate_topic_response({"topics": ["FakeTopic"]}) is False
    assert _validate_topic_response({}) is False


def test_validate_importance_response() -> None:
    assert _validate_importance_response({"score": 75, "reason": "Important release."}) is True
    assert _validate_importance_response({"score": None, "reason": "ok"}) is False
    assert _validate_importance_response({"score": 75, "reason": ""}) is False
    assert _validate_importance_response({"reason": "ok"}) is False


# ---------------------------------------------------------------------------
# Full pipeline tests
# ---------------------------------------------------------------------------

def test_successful_enrichment() -> None:
    """Verify a fully successful pipeline produces a complete EnrichedArticle."""
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,    # summarization
        MOCK_TOPIC_RESPONSE,      # topic classification
        MOCK_IMPORTANCE_RESPONSE, # importance scoring
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert isinstance(result, EnrichedArticle)
    assert result.summary == MOCK_SUMMARY_RESPONSE["summary"]
    assert result.why_it_matters == MOCK_SUMMARY_RESPONSE["why_it_matters"]
    assert result.reading_time == 3
    assert "LLM" in result.topics
    assert result.importance_score == 92
    assert result.importance_reason == "Major official release from OpenAI."
    assert result.enrichment_complete is True
    assert result.enrichment_errors == []


def test_entity_extraction() -> None:
    """Verify entity extraction correctly identifies known companies and AI models."""
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,
        MOCK_TOPIC_RESPONSE,
        MOCK_IMPORTANCE_RESPONSE,
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert "OpenAI" in result.companies
    assert len(result.tags) <= 10


def test_importance_score_always_in_bounds() -> None:
    """Verify importance score is always clamped between 0 and 100."""
    # LLM returns an out-of-bounds score
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,
        MOCK_TOPIC_RESPONSE,
        {"score": 150, "reason": "Over the top."},  # out of bounds
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)
    assert 0 <= result.importance_score <= 100


def test_malformed_summary_json() -> None:
    """Verify a malformed summarization response logs an error and continues."""
    mock_client = _make_client(
        JSONParsingError("Invalid JSON"),  # summarization fails
        MOCK_TOPIC_RESPONSE,
        MOCK_IMPORTANCE_RESPONSE,
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert result.summary == ""  # default
    assert any("Summarization failed" in e for e in result.enrichment_errors)
    assert result.enrichment_complete is False


def test_missing_fields_in_summary() -> None:
    """Verify summary response missing required fields fails validation and is recorded."""
    mock_client = _make_client(
        {"summary": "", "why_it_matters": "", "reading_time": 2},  # empty strings = invalid
        MOCK_TOPIC_RESPONSE,
        MOCK_IMPORTANCE_RESPONSE,
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert result.summary == ""
    assert any("Summarization failed" in e for e in result.enrichment_errors)


def test_topic_classification_failure_defaults_to_research() -> None:
    """Verify that a failed topic classification falls back to ['Research']."""
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,
        LLMServiceError("Groq down"),  # topic fails
        MOCK_IMPORTANCE_RESPONSE,
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert result.topics == ["Research"]
    assert any("Topic classification failed" in e for e in result.enrichment_errors)


def test_importance_scoring_failure_defaults_to_zero() -> None:
    """Verify that a failed importance score defaults to 0 and logs the error."""
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,
        MOCK_TOPIC_RESPONSE,
        LLMServiceError("API timeout"),  # importance fails
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert result.importance_score == 0
    assert any("Importance scoring failed" in e for e in result.enrichment_errors)


def test_all_stages_fail_returns_partial() -> None:
    """Verify that when all LLM stages fail, a partial article is still returned safely."""
    mock_client = _make_client(
        LLMServiceError("down"),
        LLMServiceError("down"),
        LLMServiceError("down"),
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert isinstance(result, EnrichedArticle)
    assert result.title == SAMPLE_ARTICLE["title"]
    assert result.url == SAMPLE_ARTICLE["url"]
    assert result.summary == ""
    assert result.importance_score == 0
    assert result.topics == ["Research"]
    assert result.enrichment_complete is False
    assert len(result.enrichment_errors) == 3


def test_invalid_topic_taxonomy_filtered() -> None:
    """Verify topics outside the supported taxonomy are filtered out."""
    mock_client = _make_client(
        MOCK_SUMMARY_RESPONSE,
        {"topics": ["LLM", "FakeTopic", "NotReal"]},  # only LLM is valid
        MOCK_IMPORTANCE_RESPONSE,
    )
    pipeline = EnrichmentPipeline(ai_client=mock_client)
    result = pipeline.enrich(SAMPLE_ARTICLE)

    assert "FakeTopic" not in result.topics
    assert "NotReal" not in result.topics
    assert "LLM" in result.topics
