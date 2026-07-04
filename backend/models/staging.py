"""
Database schema models for raw ingested staging data.
"""

from typing import Optional, Dict, Any
from sqlalchemy import String, Text, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.models.base import Base, TimestampMixin
from backend.models.core import Source


class RawIngestedItem(Base, TimestampMixin):
    """
    Immutable staging area database table for newly collected raw payloads.
    Stores unstructured raw data from RSS feeds, APIs, and web scrapers.
    """
    __tablename__ = "raw_ingested_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    url: Mapped[str] = mapped_column(String(1024), index=True, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    raw_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, completed, failed
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped[Optional[Source]] = relationship("Source", back_populates="raw_items")
