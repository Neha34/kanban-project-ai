import json
import logging
import os
import re
import secrets
import time
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from .auth import get_current_user
from .board import _get_or_create_first_board, _serialize_board
from .database import get_db
from .models import Card, Column, User
from .ratelimit import ai_chat_limiter

logger = logging.getLogger(__name__)
router = APIRouter()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b:free"

_CONV_TTL = 2 * 3600  # 2 hours


# ---------------------------------------------------------------------------
# Structured output schema
# ---------------------------------------------------------------------------

class CreateCardOp(BaseModel):
    operation: Literal["create_card"]
    column_id: int
    title: str
    details: str = ""


class UpdateCardOp(BaseModel):
    operation: Literal["update_card"]
    card_id: int
    title: str | None = None
    details: str | None = None


class MoveCardOp(BaseModel):
    operation: Literal["move_card"]
    card_id: int
    column_id: int
    position: int | None = None


class DeleteCardOp(BaseModel):
    operation: Literal["delete_card"]
    card_id: int


BoardOperation = Annotated[
    CreateCardOp | UpdateCardOp | MoveCardOp | DeleteCardOp,
    Field(discriminator="operation"),
]


class AiResponse(BaseModel):
    answer: str
    board_updates: list[BoardOperation] = []


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


# In-memory conversation store: conv_id -> {messages, user_id, created_at}
_conversations: dict[str, dict] = {}


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

def _build_system_prompt(board_json: str) -> str:
    return f"""You are a Kanban board assistant. Help the user manage their project tasks.

Respond ONLY with a JSON object — no markdown fences, no text outside JSON:
{{
  "answer": "<natural language response to the user>",
  "board_updates": [
    // Only include when the user explicitly requests board changes.
    // Allowed operations:
    // {{"operation": "create_card",  "column_id": <int>, "title": "<str>", "details": "<str>"}}
    // {{"operation": "update_card",  "card_id": <int>,   "title": "<str|null>", "details": "<str|null>"}}
    // {{"operation": "move_card",    "card_id": <int>,   "column_id": <int>, "position": <int|null>}}
    // {{"operation": "delete_card",  "card_id": <int>}}
  ]
}}

Use real IDs from the board JSON below. Leave board_updates as [] if no changes are needed.

Current board:
{board_json}"""


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    return m.group(1) if m else text


# ---------------------------------------------------------------------------
# Board update application
# ---------------------------------------------------------------------------

def _apply_board_updates(ops: list, board, db: Session) -> None:
    """Apply AI-requested operations to the DB. Skips invalid ops rather than raising."""
    board_col_ids = {col.id for col in board.columns}
    board_card_ids = {card.id for col in board.columns for card in col.cards}

    for op in ops:
        try:
            if isinstance(op, CreateCardOp):
                if op.column_id not in board_col_ids:
                    logger.warning("create_card skipped: column %d not in board", op.column_id)
                    continue
                col = db.get(Column, op.column_id)
                db.add(Card(
                    column_id=op.column_id,
                    title=op.title,
                    details=op.details,
                    position=len(col.cards),
                ))

            elif isinstance(op, UpdateCardOp):
                if op.card_id not in board_card_ids:
                    logger.warning("update_card skipped: card %d not in board", op.card_id)
                    continue
                card = db.get(Card, op.card_id)
                if op.title is not None:
                    card.title = op.title
                if op.details is not None:
                    card.details = op.details

            elif isinstance(op, MoveCardOp):
                if op.card_id not in board_card_ids:
                    logger.warning("move_card skipped: card %d not in board", op.card_id)
                    continue
                if op.column_id not in board_col_ids:
                    logger.warning("move_card skipped: column %d not in board", op.column_id)
                    continue
                card = db.get(Card, op.card_id)
                src_col = db.get(Column, card.column_id)
                tgt_col = db.get(Column, op.column_id)

                if src_col.id != tgt_col.id:
                    # Renumber source column without the moved card
                    for i, c in enumerate(sorted(
                        [c for c in src_col.cards if c.id != op.card_id],
                        key=lambda c: c.position,
                    )):
                        c.position = i

                tgt_siblings = sorted(
                    [c for c in tgt_col.cards if c.id != op.card_id],
                    key=lambda c: c.position,
                )
                insert_at = op.position if op.position is not None else len(tgt_siblings)
                insert_at = max(0, min(insert_at, len(tgt_siblings)))
                tgt_siblings.insert(insert_at, card)
                card.column_id = op.column_id
                for i, c in enumerate(tgt_siblings):
                    c.position = i

            elif isinstance(op, DeleteCardOp):
                if op.card_id not in board_card_ids:
                    logger.warning("delete_card skipped: card %d not in board", op.card_id)
                    continue
                card = db.get(Card, op.card_id)
                col = db.get(Column, card.column_id)
                remaining = sorted(
                    [c for c in col.cards if c.id != op.card_id],
                    key=lambda c: c.position,
                )
                db.delete(card)
                for i, c in enumerate(remaining):
                    c.position = i

        except Exception as exc:
            logger.error("AI board op %s failed: %s", op, exc)

    db.commit()


