"""
Pytest configuration and shared fixtures for the AI Pulse test suite.
"""

from typing import Generator
import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    """
    Fixture providing a test client for FastAPI endpoints.

    Yields:
        TestClient: An instance of FastAPI TestClient.
    """
    with TestClient(app) as test_client:
        yield test_client
