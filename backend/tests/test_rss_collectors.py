"""
Unit tests for RSS collectors (OpenAI, Anthropic, Google DeepMind) and BaseRSSCollector.
"""

from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.collectors.rss.openai import OpenAICollector
from backend.collectors.rss.anthropic import AnthropicCollector
from backend.collectors.rss.deepmind import DeepMindCollector
from backend.collectors.rss.base_rss import BaseRSSCollector

MOCK_OPENAI_RSS_XML = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>OpenAI News</title>
    <link>https://openai.com/news/</link>
    <description>OpenAI news feed</description>
    <item>
      <title>Introducing GPT-4o mini</title>
      <link>https://openai.com/news/gpt-4o-mini/</link>
      <pubDate>Thu, 18 Jul 2026 10:00:00 +0000</pubDate>
      <author>OpenAI Team</author>
      <guid>https://openai.com/news/gpt-4o-mini/</guid>
      <description>A summary of GPT-4o mini.</description>
      <media:content url="https://images.openai.com/gpt-4o-mini.png" type="image/png"/>
    </item>
  </channel>
</rss>
"""


@pytest.fixture(scope="module")
def db_session() -> Session:
    """
    Fixture providing a temporary SQLite in-memory database session.
    """
    engine = create_engine("sqlite://")
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def test_openai_collector_initialization(db_session: Session) -> None:
    """
    Verify OpenAICollector correctly configures its defaults or respects overrides.
    """
    collector = OpenAICollector(db=db_session)
    assert collector.source_name == "OpenAI Blog"
    assert collector.feed_url == "https://openai.com/news/rss/"

    custom_url = "https://custom.com/rss.xml"
    collector_custom = OpenAICollector(db=db_session, feed_url=custom_url)
    assert collector_custom.feed_url == custom_url


def test_anthropic_collector_initialization(db_session: Session) -> None:
    """
    Verify AnthropicCollector initialization properties.
    """
    collector = AnthropicCollector(db=db_session)
    assert collector.source_name == "Anthropic Blog"
    assert collector.feed_url == "https://www.anthropic.com/news/rss"


def test_deepmind_collector_initialization(db_session: Session) -> None:
    """
    Verify DeepMindCollector initialization properties.
    """
    collector = DeepMindCollector(db=db_session)
    assert collector.source_name == "Google DeepMind"
    assert collector.feed_url == "https://deepmind.google/blog/rss.xml"


@patch("httpx.get")
def test_rss_fetch_success(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify standard RSS collector handles successful HTTP GET fetch request.
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = MOCK_OPENAI_RSS_XML
    mock_get.return_value = mock_response

    collector = OpenAICollector(db=db_session)
    raw_data = collector.fetch()

    assert raw_data == MOCK_OPENAI_RSS_XML
    mock_get.assert_called_once_with(
        "https://openai.com/news/rss/",
        headers={"User-Agent": "AI-Pulse-Collector/1.0"},
        timeout=10.0
    )


@patch("httpx.get")
def test_rss_fetch_graceful_failures(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify standard RSS collector handles HTTP or network exceptions gracefully.
    """
    # Case 1: Status Code failure
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = Exception("Internal Server Error")
    mock_get.return_value = mock_response

    collector = OpenAICollector(db=db_session)
    raw_data = collector.fetch()
    assert raw_data is None

    # Case 2: Connection failure/Timeout
    mock_get.side_effect = Exception("Timeout occurred")
    raw_data_timeout = collector.fetch()
    assert raw_data_timeout is None


def test_rss_normalize_canonical_schema(db_session: Session) -> None:
    """
    Verify standard RSS normalization translates XML fields to the Canonical schema.
    """
    collector = OpenAICollector(db=db_session)
    items = collector.normalize(MOCK_OPENAI_RSS_XML)

    assert len(items) == 1
    item = items[0]

    # Schema field existence asserts
    assert item["source"] == "OpenAI Blog"
    assert item["source_type"] == "rss"
    assert item["title"] == "Introducing GPT-4o mini"
    assert item["url"] == "https://openai.com/news/gpt-4o-mini/"
    assert item["image_url"] == "https://images.openai.com/gpt-4o-mini.png"
    assert item["author"] == "OpenAI Team"
    assert item["category"] is None
    assert "GPT-4o mini" in item["raw_content"]
    assert item["description"] == "A summary of GPT-4o mini."
    assert isinstance(item["published_at"], datetime)
    assert item["published_at"].tzinfo == timezone.utc
    assert item["published_at"].year == 2026
    assert item["published_at"].month == 7
    assert item["published_at"].day == 18
    assert item["metadata"]["guid"] == "https://openai.com/news/gpt-4o-mini/"


def test_rss_normalize_empty_handling(db_session: Session) -> None:
    """
    Verify normalization handles empty inputs gracefully without throwing exceptions.
    """
    collector = OpenAICollector(db=db_session)
    assert collector.normalize("") == []
    assert collector.normalize(None) == []


def test_rss_validate(db_session: Session) -> None:
    """
    Verify validator accepts complete records and flags schema violations.
    """
    collector = OpenAICollector(db=db_session)

    # 1. Valid record
    valid_item = {
        "source": "OpenAI Blog",
        "source_type": "rss",
        "title": "Title",
        "url": "https://example.com/test",
        "published_at": datetime.now(timezone.utc)
    }
    assert collector.validate(valid_item) is True

    # 2. Invalid missing title
    invalid_title = valid_item.copy()
    invalid_title["title"] = "   "
    assert collector.validate(invalid_title) is False

    # 3. Invalid URL
    invalid_url = valid_item.copy()
    invalid_url["url"] = "not_a_valid_url"
    assert collector.validate(invalid_url) is False

    # 4. Invalid date type
    invalid_date = valid_item.copy()
    invalid_date["published_at"] = "2026-07-04"
    assert collector.validate(invalid_date) is False

    # 5. Invalid source
    invalid_source = valid_item.copy()
    invalid_source["source"] = ""
    assert collector.validate(invalid_source) is False
