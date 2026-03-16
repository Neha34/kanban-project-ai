import secrets
import time

import bcrypt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .ratelimit import login_limiter

router = APIRouter()

_SESSION_TTL = 24 * 3600  # 24 hours in seconds

# In-memory session store: token -> (user_id, expires_at)
_sessions: dict[str, tuple[int, float]] = {}


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


class LoginRequest(BaseModel):
    username: str = Field(max_length=128)
    password: str = Field(max_length=256)


def get_current_user(
    session_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not session_token or session_token not in _sessions:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user_id, expires_at = _sessions[session_token]
    if time.time() > expires_at:
        del _sessions[session_token]
        raise HTTPException(status_code=401, detail="Session expired")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


@router.post("/api/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not login_limiter.is_allowed(ip):
        raise HTTPException(status_code=429, detail="Too many login attempts. Please wait a minute.")
    user = db.query(User).filter_by(username=body.username).first()
    if not user or not verify_password(body.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(32)
    _sessions[token] = (user.id, time.time() + _SESSION_TTL)
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/api/register", status_code=201)
def register(body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(status_code=409, detail="Username already taken")
    user = User(username=body.username, password=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    token = secrets.token_hex(32)
    _sessions[token] = (user.id, time.time() + _SESSION_TTL)
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"ok": True}


@router.post("/api/logout")
def logout(response: Response, session_token: str | None = Cookie(default=None)):
    if session_token and session_token in _sessions:
        del _sessions[session_token]
    response.delete_cookie("session_token")
    return {"ok": True}
