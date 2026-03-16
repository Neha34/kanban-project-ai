import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app import auth
from backend.app.auth import hash_password
from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models import User
from backend.app.ratelimit import ai_chat_limiter, login_limiter


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)

    with Session(test_engine) as db:
        db.add(User(username="user", password=hash_password("password")))
        db.commit()

    def override_db():
        with Session(test_engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    auth._sessions.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()

    c = TestClient(app, raise_server_exceptions=True)
    c.post("/api/login", json={"username": "user", "password": "password"})
    yield c

    app.dependency_overrides.clear()
    auth._sessions.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()


def _mock_response(status_code: int, json_data: dict):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    mock.text = str(json_data)
    return mock


def _ok_response(answer: str = "4"):
    return _mock_response(
        200,
        {"choices": [{"message": {"content": answer}}]},
    )


# --- Missing API key ---

def test_ai_test_missing_key(client, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    r = client.get("/api/ai-test")
    assert r.status_code == 503
    assert "not configured" in r.json()["detail"]


# --- Requires auth ---

def test_ai_test_requires_auth():
    c = TestClient(app, raise_server_exceptions=True)
    r = c.get("/api/ai-test")
    assert r.status_code == 401


# --- Success ---

def test_ai_test_success(client, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    mock_post = AsyncMock(return_value=_ok_response("4"))
    mock_client_instance = AsyncMock()
    mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
    mock_client_instance.__aexit__ = AsyncMock(return_value=False)
    mock_client_instance.post = mock_post

    with patch("backend.app.ai.httpx.AsyncClient", return_value=mock_client_instance):
        r = client.get("/api/ai-test")

    assert r.status_code == 200
    assert r.json()["answer"] == "4"


# --- HTTP error from OpenRouter ---

def test_ai_test_upstream_http_error(client, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    mock_post = AsyncMock(return_value=_mock_response(500, {"error": "internal"}))
    mock_client_instance = AsyncMock()
    mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
    mock_client_instance.__aexit__ = AsyncMock(return_value=False)
    mock_client_instance.post = mock_post

    with patch("backend.app.ai.httpx.AsyncClient", return_value=mock_client_instance):
        r = client.get("/api/ai-test")

    assert r.status_code == 503
    assert "error" in r.json()["detail"].lower()


# --- Timeout ---

def test_ai_test_timeout(client, monkeypatch):
    import httpx as _httpx

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    mock_post = AsyncMock(side_effect=_httpx.TimeoutException("timed out"))
    mock_client_instance = AsyncMock()
    mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
    mock_client_instance.__aexit__ = AsyncMock(return_value=False)
    mock_client_instance.post = mock_post

    with patch("backend.app.ai.httpx.AsyncClient", return_value=mock_client_instance):
        r = client.get("/api/ai-test")

    assert r.status_code == 503
    assert "timed out" in r.json()["detail"].lower()


# --- Malformed response ---

def test_ai_test_malformed_response(client, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    mock_post = AsyncMock(return_value=_mock_response(200, {"unexpected": "shape"}))
    mock_client_instance = AsyncMock()
    mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
    mock_client_instance.__aexit__ = AsyncMock(return_value=False)
    mock_client_instance.post = mock_post

    with patch("backend.app.ai.httpx.AsyncClient", return_value=mock_client_instance):
        r = client.get("/api/ai-test")

    assert r.status_code == 503
    assert "unexpected" in r.json()["detail"].lower()
