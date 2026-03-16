import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.app import auth
from backend.app.ai import _conversations
from backend.app.auth import hash_password
from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models import User
from backend.app.ratelimit import ai_chat_limiter, login_limiter


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)

    with Session(test_engine) as db:
        db.add(User(username="user", password=hash_password("password")))
        db.add(User(username="other", password=hash_password("otherpass")))
        db.commit()

    def override_db():
        with Session(test_engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    auth._sessions.clear()
    _conversations.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()

    c = TestClient(app, raise_server_exceptions=True)
    c.post("/api/login", json={"username": "user", "password": "password"})
    yield c

    app.dependency_overrides.clear()
    auth._sessions.clear()
    _conversations.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()


def _mock_ai(answer: str = "ok", board_updates: list | None = None):
    payload = {"answer": answer, "board_updates": board_updates or []}
    raw = json.dumps(payload)
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"choices": [{"message": {"content": raw}}]}

    mock_http = AsyncMock()
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=False)
    mock_http.post = AsyncMock(return_value=mock_resp)
    return mock_http


# --- Basic chat ---

def test_ai_chat_returns_answer(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Hello!")):
        r = client.post("/api/ai-chat", json={"message": "Hi"})
    assert r.status_code == 200
    assert r.json()["answer"] == "Hello!"


def test_ai_chat_returns_board(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        r = client.post("/api/ai-chat", json={"message": "Show me the board"})
    board = r.json()["board"]
    assert "columns" in board
    assert len(board["columns"]) == 5


def test_ai_chat_returns_conversation_id(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        r = client.post("/api/ai-chat", json={"message": "Hi"})
    assert "conversation_id" in r.json()
    assert r.json()["conversation_id"]


def test_ai_chat_requires_auth():
    c = TestClient(app, raise_server_exceptions=True)
    r = c.post("/api/ai-chat", json={"message": "Hi"})
    assert r.status_code == 401


# --- Conversation history ---

def test_ai_chat_persists_conversation(client):
    conv_id = None
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("First")):
        r1 = client.post("/api/ai-chat", json={"message": "Hello"})
    conv_id = r1.json()["conversation_id"]

    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Second")):
        r2 = client.post("/api/ai-chat", json={"message": "Again", "conversation_id": conv_id})
    assert r2.json()["conversation_id"] == conv_id

    # History should have 2 turns (4 messages: user+assistant × 2)
    assert len(_conversations[conv_id]["messages"]) == 4


# --- Board updates ---

def test_ai_chat_create_card(client):
    # Get the first column ID
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        board = client.post("/api/ai-chat", json={"message": "x"}).json()["board"]
    col_id = board["columns"][0]["id"]
    original_count = len(board["columns"][0]["cards"])

    updates = [{"operation": "create_card", "column_id": col_id, "title": "AI card", "details": "From AI"}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Created!", updates)):
        r = client.post("/api/ai-chat", json={"message": "Add a card"})

    new_board = r.json()["board"]
    new_count = len(new_board["columns"][0]["cards"])
    assert new_count == original_count + 1
    titles = [c["title"] for c in new_board["columns"][0]["cards"]]
    assert "AI card" in titles


def test_ai_chat_update_card(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        board = client.post("/api/ai-chat", json={"message": "x"}).json()["board"]
    card_id = board["columns"][0]["cards"][0]["id"]

    updates = [{"operation": "update_card", "card_id": card_id, "title": "Renamed by AI", "details": None}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Updated!", updates)):
        r = client.post("/api/ai-chat", json={"message": "Rename it"})

    titles = [c["title"] for c in r.json()["board"]["columns"][0]["cards"]]
    assert "Renamed by AI" in titles


def test_ai_chat_move_card(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        board = client.post("/api/ai-chat", json={"message": "x"}).json()["board"]
    card_id = board["columns"][0]["cards"][0]["id"]
    dst_col_id = board["columns"][1]["id"]

    updates = [{"operation": "move_card", "card_id": card_id, "column_id": dst_col_id, "position": 0}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Moved!", updates)):
        r = client.post("/api/ai-chat", json={"message": "Move it"})

    new_board = r.json()["board"]
    src_ids = [c["id"] for c in new_board["columns"][0]["cards"]]
    dst_ids = [c["id"] for c in new_board["columns"][1]["cards"]]
    assert card_id not in src_ids
    assert card_id in dst_ids


def test_ai_chat_delete_card(client):
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok")):
        board = client.post("/api/ai-chat", json={"message": "x"}).json()["board"]
    card_id = board["columns"][0]["cards"][0]["id"]

    updates = [{"operation": "delete_card", "card_id": card_id}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Deleted!", updates)):
        r = client.post("/api/ai-chat", json={"message": "Delete it"})

    all_ids = [c["id"] for col in r.json()["board"]["columns"] for c in col["cards"]]
    assert card_id not in all_ids


# --- Invalid / unknown IDs are silently skipped ---

def test_ai_chat_invalid_card_id_skipped(client):
    updates = [{"operation": "delete_card", "card_id": 999999}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok", updates)):
        r = client.post("/api/ai-chat", json={"message": "Delete ghost card"})
    assert r.status_code == 200  # no crash


def test_ai_chat_invalid_column_id_skipped(client):
    updates = [{"operation": "create_card", "column_id": 999999, "title": "Ghost", "details": ""}]
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("ok", updates)):
        r = client.post("/api/ai-chat", json={"message": "Create in ghost column"})
    assert r.status_code == 200


# --- Malformed AI response ---

def test_ai_chat_malformed_json_returns_raw(client):
    raw_text = "Sorry, I cannot help with that."
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"choices": [{"message": {"content": raw_text}}]}

    mock_http = AsyncMock()
    mock_http.__aenter__ = AsyncMock(return_value=mock_http)
    mock_http.__aexit__ = AsyncMock(return_value=False)
    mock_http.post = AsyncMock(return_value=mock_resp)

    with patch("backend.app.ai.httpx.AsyncClient", return_value=mock_http):
        r = client.post("/api/ai-chat", json={"message": "Say something bad"})

    assert r.status_code == 200
    assert "trouble" in r.json()["answer"].lower()
    assert "board" in r.json()


# --- Conversation ownership ---

def test_ai_chat_conversation_ownership(client):
    """A second user cannot hijack another user's conversation."""
    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Hi")):
        r = client.post("/api/ai-chat", json={"message": "Hello"})
    conv_id = r.json()["conversation_id"]

    # Log in as a different user
    client.post("/api/logout")
    client.post("/api/login", json={"username": "other", "password": "otherpass"})

    with patch("backend.app.ai.httpx.AsyncClient", return_value=_mock_ai("Hi")):
        r2 = client.post("/api/ai-chat", json={"message": "steal it", "conversation_id": conv_id})

    assert r2.status_code == 403
