import secrets

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

router = APIRouter()

# In-memory session store: token -> user_id. Fine for single-container MVP.
_sessions: dict[str, int] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


def get_current_user(
    session_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not session_token or session_token not in _sessions:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = db.get(User, _sessions[session_token])
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


@router.post("/api/login")
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(username=body.username).first()
    if not user or user.password != body.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(32)
    _sessions[token] = user.id
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/api/register", status_code=201)
def register(body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(status_code=409, detail="Username already taken")
    user = User(username=body.username, password=body.password)
    db.add(user)
    db.commit()
    db.refresh(user)
    token = secrets.token_hex(32)
    _sessions[token] = user.id
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/api/logout")
def logout(response: Response, session_token: str | None = Cookie(default=None)):
    if session_token and session_token in _sessions:
        del _sessions[session_token]
    response.delete_cookie("session_token")
    return {"ok": True}
