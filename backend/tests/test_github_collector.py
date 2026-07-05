"""
Unit tests for the GithubCollector.
"""

from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import pytest
import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.collectors.github import GithubCollector
from backend.app.config import settings

MOCK_GITHUB_SEARCH_JSON = {
    "total_count": 1,
    "incomplete_results": False,
    "items": [
        {
            "id": 123456,
            "name": "transformers",
            "full_name": "huggingface/transformers",
            "html_url": "https://github.com/huggingface/transformers",
            "description": "State-of-the-art Machine Learning library.",
            "stargazers_count": 120000,
            "forks_count": 25000,
            "language": "Python",
            "topics": ["deep-learning", "pytorch", "nlp"],
            "created_at": "2026-07-04T12:00:00Z",
            "updated_at": "2026-07-04T13:00:00Z",
            "owner": {
                "login": "huggingface"
            },
            "license": {
                "key": "apache-2.0",
                "name": "Apache License 2.0"
            }
        }
    ]
}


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


def test_github_collector_initialization(db_session: Session) -> None:
    """
    Verify GithubCollector configurations.
    """
    collector = GithubCollector(db=db_session)
    assert collector.max_results == 30
    assert "topic:machine-learning" in collector.search_query

    custom_query = "topic:jax"
    collector_custom = GithubCollector(db=db_session, search_query=custom_query, max_results=50)
    assert collector_custom.search_query == custom_query
    assert collector_custom.max_results == 50


@patch("httpx.get")
def test_github_fetch_success(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify successful API calls trigger requests and return JSON payloads.
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_GITHUB_SEARCH_JSON
    mock_response.headers = {
        "x-ratelimit-remaining": "59",
        "x-ratelimit-reset": "1783000000"
    }
    mock_get.return_value = mock_response

    collector = GithubCollector(db=db_session, max_results=10)
    raw_data = collector.fetch()

    assert raw_data == MOCK_GITHUB_SEARCH_JSON
    mock_get.assert_called_once_with(
        "https://api.github.com/search/repositories",
        params={
            "q": collector.search_query,
            "sort": "stars",
            "order": "desc",
            "per_page": 10
        },
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AI-Pulse-Collector/1.0"
        },
        timeout=15.0
    )


@patch("httpx.get")
def test_github_fetch_authenticated(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify GITHUB_TOKEN triggers Authorization header addition.
    """
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_GITHUB_SEARCH_JSON
    mock_response.headers = {}
    mock_get.return_value = mock_response

    with patch.object(settings, "GITHUB_TOKEN", "mock_token_123"):
        collector = GithubCollector(db=db_session)
        collector.fetch()
        
        # Verify headers parameter inside the last mocked get call
        call_kwargs = mock_get.call_args[1]
        assert "Authorization" in call_kwargs["headers"]
        assert call_kwargs["headers"]["Authorization"] == "Bearer mock_token_123"


@patch("httpx.get")
def test_github_fetch_rate_limiting(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify collector handles rate limit thresholds gracefully.
    """
    mock_response = MagicMock()
    mock_response.status_code = 403
    mock_response.headers = {
        "x-ratelimit-remaining": "0",
        "x-ratelimit-reset": "1783000000"
    }
    mock_response.text = "API rate limit exceeded for user"
    mock_get.return_value = mock_response

    collector = GithubCollector(db=db_session)
    raw_data = collector.fetch()
    assert raw_data is None


@patch("httpx.get")
def test_github_fetch_http_failures(mock_get: MagicMock, db_session: Session) -> None:
    """
    Verify HTTP server errors return None gracefully.
    """
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Internal Server Error", request=MagicMock(), response=mock_response
    )
    mock_get.return_value = mock_response

    collector = GithubCollector(db=db_session)
    assert collector.fetch() is None


def test_github_normalize(db_session: Session) -> None:
    """
    Verify normalized mapping properties match Canonical schema rules.
    """
    collector = GithubCollector(db=db_session)
    items = collector.normalize(MOCK_GITHUB_SEARCH_JSON)

    assert len(items) == 1
    item = items[0]

    assert item["source"] == "GitHub"
    assert item["source_type"] == "api"
    assert item["title"] == "transformers"
    assert "State-of-the-art Machine Learning library" in item["description"]
    assert item["url"] == "https://github.com/huggingface/transformers"
    assert item["image_url"] is None
    assert item["category"] == "Open Source"
    assert item["author"] == "huggingface"

    # DateTime asserts
    assert isinstance(item["published_at"], datetime)
    assert item["published_at"].tzinfo == timezone.utc
    assert item["published_at"].year == 2026

    # Metadata asserts
    metadata = item["metadata"]
    assert metadata["repository"] == "huggingface/transformers"
    assert metadata["owner"] == "huggingface"
    assert metadata["stars"] == 120000
    assert metadata["forks"] == 25000
    assert metadata["language"] == "Python"
    assert "pytorch" in metadata["topics"]
    assert metadata["license"] == "Apache License 2.0"


def test_github_normalize_empty_handling(db_session: Session) -> None:
    """
    Verify normalize handles empty dict inputs correctly.
    """
    collector = GithubCollector(db=db_session)
    assert collector.normalize({}) == []
    assert collector.normalize(None) == []


def test_github_validate(db_session: Session) -> None:
    """
    Verify validator parses and checks schema compliance rules.
    """
    collector = GithubCollector(db=db_session)

    valid_item = {
        "source": "GitHub",
        "source_type": "api",
        "title": "transformers",
        "url": "https://github.com/huggingface/transformers",
        "published_at": datetime.now(timezone.utc),
        "metadata": {"repository": "huggingface/transformers"}
    }
    assert collector.validate(valid_item) is True

    # Missing repository in metadata
    invalid_metadata = valid_item.copy()
    invalid_metadata["metadata"] = {}
    assert collector.validate(invalid_metadata) is False

    # Invalid source
    invalid_source = valid_item.copy()
    invalid_source["source"] = "GitLab"
    assert collector.validate(invalid_source) is False

    # Empty repository name
    invalid_title = valid_item.copy()
    invalid_title["title"] = "   "
    assert collector.validate(invalid_title) is False
