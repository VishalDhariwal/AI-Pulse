"""
GitHub API collector for retrieving trending AI and Machine Learning repositories.
"""

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx
from backend.collectors.base import BaseCollector
from backend.app.config import settings
from sqlalchemy.orm import Session

logger = logging.getLogger("ai_pulse.collectors.github")

DEFAULT_GITHUB_QUERY = "topic:machine-learning OR topic:llm OR topic:artificial-intelligence OR topic:deep-learning"
GITHUB_SEARCH_API_URL = "https://api.github.com/search/repositories"


class GithubCollector(BaseCollector):
    """
    Collector implementation that queries the GitHub Search API for trending repositories
    and normalizes them into the project's canonical content schema.
    """

    def __init__(
        self,
        db: Session,
        search_query: Optional[str] = None,
        max_results: int = 30
    ) -> None:
        """
        Initialize the GitHub API collector.

        Args:
            db (Session): SQLAlchemy database session.
            search_query (Optional[str]): Custom search query. Defaults to ML topics.
            max_results (int): Number of results to retrieve per page. Defaults to 30.
        """
        super().__init__(db)
        self.search_query = search_query or DEFAULT_GITHUB_QUERY
        self.max_results = min(max_results, 100)  # GitHub API limits page sizes to 100

    def fetch(self) -> Optional[Dict[str, Any]]:
        """
        Queries the GitHub Search API.

        Returns:
            Optional[Dict[str, Any]]: Parsed JSON response payload, or None if error occurs.
        """
        params = {
            "q": self.search_query,
            "sort": "stars",
            "order": "desc",
            "per_page": self.max_results
        }
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AI-Pulse-Collector/1.0"
        }

        # Retrieve GITHUB_TOKEN if specified in settings or environment variables
        token = settings.GITHUB_TOKEN or os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
            logger.debug("Using GITHUB_TOKEN authentication headers for API call.")

        logger.info(f"Fetching trending repositories from GitHub API with query: {self.search_query}")
        try:
            response = httpx.get(GITHUB_SEARCH_API_URL, params=params, headers=headers, timeout=15.0)

            # Check for rate-limiting headers in response
            remaining = response.headers.get("x-ratelimit-remaining")
            reset = response.headers.get("x-ratelimit-reset")
            if remaining is not None:
                logger.debug(f"GitHub Rate Limit Remaining: {remaining}. Reset timestamp: {reset}")

            # Explicit check for rate limit status codes (403/429)
            if response.status_code in (403, 429) and remaining == "0":
                reset_time = datetime.fromtimestamp(int(reset), tz=timezone.utc).isoformat() if reset else "unknown"
                logger.warning(f"GitHub API rate limit exceeded. Resets at {reset_time}.")
                return None

            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error status {e.response.status_code} while querying GitHub API: {e.response.text}")
        except httpx.RequestError as e:
            logger.error(f"Request error occurred while connecting to GitHub API: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected exception while querying GitHub API: {str(e)}")
        return None

    def normalize(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Normalize the parsed GitHub API JSON response into canonical schema dictionaries.

        Args:
            raw_data (Any): Parsed JSON dictionary from search results.

        Returns:
            List[Dict[str, Any]]: List of normalized items.
        """
        if not raw_data or not isinstance(raw_data, dict):
            logger.warning("No valid raw data to normalize for GitHub")
            return []

        items = raw_data.get("items", [])
        normalized_items: List[Dict[str, Any]] = []

        for repo in items:
            name = repo.get("name", "")
            full_name = repo.get("full_name", "")
            description = repo.get("description") or ""
            url = repo.get("html_url", "")
            owner_login = repo.get("owner", {}).get("login", "")

            # Parsing timestamps
            created_at_str = repo.get("created_at", "")
            created_at = self._parse_date(created_at_str)
            updated_at_str = repo.get("updated_at", "")
            updated_at = self._parse_date(updated_at_str)

            # Metadata properties mapping
            license_info = repo.get("license")
            license_name = license_info.get("name") if license_info else None

            metadata = {
                "repository": full_name,
                "owner": owner_login,
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "language": repo.get("language"),
                "topics": repo.get("topics", []),
                "license": license_name,
                "created_at": created_at.isoformat() if created_at else None,
                "updated_at": updated_at.isoformat() if updated_at else None
            }

            item = {
                "source": "GitHub",
                "source_type": "api",
                "title": name,
                "description": description,
                "url": url,
                "image_url": None,
                "published_at": created_at,  # Maps creation timestamp as publication reference
                "author": owner_login,
                "category": "Open Source",
                "raw_content": description,
                "metadata": metadata
            }
            normalized_items.append(item)

        return normalized_items

    def validate(self, normalized_item: Dict[str, Any]) -> bool:
        """
        Validates the normalized repository details against schema requirements.

        Args:
            normalized_item (Dict[str, Any]): Canonical item format dictionary.

        Returns:
            bool: True if entry matches rules, False otherwise.
        """
        title = normalized_item.get("title")
        if not title or not isinstance(title, str) or not title.strip():
            logger.warning("Validation failed: missing or empty repository name.")
            return False

        url = normalized_item.get("url")
        if not url or not isinstance(url, str) or not url.strip():
            logger.warning(f"Validation failed: missing or empty url for repository '{title}'.")
            return False
        if not (url.startswith("http://") or url.startswith("https://")):
            logger.warning(f"Validation failed: invalid url format '{url}' for repository '{title}'.")
            return False

        published_at = normalized_item.get("published_at")
        if not published_at or not isinstance(published_at, datetime):
            logger.warning(f"Validation failed: missing or invalid published_at datetime object for repository '{title}'.")
            return False

        source = normalized_item.get("source")
        if not source or source != "GitHub":
            logger.warning(f"Validation failed: source name mismatch or missing for repository '{title}'.")
            return False

        metadata = normalized_item.get("metadata", {})
        if not isinstance(metadata, dict) or not metadata.get("repository"):
            logger.warning(f"Validation failed: missing repository full_name in metadata for repository '{title}'.")
            return False

        return True

    def _parse_date(self, date_str: str) -> datetime:
        """
        Helper method to parse date string into timezone-aware UTC datetime.

        Args:
            date_str (str): Date string (e.g. ISO-8601).

        Returns:
            datetime: Timezone-aware UTC datetime, defaults to current time if parsing fails.
        """
        if not date_str:
            return datetime.now(timezone.utc)
        try:
            cleaned_date = date_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(cleaned_date)
            return dt.astimezone(timezone.utc)
        except ValueError:
            logger.warning(f"Failed to parse datetime string '{date_str}', falling back to current time.")
            return datetime.now(timezone.utc)
