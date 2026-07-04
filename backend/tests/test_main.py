"""
Tests for main FastAPI endpoints.
"""

from fastapi.testclient import TestClient
from backend.app.config import settings


def test_health_check(client: TestClient) -> None:
    """
    Test the /health endpoint.

    Args:
        client (TestClient): Test client fixture.
    """
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == settings.APP_NAME
    assert data["version"] == settings.APP_VERSION
