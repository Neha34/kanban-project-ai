from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_read_root_returns_200() -> None:
    response = client.get("/")
    assert response.status_code == 200


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
