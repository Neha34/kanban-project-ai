import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.main import app

client = TestClient(app, raise_server_exceptions=True)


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

def test_ai_test_missing_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    r = client.get("/api/ai-test")
    assert r.status_code == 503
    assert "not configured" in r.json()["detail"]


# --- Success ---

def test_ai_test_success(monkeypatch):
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

def test_ai_test_upstream_http_error(monkeypatch):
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

def test_ai_test_timeout(monkeypatch):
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

def test_ai_test_malformed_response(monkeypatch):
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
