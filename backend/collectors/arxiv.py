"""
arXiv API collector for retrieving AI and Machine Learning research papers.
"""

import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx
from backend.collectors.base import BaseCollector
from sqlalchemy.orm import Session

logger = logging.getLogger("ai_pulse.collectors.arxiv")

DEFAULT_SEARCH_QUERY = "cat:cs.CV OR cat:cs.AI OR cat:cs.LG OR cat:cs.CL OR cat:cs.NE"
ARXIV_API_BASE_URL = "http://export.arxiv.org/api/query"
ATOM_NAMESPACE = {"atom": "http://www.w3.org/2005/Atom"}


class ArxivCollector(BaseCollector):
    """
    Collector implementation that queries the arXiv Atom API for machine learning research papers
    and maps Atom entries into the project's canonical content schema.
    """

    def __init__(
        self,
        db: Session,
        search_query: Optional[str] = None,
        max_results: int = 50
    ) -> None:
        """
        Initialize the arXiv collector.

        Args:
            db (Session): SQLAlchemy database session.
            search_query (Optional[str]): The arXiv search query. Defaults to ML topics.
            max_results (int): Maximum number of search results to return. Defaults to 50.
        """
        super().__init__(db)
        self.search_query = search_query or DEFAULT_SEARCH_QUERY
        self.max_results = max_results

    def fetch(self) -> Optional[str]:
        """
        Query the arXiv API and retrieve the raw XML response feed.

        Returns:
            Optional[str]: Raw XML response string, or None if network requests fail.
        """
        params = {
            "search_query": self.search_query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": self.max_results
        }
        logger.info(f"Fetching papers from arXiv API with query: {self.search_query}")
        try:
            headers = {"User-Agent": "AI-Pulse-Collector/1.0"}
            response = httpx.get(ARXIV_API_BASE_URL, params=params, headers=headers, timeout=15.0)
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error status {e.response.status_code} while fetching from arXiv API")
        except httpx.RequestError as e:
            logger.error(f"Request error occurred while connecting to arXiv API: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected exception while fetching from arXiv API: {str(e)}")
        return None

    def normalize(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Parse arXiv XML string and extract research papers into canonical dictionaries.

        Args:
            raw_data (Any): Raw XML string from the feed.

        Returns:
            List[Dict[str, Any]]: Normalized papers matching the canonical schema.
        """
        if not raw_data:
            logger.warning("No raw data to normalize for arXiv")
            return []

        try:
            root = ET.fromstring(raw_data)
        except ET.ParseError as e:
            logger.error(f"XML parsing error occurred: {str(e)}")
            return []

        normalized_items: List[Dict[str, Any]] = []
        entries = root.findall("atom:entry", ATOM_NAMESPACE)

        for entry in entries:
            # 1. Title
            title_el = entry.find("atom:title", ATOM_NAMESPACE)
            title = " ".join(title_el.text.split()) if title_el is not None and title_el.text else ""

            # 2. Abstract (summary element in Atom feed)
            summary_el = entry.find("atom:summary", ATOM_NAMESPACE)
            abstract = " ".join(summary_el.text.split()) if summary_el is not None and summary_el.text else ""

            # 3. URLs
            id_el = entry.find("atom:id", ATOM_NAMESPACE)
            abstract_url = id_el.text.strip() if id_el is not None and id_el.text else ""
            
            # Extract ArXiv ID (e.g. from http://arxiv.org/abs/2607.12345v1 -> 2607.12345v1)
            arxiv_id = ""
            if "/abs/" in abstract_url:
                arxiv_id = abstract_url.split("/abs/")[-1]

            pdf_url = ""
            for link in entry.findall("atom:link", ATOM_NAMESPACE):
                rel = link.get("rel")
                title_attr = link.get("title")
                href = link.get("href", "")
                content_type = link.get("type", "")
                if title_attr == "pdf" or content_type == "application/pdf":
                    pdf_url = href
                elif rel == "alternate" and not abstract_url:
                    abstract_url = href

            # 4. Authors list
            authors: List[str] = []
            for author in entry.findall("atom:author", ATOM_NAMESPACE):
                name_el = author.find("atom:name", ATOM_NAMESPACE)
                if name_el is not None and name_el.text:
                    authors.append(name_el.text.strip())

            # 5. Dates
            published_el = entry.find("atom:published", ATOM_NAMESPACE)
            published_at_str = published_el.text.strip() if published_el is not None and published_el.text else ""
            published_at = self._parse_date(published_at_str)

            updated_el = entry.find("atom:updated", ATOM_NAMESPACE)
            updated_at_str = updated_el.text.strip() if updated_el is not None and updated_el.text else ""
            updated_at = self._parse_date(updated_at_str)

            # 6. Categories (arxiv tags)
            categories: List[str] = []
            for category in entry.findall("atom:category", ATOM_NAMESPACE):
                term = category.get("term")
                if term:
                    categories.append(term)

            # Combine metadata elements
            metadata = {
                "arxiv_id": arxiv_id,
                "authors": authors,
                "categories": categories,
                "pdf_url": pdf_url,
                "abstract_url": abstract_url,
                "updated_at": updated_at.isoformat() if updated_at else None
            }

            item = {
                "source": "arXiv",
                "source_type": "api",
                "title": title,
                "description": abstract,  # Abstract maps to description
                "url": abstract_url,
                "image_url": None,
                "published_at": published_at,
                "author": ", ".join(authors) if authors else None,
                "category": "Research Papers",
                "raw_content": abstract,
                "metadata": metadata
            }
            normalized_items.append(item)

        return normalized_items

    def validate(self, normalized_item: Dict[str, Any]) -> bool:
        """
        Validate dynamic attributes conform to schema requirements.

        Args:
            normalized_item (Dict[str, Any]): Canonical item format dictionary.

        Returns:
            bool: True if entry is valid, False otherwise.
        """
        title = normalized_item.get("title")
        if not title or not isinstance(title, str) or not title.strip():
            logger.warning("Validation failed: missing or empty title for arXiv entry.")
            return False

        url = normalized_item.get("url")
        if not url or not isinstance(url, str) or not url.strip():
            logger.warning(f"Validation failed: missing or empty url for arXiv entry '{title}'.")
            return False
        if not (url.startswith("http://") or url.startswith("https://")):
            logger.warning(f"Validation failed: invalid url schema format '{url}' for arXiv entry '{title}'.")
            return False

        published_at = normalized_item.get("published_at")
        if not published_at or not isinstance(published_at, datetime):
            logger.warning(f"Validation failed: missing or invalid published_at datetime object for arXiv entry '{title}'.")
            return False

        source = normalized_item.get("source")
        if not source or source != "arXiv":
            logger.warning(f"Validation failed: source name mismatch or missing for arXiv entry '{title}'.")
            return False

        # Verify specific arXiv metadata requirements
        metadata = normalized_item.get("metadata", {})
        if not isinstance(metadata, dict) or not metadata.get("arxiv_id"):
            logger.warning(f"Validation failed: missing arXiv ID in metadata for entry '{title}'.")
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
            # Replace Z timezone abbreviation with +00:00 for compatibility
            cleaned_date = date_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(cleaned_date)
            return dt.astimezone(timezone.utc)
        except ValueError:
            logger.warning(f"Failed to parse datetime string '{date_str}', falling back to current time.")
            return datetime.now(timezone.utc)
