"""
Unit tests for the DeduplicationService.
"""

from datetime import datetime, timezone, timedelta
import pytest
from backend.services.deduplication import DeduplicationService, normalize_title, calculate_similarity


def test_normalize_title() -> None:
    """
    Verify title normalization strips punctuation, handles casing, and extra spaces.
    """
    assert normalize_title("Attention Is All You Need!") == "attention is all you need"
    assert normalize_title("  GPT-4o: released  ") == "gpt 4o released"
    assert normalize_title("") == ""
    assert normalize_title(None) == ""


def test_calculate_similarity() -> None:
    """
    Verify title similarity calculations.
    """
    assert calculate_similarity("Attention Is All You Need", "attention is all you need!") == 1.0
    assert calculate_similarity("Introducing GPT-4o mini", "GPT-4o mini release") > 0.5
    assert calculate_similarity("Test", "Unrelated text") < 0.4


def test_deduplicate_identical_urls() -> None:
    """
    Verify articles with identical URLs are merged.
    """
    service = DeduplicationService()
    now = datetime.now(timezone.utc)
    
    item1 = {
        "source": "OpenAI Blog",
        "title": "GPT-4o mini",
        "url": "https://openai.com/news/gpt-4o-mini",
        "published_at": now,
        "metadata": {"some_key": "val1"}
    }
    
    # Different title, identical URL, far time gap
    item2 = {
        "source": "TechCrunch",
        "title": "OpenAI Releases GPT-4o mini",
        "url": "https://openai.com/news/gpt-4o-mini",
        "published_at": now + timedelta(days=2),
        "metadata": {"other_key": "val2"}
    }

    results = service.deduplicate_and_merge([item1, item2])
    assert len(results) == 1
    
    canonical = results[0]
    assert canonical["url"] == "https://openai.com/news/gpt-4o-mini"
    # Merged URLs verification
    assert "https://openai.com/news/gpt-4o-mini" in canonical["metadata"]["source_urls"]
    assert len(canonical["metadata"]["source_urls"]) == 1  # Unique urls list
    assert "OpenAI Blog" in canonical["metadata"]["original_sources"]
    assert "TechCrunch" in canonical["metadata"]["original_sources"]


def test_deduplicate_similar_titles_within_window() -> None:
    """
    Verify similar titles within 18 hours are merged, while similar titles
    outside 18 hours remain separate.
    """
    service = DeduplicationService(time_window_hours=18)
    now = datetime.now(timezone.utc)

    # Base item
    item1 = {
        "source": "OpenAI Blog",
        "title": "Introducing GPT-4o mini: Advancing cost-efficient intelligence",
        "url": "https://openai.com/news/gpt-4o-mini",
        "published_at": now,
        "metadata": {}
    }

    # Similar title, different URL, within 10 hours (should merge)
    item2 = {
        "source": "VentureBeat",
        "title": "Introducing GPT-4o mini: cost-efficient intelligence",
        "url": "https://venturebeat.com/openai-gpt-4o-mini",
        "published_at": now + timedelta(hours=10),
        "metadata": {"score": 90}
    }

    # Similar title, different URL, outside 20 hours (should NOT merge)
    item3 = {
        "source": "TechCrunch",
        "title": "Introducing GPT-4o mini: cost-efficient intelligence",
        "url": "https://techcrunch.com/gpt-4o-mini",
        "published_at": now + timedelta(hours=20),
        "metadata": {"score": 85}
    }

    results = service.deduplicate_and_merge([item1, item2, item3])
    # Expecting 2 canonical records: (item1 + item2) and (item3)
    assert len(results) == 2

    # Verification of merged item1 & item2
    canonical = results[0]
    assert len(canonical["metadata"]["source_urls"]) == 2
    assert "https://openai.com/news/gpt-4o-mini" in canonical["metadata"]["source_urls"]
    assert "https://venturebeat.com/openai-gpt-4o-mini" in canonical["metadata"]["source_urls"]
    
    # Retained earliest date
    assert canonical["published_at"] == now


def test_deduplicate_unrelated_articles() -> None:
    """
    Verify that unrelated articles are kept separate.
    """
    service = DeduplicationService()
    now = datetime.now(timezone.utc)

    item1 = {
        "source": "OpenAI Blog",
        "title": "Introducing GPT-4o mini",
        "url": "https://openai.com/news/gpt-4o-mini",
        "published_at": now,
        "metadata": {}
    }

    item2 = {
        "source": "Anthropic Blog",
        "title": "Claude 3.5 Sonnet release details",
        "url": "https://anthropic.com/claude-3-5",
        "published_at": now + timedelta(hours=2),
        "metadata": {}
    }

    results = service.deduplicate_and_merge([item1, item2])
    assert len(results) == 2


def test_deduplicate_multiple_sources() -> None:
    """
    Verify three duplicate items from different sources consolidate correctly.
    """
    service = DeduplicationService()
    now = datetime.now(timezone.utc)

    item1 = {
        "source": "SourceA",
        "title": "LLM Release",
        "url": "http://source-a.com",
        "published_at": now,
        "description": "Short description",
        "metadata": {"keyA": "valA"}
    }

    item2 = {
        "source": "SourceB",
        "title": "LLM Release",
        "url": "http://source-b.com",
        "published_at": now + timedelta(hours=1),
        "description": "Much longer description that has more content inside it.",
        "metadata": {"keyB": "valB"}
    }

    item3 = {
        "source": "SourceC",
        "title": "LLM Release",
        "url": "http://source-c.com",
        "published_at": now + timedelta(hours=2),
        "description": "Medium description text",
        "metadata": {"keyC": "valC"}
    }

    results = service.deduplicate_and_merge([item1, item2, item3])
    assert len(results) == 1

    canonical = results[0]
    # Check that it kept the longest description
    assert canonical["description"] == item2["description"]
    
    # Check all URLs and sources are captured
    urls = canonical["metadata"]["source_urls"]
    assert len(urls) == 3
    assert "http://source-a.com" in urls
    assert "http://source-b.com" in urls
    assert "http://source-c.com" in urls

    sources = canonical["metadata"]["original_sources"]
    assert len(sources) == 3
    assert "SourceA" in sources
    assert "SourceB" in sources
    assert "SourceC" in sources

    # Check original metadata lists exist
    assert "sources_metadata" in canonical["metadata"]
    assert len(canonical["metadata"]["sources_metadata"]) == 3
