"""
Concrete collector for the OpenAI RSS feed.
"""

from typing import Optional
from sqlalchemy.orm import Session
from backend.collectors.rss.base_rss import BaseRSSCollector

DEFAULT_OPENAI_FEED_URL = "https://openai.com/news/rss/"


class OpenAICollector(BaseRSSCollector):
    """
    Ingests and parses OpenAI News Room RSS feeds.
    """

    def __init__(self, db: Session, feed_url: Optional[str] = None) -> None:
        """
        Initialize the OpenAI RSS collector.

        Args:
            db (Session): SQLAlchemy database session.
            feed_url (Optional[str]): Custom feed URL, defaults to OpenAI News RSS.
        """
        url = feed_url or DEFAULT_OPENAI_FEED_URL
        super().__init__(db, feed_url=url, source_name="OpenAI Blog")
