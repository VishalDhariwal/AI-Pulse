"""
Unit tests for base collector abstract class and staging model registration.
"""

from typing import Any, Dict, List
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.models.base import Base
from backend.collectors.base import BaseCollector


class MockCollector(BaseCollector):
    """
    A mock collector subclass for testing abstract interface workflows.
    """

    def fetch(self) -> Any:
        return "<xml><title>Test title</title><url>http://example.com</url></xml>"

    def normalize(self, raw_data: Any) -> List[Dict[str, Any]]:
        return [{
            "title": "Normalized title",
            "url": "http://example.com/item",
            "raw_content": raw_data
        }]

    def validate(self, normalized_item: Dict[str, Any]) -> bool:
        if not normalized_item.get("title"):
            return False
        if not normalized_item.get("url"):
            return False
        return True


def test_base_collector_cannot_be_instantiated() -> None:
    """
    Verify that the abstract BaseCollector class raises a TypeError
    if instantiated directly.
    """
    # Create a mock session object
    engine = create_engine("sqlite://")
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    with pytest.raises(TypeError) as excinfo:
        BaseCollector(db=session)  # type: ignore

    assert "Can't instantiate abstract class BaseCollector" in str(excinfo.value)
    session.close()


def test_mock_collector_subclass() -> None:
    """
    Verify that a concrete subclass of BaseCollector correctly implements
    and runs the fetch, normalize, and validate steps.
    """
    engine = create_engine("sqlite://")
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    collector = MockCollector(db=session)
    raw_payload = collector.fetch()
    assert "Test title" in raw_payload

    normalized_list = collector.normalize(raw_payload)
    assert len(normalized_list) == 1
    item = normalized_list[0]
    assert item["title"] == "Normalized title"
    assert item["url"] == "http://example.com/item"

    is_valid = collector.validate(item)
    assert is_valid is True

    # Validate fail check
    invalid_item = {"title": "", "url": ""}
    assert collector.validate(invalid_item) is False

    session.close()


def test_staging_model_registration() -> None:
    """
    Verify that the RawIngestedItem staging model is correctly registered
    within the SQLAlchemy metadata tables collection.
    """
    assert "raw_ingested_items" in Base.metadata.tables
    table = Base.metadata.tables["raw_ingested_items"]
    assert table.columns["url"] is not None
    assert table.columns["processing_status"] is not None
