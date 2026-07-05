"""
Base collector implementation for standard RSS feeds using feedparser.
"""

import time
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import feedparser
import httpx
from backend.collectors.base import BaseCollector
from sqlalchemy.orm import Session

logger = logging.getLogger("ai_pulse.collectors.rss")


class BaseRSSCollector(BaseCollector):
    """
    Base class for RSS feed ingestion. Inherits from BaseCollector.
    Handles network requests, RSS structure parsing, and standard validations.
    """

    def __init__(self, db: Session, feed_url: str, source_name: str) -> None:
        """
        Initialize the RSS collector.

        Args:
            db (Session): SQLAlchemy database session.
            feed_url (str): The HTTP URL of the RSS feed.
            source_name (str): The name of the source (e.g. 'OpenAI Blog').
        """
        super().__init__(db)
        self.feed_url = feed_url
        self.source_name = source_name

    def fetch(self) -> Optional[str]:
        """
        Fetches the raw XML feed content over HTTP with headers and timeout handles.

        Returns:
            Optional[str]: Raw XML string of the RSS feed, or None if network fetch fails.
        """
        logger.info(f"Fetching RSS feed from {self.feed_url}")
        try:
            # Set a standard User-Agent to avoid scraper blocking
            headers = {"User-Agent": "AI-Pulse-Collector/1.0"}
            response = httpx.get(self.feed_url, headers=headers, timeout=10.0)
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error status {e.response.status_code} while fetching {self.feed_url}")
        except httpx.RequestError as e:
            logger.error(f"Request error occurred while connecting to {self.feed_url}: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected exception while fetching {self.feed_url}: {str(e)}")
        return None

    def normalize(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Parses the raw RSS XML string into a canonical list of entries.

        Args:
            raw_data (Any): Raw XML string.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries representing canonical entries.
        """
        if not raw_data:
            logger.warning(f"No raw data to normalize for {self.source_name}")
            return []

        parsed_feed = feedparser.parse(raw_data)
        normalized_items: List[Dict[str, Any]] = []

        for entry in parsed_feed.entries:
            # Extract published_at date and convert to datetime object
            published_at: Optional[datetime] = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                except Exception as e:
                    logger.debug(f"Failed to parse published date for entry: {str(e)}")
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                try:
                    published_at = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
                except Exception as e:
                    logger.debug(f"Failed to parse updated date for entry: {str(e)}")

            # Fallback to current time if no date is found
            if not published_at:
                published_at = datetime.now(timezone.utc)

            # Try to get raw_content from content field first, fallback to summary/description
            raw_content = ""
            if hasattr(entry, "content") and entry.content:
                raw_content = entry.content[0].value
            elif hasattr(entry, "summary") and entry.summary:
                raw_content = entry.summary
            elif hasattr(entry, "description") and entry.description:
                raw_content = entry.description

            # Author extraction
            author = None
            if hasattr(entry, "author") and entry.author:
                author = entry.author

            # Image URL extraction (check media, enclosures, or parsed tags)
            image_url = None
            if hasattr(entry, "media_content") and entry.media_content:
                image_url = entry.media_content[0].get("url")
            elif hasattr(entry, "links") and entry.links:
                for link in entry.links:
                    if link.get("type", "").startswith("image/"):
                        image_url = link.get("href")
                        break

            # Create standard mapping dictionary matching canonical schema
            item = {
                "source": self.source_name,
                "source_type": "rss",
                "title": getattr(entry, "title", ""),
                "description": getattr(entry, "summary", "") or getattr(entry, "description", ""),
                "url": getattr(entry, "link", ""),
                "image_url": image_url,
                "published_at": published_at,
                "author": author,
                "category": None,
                "raw_content": raw_content,
                "metadata": {
                    "guid": getattr(entry, "id", getattr(entry, "link", ""))
                }
            }
            normalized_items.append(item)

        return normalized_items

    def validate(self, normalized_item: Dict[str, Any]) -> bool:
        """
        Validates required fields in the canonical schema structure.

        Args:
            normalized_item (Dict[str, Any]): Normalized item to validate.

        Returns:
            bool: True if the item is valid, False otherwise.
        """
        # Validate title
        title = normalized_item.get("title")
        if not title or not isinstance(title, str) or not title.strip():
            logger.warning(f"Validation failed: title missing or empty. Item: {normalized_item.get('url')}")
            return False

        # Validate url
        url = normalized_item.get("url")
        if not url or not isinstance(url, str) or not url.strip():
            logger.warning(f"Validation failed: url missing or empty. Item title: {title}")
            return False
        if not (url.startswith("http://") or url.startswith("https://")):
            logger.warning(f"Validation failed: invalid url format: {url}")
            return False

        # Validate published_at
        published_at = normalized_item.get("published_at")
        if not published_at or not isinstance(published_at, datetime):
            logger.warning(f"Validation failed: published_at missing or invalid type for {url}")
            return False

        # Validate source
        source = normalized_item.get("source")
        if not source or not isinstance(source, str) or not source.strip():
            logger.warning(f"Validation failed: source missing or empty for {url}")
            return False

        return True
