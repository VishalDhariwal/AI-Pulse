"""
Concrete collector for the Anthropic RSS feed.
"""

from typing import Optional
from sqlalchemy.orm import Session
from backend.collectors.rss.base_rss import BaseRSSCollector

DEFAULT_ANTHROPIC_FEED_URL = "https://www.anthropic.com/news/rss"


class AnthropicCollector(BaseRSSCollector):
    """
    Ingests and parses Anthropic news announcements RSS feeds.
    """

    def __init__(self, db: Session, feed_url: Optional[str] = None) -> None:
        """
        Initialize the Anthropic RSS collector.

        Args:
            db (Session): SQLAlchemy database session.
            feed_url (Optional[str]): Custom feed URL, defaults to Anthropic News RSS.
        """
        url = feed_url or DEFAULT_ANTHROPIC_FEED_URL
        super().__init__(db, feed_url=url, source_name="Anthropic Blog")
