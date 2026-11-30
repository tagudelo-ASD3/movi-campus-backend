def test_health_returns_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_unknown_route_returns_404(client):
    response = client.get("/api/v1/no-existe")
    assert response.status_code == 404