# ---------------------------------------------------------------------------
# OpenRouter HTTP client
# ---------------------------------------------------------------------------

async def _call_openrouter(messages: list[dict]) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="AI service not configured")

    payload = {"model": DEFAULT_MODEL, "messages": messages}
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                json=payload,
                headers=headers,
            )
    except httpx.TimeoutException as exc:
        logger.error("OpenRouter timed out: %s", exc)
        raise HTTPException(status_code=503, detail="AI service timed out")
    except httpx.RequestError as exc:
        logger.error("OpenRouter request error: %s", exc)
        raise HTTPException(status_code=503, detail="AI service unavailable")

    if r.status_code == 429:
        logger.warning("OpenRouter rate-limited: %s", r.text)
        raise HTTPException(status_code=503, detail="AI model is rate-limited — please wait a moment and try again.")
    if r.status_code != 200:
        logger.error("OpenRouter returned %s: %s", r.status_code, r.text)
        raise HTTPException(status_code=503, detail="AI service returned an error")

    try:
        return r.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, ValueError) as exc:
        logger.error("Unexpected OpenRouter response: %s — %s", exc, r.text)
        raise HTTPException(status_code=503, detail="AI service returned unexpected data")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/api/ai-test")
async def ai_test(user: User = Depends(get_current_user)):
    answer = await _call_openrouter([{"role": "user", "content": "What is 2+2?"}])
    return {"answer": answer}


@router.post("/api/ai-chat")
async def ai_chat(
    body: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not ai_chat_limiter.is_allowed(str(user.id)):
        raise HTTPException(status_code=429, detail="Too many AI requests. Please wait a moment.")

    board = _get_or_create_first_board(user, db)
    board_json = json.dumps(_serialize_board(board), indent=2)

    # Resolve or create conversation, enforcing ownership and TTL
    conv_id = body.conversation_id
    entry = _conversations.get(conv_id) if conv_id else None

    if entry is not None:
        if entry["user_id"] != user.id:
            raise HTTPException(status_code=403, detail="Conversation belongs to another user")
        if time.time() - entry["created_at"] > _CONV_TTL:
            del _conversations[conv_id]
            entry = None

    if entry is None:
        conv_id = secrets.token_hex(16)
        entry = {"messages": [], "user_id": user.id, "created_at": time.time()}
        _conversations[conv_id] = entry

    history = entry["messages"]
    system_msg = {"role": "system", "content": _build_system_prompt(board_json)}
    user_msg = {"role": "user", "content": body.message}
    messages = [system_msg] + history + [user_msg]

    raw = await _call_openrouter(messages)

    # Parse structured response
    try:
        parsed = AiResponse.model_validate_json(_strip_json_fences(raw))
    except (ValidationError, ValueError) as exc:
        logger.error("AI response parse error: %s — raw: %s", exc, raw)
        history.append(user_msg)
        history.append({"role": "assistant", "content": raw})
        return {
            "answer": "I had trouble understanding that response. Please try again.",
            "board": _serialize_board(board),
            "conversation_id": conv_id,
        }

    # Apply board updates
    if parsed.board_updates:
        _apply_board_updates(parsed.board_updates, board, db)
        db.expire(board)

    # Persist conversation turn
    history.append(user_msg)
    history.append({"role": "assistant", "content": raw})

    return {
        "answer": parsed.answer,
        "board": _serialize_board(board),
        "conversation_id": conv_id,
    }
