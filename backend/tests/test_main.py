import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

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
        db.add(User(username="other", password=hash_password("otherpass")))
        db.commit()

    def override_db():
        with Session(test_engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    auth._sessions.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()

    yield TestClient(app, raise_server_exceptions=True)

    app.dependency_overrides.clear()
    auth._sessions.clear()
    login_limiter.clear()
    ai_chat_limiter.clear()


def _login(client: TestClient, username: str = "user", password: str = "password"):
    client.post("/api/login", json={"username": username, "password": password})


# --- Health ---

def test_health_endpoint(client):
    assert client.get("/api/health").json() == {"status": "ok"}


# --- Auth ---

def test_login_valid(client):
    r = client.post("/api/login", json={"username": "user", "password": "password"})
    assert r.status_code == 200
    assert "session_token" in client.cookies


def test_login_invalid(client):
    r = client.post("/api/login", json={"username": "user", "password": "wrong"})
    assert r.status_code == 401


def test_logout_clears_session(client):
    _login(client)
    client.post("/api/logout")
    r = client.get("/api/board")
    assert r.status_code == 401


def test_board_requires_auth(client):
    assert client.get("/api/board").status_code == 401


def test_create_card_requires_auth(client):
    assert client.post("/api/cards", json={"column_id": 1, "title": "x"}).status_code == 401


# --- Board ---

def test_get_board_creates_default(client):
    _login(client)
    r = client.get("/api/board")
    assert r.status_code == 200
    board = r.json()
    assert len(board["columns"]) == 5
    titles = [c["title"] for c in board["columns"]]
    assert titles == ["Backlog", "Discovery", "In Progress", "Review", "Done"]
    total_cards = sum(len(c["cards"]) for c in board["columns"])
    assert total_cards == 8


def test_get_board_idempotent(client):
    _login(client)
    b1 = client.get("/api/board").json()
    b2 = client.get("/api/board").json()
    assert b1["board_id"] == b2["board_id"]
    assert len(b1["columns"]) == len(b2["columns"])


def test_board_has_name(client):
    _login(client)
    r = client.get("/api/board")
    assert r.status_code == 200
    board = r.json()
    assert "name" in board
    assert isinstance(board["name"], str)


# --- Multi-board ---

def test_list_boards_returns_list(client):
    _login(client)
    client.get("/api/board")  # create default board
    r = client.get("/api/boards")
    assert r.status_code == 200
    boards = r.json()
    assert isinstance(boards, list)
    assert len(boards) >= 1
    assert "id" in boards[0]
    assert "name" in boards[0]


def test_create_new_board(client):
    _login(client)
    r = client.post("/api/boards", json={"name": "Sprint 2"})
    assert r.status_code == 201
    board = r.json()
    assert board["name"] == "Sprint 2"
    assert "id" in board


def test_multiple_boards_per_user(client):
    _login(client)
    client.get("/api/board")  # create default
    r1 = client.post("/api/boards", json={"name": "Board A"})
    r2 = client.post("/api/boards", json={"name": "Board B"})
    assert r1.status_code == 201
    assert r2.status_code == 201

    boards = client.get("/api/boards").json()
    names = [b["name"] for b in boards]
    assert "Board A" in names
    assert "Board B" in names


def test_switch_to_specific_board(client):
    _login(client)
    r = client.post("/api/boards", json={"name": "Second Board"})
    board_id = r.json()["id"]

    r2 = client.get(f"/api/board?board_id={board_id}")
    assert r2.status_code == 200
    assert r2.json()["board_id"] == board_id
    assert r2.json()["name"] == "Second Board"


def test_rename_board(client):
    _login(client)
    b = client.get("/api/board").json()
    board_id = b["board_id"]

    r = client.patch(f"/api/boards/{board_id}", json={"name": "Renamed Board"})
    assert r.status_code == 200
    assert r.json()["name"] == "Renamed Board"


def test_delete_board(client):
    _login(client)
    r = client.post("/api/boards", json={"name": "Temp Board"})
    board_id = r.json()["id"]

    r2 = client.delete(f"/api/boards/{board_id}")
    assert r2.status_code == 204

    boards = client.get("/api/boards").json()
    assert not any(b["id"] == board_id for b in boards)


def test_cannot_access_other_users_board(client):
    _login(client, "user", "password")
    board = client.get("/api/board").json()
    board_id = board["board_id"]

    client.post("/api/logout")
    _login(client, "other", "otherpass")

    r = client.get(f"/api/board?board_id={board_id}")
    assert r.status_code == 404


# --- Cards ---

def test_create_card(client):
    _login(client)
    board = client.get("/api/board").json()
    col_id = board["columns"][0]["id"]
    r = client.post("/api/cards", json={"column_id": col_id, "title": "New card", "details": "Details"})
    assert r.status_code == 201
    card = r.json()
    assert card["title"] == "New card"
    assert card["column_id"] == col_id


def test_update_card_title_and_details(client):
    _login(client)
    board = client.get("/api/board").json()
    card_id = board["columns"][0]["cards"][0]["id"]
    r = client.patch(f"/api/cards/{card_id}", json={"title": "Updated", "details": "New details"})
    assert r.status_code == 200
    assert r.json()["title"] == "Updated"
    assert r.json()["details"] == "New details"


def test_move_card_to_another_column(client):
    _login(client)
    board = client.get("/api/board").json()
    src_col = board["columns"][0]
    dst_col = board["columns"][1]
    card_id = src_col["cards"][0]["id"]

    r = client.patch(f"/api/cards/{card_id}", json={"column_id": dst_col["id"], "position": 0})
    assert r.status_code == 200
    assert r.json()["column_id"] == dst_col["id"]
    assert r.json()["position"] == 0

    refreshed = client.get("/api/board").json()
    src_ids = [c["id"] for c in refreshed["columns"][0]["cards"]]
    dst_ids = [c["id"] for c in refreshed["columns"][1]["cards"]]
    assert card_id not in src_ids
    assert card_id in dst_ids


def test_delete_card(client):
    _login(client)
    board = client.get("/api/board").json()
    card_id = board["columns"][0]["cards"][0]["id"]

    r = client.delete(f"/api/cards/{card_id}")
    assert r.status_code == 204

    refreshed = client.get("/api/board").json()
    all_ids = [c["id"] for col in refreshed["columns"] for c in col["cards"]]
    assert card_id not in all_ids


def test_delete_renumbers_positions(client):
    _login(client)
    board = client.get("/api/board").json()
    col = board["columns"][0]
    assert len(col["cards"]) >= 2
    first_card_id = col["cards"][0]["id"]

    client.delete(f"/api/cards/{first_card_id}")

    refreshed = client.get("/api/board").json()
    positions = [c["position"] for c in refreshed["columns"][0]["cards"]]
    assert positions == list(range(len(positions)))


# --- Data isolation ---

def test_users_cannot_see_each_others_boards(client):
    _login(client, "user", "password")
    board_user = client.get("/api/board").json()

    client.post("/api/logout")
    _login(client, "other", "otherpass")
    board_other = client.get("/api/board").json()

    assert board_user["board_id"] != board_other["board_id"]


def test_cannot_delete_another_users_card(client):
    _login(client, "user", "password")
    board_user = client.get("/api/board").json()
    user_card_id = board_user["columns"][0]["cards"][0]["id"]

    client.post("/api/logout")
    _login(client, "other", "otherpass")
    client.get("/api/board")  # create other's board

    r = client.delete(f"/api/cards/{user_card_id}")
    assert r.status_code == 404


# --- Register ---

def test_register_new_user(client):
    r = client.post("/api/register", json={"username": "newuser", "password": "pass123"})
    assert r.status_code == 201
    assert "session_token" in client.cookies


def test_register_duplicate_username(client):
    r = client.post("/api/register", json={"username": "user", "password": "anything"})
    assert r.status_code == 409


def test_registered_user_gets_own_board(client):
    client.post("/api/register", json={"username": "alice", "password": "pass"})
    board = client.get("/api/board").json()
    assert len(board["columns"]) == 5


# --- Columns ---

def test_rename_column(client):
    _login(client)
    board = client.get("/api/board").json()
    col_id = board["columns"][0]["id"]
    r = client.patch(f"/api/columns/{col_id}", json={"title": "Todo"})
    assert r.status_code == 200
    assert r.json()["title"] == "Todo"
