"""
Concrete collector for the Google DeepMind RSS feed.
"""

from typing import Optional
from sqlalchemy.orm import Session
from backend.collectors.rss.base_rss import BaseRSSCollector

DEFAULT_DEEPMIND_FEED_URL = "https://deepmind.google/blog/rss.xml"


class DeepMindCollector(BaseRSSCollector):
    """
    Ingests and parses Google DeepMind blog RSS feeds.
    """

    def __init__(self, db: Session, feed_url: Optional[str] = None) -> None:
        """
        Initialize the Google DeepMind RSS collector.

        Args:
            db (Session): SQLAlchemy database session.
            feed_url (Optional[str]): Custom feed URL, defaults to DeepMind blog RSS.
        """
        url = feed_url or DEFAULT_DEEPMIND_FEED_URL
        super().__init__(db, feed_url=url, source_name="Google DeepMind")
