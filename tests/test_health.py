"""Tests for the health check endpoint and unknown routes."""


def test_health_returns_ok(client):
    """Check that /health answers 200 with status ok.

    @param client: HTTP test client.
    @type client: TestClient
    """
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_unknown_route_returns_404(client):
    """Check that an unknown route answers 404.

    @param client: HTTP test client.
    @type client: TestClient
    """
    response = client.get("/api/v1/no-existe")
    assert response.status_code == 404
