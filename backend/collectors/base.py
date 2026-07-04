"""
Abstract base class definition for all data collectors.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List
from sqlalchemy.orm import Session


class BaseCollector(ABC):
    """
    Abstract Base Class that every ingestion collector (RSS, API, Scraper) must implement.
    Ensures a standardized interface for retrieving, normalizing, and validating
    external data sources before inserting into the raw staging tables.
    """

    def __init__(self, db: Session) -> None:
        """
        Initialize the collector with a database session.

        Args:
            db (Session): SQLAlchemy database session.
        """
        self.db = db

    @abstractmethod
    def fetch(self) -> Any:
        """
        Fetch raw unstructured content from the external resource.

        Returns:
            Any: The raw payload (e.g. JSON, XML string, or BeautifulSoup object).
        """
        pass

    @abstractmethod
    def normalize(self, raw_data: Any) -> List[Dict[str, Any]]:
        """
        Convert raw fetched payloads into standard list of dictionaries matching 
        the canonical schema specification.

        Args:
            raw_data (Any): Raw data returned by the fetch step.

        Returns:
            List[Dict[str, Any]]: A list of normalized entries ready for validation.
        """
        pass

    @abstractmethod
    def validate(self, normalized_item: Dict[str, Any]) -> bool:
        """
        Validate a single normalized dictionary structure.
        Checks for mandatory attributes, valid URLs, and supported languages.

        Args:
            normalized_item (Dict[str, Any]): A single normalized entry.

        Returns:
            bool: True if the item is valid, False if it should be rejected.
        """
        pass
