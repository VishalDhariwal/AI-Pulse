"""
Unit tests for the ArxivCollector.
"""

from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
import httpx
from backend.collectors.arxiv import ArxivCollector

MOCK_ARXIV_ATOM_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title type="html">ArXiv Query</title>
  <id>http://arxiv.org/api/test</id>
  <updated>2026-07-04T00:00:00-05:00</updated>
  <entry>
    <id>http://arxiv.org/abs/2607.12345v1</id>
    <updated>2026-07-04T12:00:00Z</updated>
    <published>2026-07-04T10:00:00Z</published>
    <title>Attention Is All You Need</title>
    <summary>We propose the Transformer, a new simple network architecture...</summary>
    <author>
      <name>Ashish Vaswani</name>
    </author>
    <author>
      <name>Noam Shazeer</name>
    </author>
    <link href="http://arxiv.org/abs/2607.12345v1" rel="alternate" type="text/html"/>
    <link title="pdf" href="http://arxiv.org/pdf/2607.12345v1" rel="related" type="application/pdf"/>
    <category term="cs.CL" scheme="http://arxiv.org/schemas/atom"/>
    <category term="cs.LG" scheme="http://arxiv.org/schemas/atom"/>
  </entry>
</feed>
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


def test_arxiv_collector_initialization(db_session: Session) -> None:
    """
    Verify ArxivCollector configuration values.
    """
    collector = ArxivCollector(db=db_session)
    assert collector.max_results == 50
    assert "cat:cs.CV" in collector.search_query

    custom_query = "cat:cs.NE"
    collector_custom = ArxivCollector(db=db_session, search_query=custom_query, max_results=5)
    assert collector_custom.search_query == custom_query
    assert collector_custom.max_results == 5


@patch("httpx.get")
def test_arxiv_fetch_success(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify successful API calls trigger requests and fetch strings.
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = MOCK_ARXIV_ATOM_XML
    mock_get.return_value = mock_response

    collector = ArxivCollector(db=db_session, max_results=10)
    raw_data = collector.fetch()

    assert raw_data == MOCK_ARXIV_ATOM_XML
    mock_get.assert_called_once_with(
        "http://export.arxiv.org/api/query",
        params={
            "search_query": collector.search_query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": 10
        },
        headers={"User-Agent": "AI-Pulse-Collector/1.0"},
        timeout=15.0
    )


@patch("httpx.get")
def test_arxiv_fetch_failures(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify API connection exceptions return None gracefully.
    """
    mock_get.side_effect = httpx.ConnectError("Connection timed out")
    collector = ArxivCollector(db=db_session)
    assert collector.fetch() is None


def test_arxiv_normalize(db_session: Session) -> None:
    """
    Verify normalized mapping structures match Canonical Content schemas.
    """
    collector = ArxivCollector(db=db_session)
    items = collector.normalize(MOCK_ARXIV_ATOM_XML)

    assert len(items) == 1
    item = items[0]

    assert item["source"] == "arXiv"
    assert item["source_type"] == "api"
    assert item["title"] == "Attention Is All You Need"
    assert "We propose the Transformer" in item["description"]
    assert item["url"] == "http://arxiv.org/abs/2607.12345v1"
    assert item["image_url"] is None
    assert item["category"] == "Research Papers"
    assert item["author"] == "Ashish Vaswani, Noam Shazeer"
    
    # DateTime asserts
    assert isinstance(item["published_at"], datetime)
    assert item["published_at"].tzinfo == timezone.utc
    assert item["published_at"].year == 2026

    # Metadata asserts
    metadata = item["metadata"]
    assert metadata["arxiv_id"] == "2607.12345v1"
    assert metadata["pdf_url"] == "http://arxiv.org/pdf/2607.12345v1"
    assert "cs.CL" in metadata["categories"]
    assert "cs.LG" in metadata["categories"]
    assert metadata["authors"] == ["Ashish Vaswani", "Noam Shazeer"]


def test_arxiv_normalize_empty_and_corrupt(db_session: Session) -> None:
    """
    Verify parser handles malformed or empty XML documents without failing.
    """
    collector = ArxivCollector(db=db_session)
    assert collector.normalize("") == []
    assert collector.normalize(None) == []
    assert collector.normalize("<feed><entry>unclosed tag") == []


def test_arxiv_validate(db_session: Session) -> None:
    """
    Verify validator accepts conformant papers and rejects missing properties.
    """
    collector = ArxivCollector(db=db_session)

    valid_item = {
        "source": "arXiv",
        "source_type": "api",
        "title": "Abstract Title",
        "url": "http://arxiv.org/abs/2607.99999",
        "published_at": datetime.now(timezone.utc),
        "metadata": {"arxiv_id": "2607.99999"}
    }
    assert collector.validate(valid_item) is True

    # Missing arXiv ID in metadata
    invalid_metadata = valid_item.copy()
    invalid_metadata["metadata"] = {}
    assert collector.validate(invalid_metadata) is False

    # Invalid source name
    invalid_source = valid_item.copy()
    invalid_source["source"] = "Not ArXiv"
    assert collector.validate(invalid_source) is False

    # Empty title
    invalid_title = valid_item.copy()
    invalid_title["title"] = ""
    assert collector.validate(invalid_title) is False
