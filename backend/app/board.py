import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .auth import get_current_user
from .database import get_db
from .models import Board, Card, Column, User

logger = logging.getLogger(__name__)

router = APIRouter()

_DEFAULT_COLUMNS = ["Backlog", "Discovery", "In Progress", "Review", "Done"]
_DEFAULT_CARDS = [
    (0, "Align roadmap themes", "Draft quarterly themes with impact statements and metrics."),
    (0, "Gather customer signals", "Review support tags, sales notes, and churn feedback."),
    (1, "Prototype analytics view", "Sketch initial dashboard layout and key drill-downs."),
    (2, "Refine status language", "Standardize column labels and tone across the board."),
    (2, "Design card layout", "Add hierarchy and spacing for scanning dense lists."),
    (3, "QA micro-interactions", "Verify hover, focus, and loading states."),
    (4, "Ship marketing page", "Final copy approved and asset pack delivered."),
    (4, "Close onboarding sprint", "Document release notes and share internally."),
]


def _serialize_board(board: Board) -> dict:
    return {
        "user_id": board.user_id,
        "board_id": board.id,
        "name": board.name,
        "columns": [
            {
                "id": col.id,
                "title": col.title,
                "position": col.position,
                "cards": [
                    {
                        "id": card.id,
                        "title": card.title,
                        "details": card.details,
                        "position": card.position,
                    }
                    for card in col.cards
                ],
            }
            for col in board.columns
        ],
    }


def _create_board(user: User, db: Session, name: str = "My Board") -> Board:
    board = Board(user_id=user.id, name=name)
    db.add(board)
    db.flush()

    cols = []
    for i, title in enumerate(_DEFAULT_COLUMNS):
        col = Column(board_id=board.id, title=title, position=i)
        db.add(col)
        cols.append(col)
    db.flush()

    col_counts: dict[int, int] = {i: 0 for i in range(len(cols))}
    for col_idx, title, details in _DEFAULT_CARDS:
        db.add(Card(
            column_id=cols[col_idx].id,
            title=title,
            details=details,
            position=col_counts[col_idx],
        ))
        col_counts[col_idx] += 1

    db.commit()
    db.refresh(board)
    return board


def _get_or_create_first_board(user: User, db: Session) -> Board:
    board = db.query(Board).filter_by(user_id=user.id).first()
    if board:
        return board
    return _create_board(user, db)


def _renumber(cards: list[Card]) -> None:
    for i, card in enumerate(sorted(cards, key=lambda c: c.position)):
        card.position = i


# --- Board management ---

@router.get("/api/boards")
def list_boards(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    boards = db.query(Board).filter_by(user_id=user.id).order_by(Board.id).all()
    return [{"id": b.id, "name": b.name} for b in boards]


class BoardCreate(BaseModel):
    name: str = Field(default="New Board", max_length=200)


@router.post("/api/boards", status_code=201)
def create_board(
    body: BoardCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = _create_board(user, db, name=body.name)
    return {"id": board.id, "name": board.name}


class BoardUpdate(BaseModel):
    name: str = Field(max_length=200)


@router.patch("/api/boards/{board_id}")
def rename_board(
    board_id: int,
    body: BoardUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = db.get(Board, board_id)
    if not board or board.user_id != user.id:
        raise HTTPException(404, "Board not found")
    board.name = body.name
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error renaming board: %s", exc)
        raise HTTPException(500, "Database error")
    return {"id": board.id, "name": board.name}


@router.delete("/api/boards/{board_id}", status_code=204)
def delete_board(
    board_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    board = db.get(Board, board_id)
    if not board or board.user_id != user.id:
        raise HTTPException(404, "Board not found")
    db.delete(board)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error deleting board: %s", exc)
        raise HTTPException(500, "Database error")


@router.get("/api/board")
def get_board(
    board_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if board_id is not None:
        board = db.get(Board, board_id)
        if not board or board.user_id != user.id:
            raise HTTPException(404, "Board not found")
    else:
        board = _get_or_create_first_board(user, db)
    return _serialize_board(board)


# --- Cards ---

class CardCreate(BaseModel):
    column_id: int
    title: str = Field(max_length=500)
    details: str = Field("", max_length=10000)


@router.post("/api/cards", status_code=201)
def create_card(
    body: CardCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    col = db.get(Column, body.column_id)
    if not col or col.board.user_id != user.id:
        raise HTTPException(404, "Column not found")
    card = Card(
        column_id=col.id,
        title=body.title,
        details=body.details,
        position=len(col.cards),
    )
    db.add(card)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error creating card: %s", exc)
        raise HTTPException(500, "Database error")
    db.refresh(card)
    return {"id": card.id, "column_id": card.column_id, "title": card.title, "details": card.details, "position": card.position}


class CardUpdate(BaseModel):
    title: str | None = Field(None, max_length=500)
    details: str | None = Field(None, max_length=10000)
    column_id: int | None = None
    position: int | None = None


@router.patch("/api/cards/{card_id}")
def update_card(
    card_id: int,
    body: CardUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = db.get(Card, card_id)
    if not card or card.column is None or card.column.board.user_id != user.id:
        raise HTTPException(404, "Card not found")

    if body.title is not None:
        card.title = body.title
    if body.details is not None:
        card.details = body.details

    if body.column_id is not None or body.position is not None:
        target_col_id = body.column_id if body.column_id is not None else card.column_id
        target_col = db.get(Column, target_col_id)
        if not target_col or target_col.board.user_id != user.id:
            raise HTTPException(404, "Column not found")

        # Remove card from its current column list
        src_cards = sorted(
            [c for c in card.column.cards if c.id != card.id],
            key=lambda c: c.position,
        )
        for i, c in enumerate(src_cards):
            c.position = i

        # Insert into target column at requested position
        if target_col_id == card.column_id:
            tgt_cards = src_cards
        else:
            tgt_cards = sorted(target_col.cards, key=lambda c: c.position)

        insert_at = body.position if body.position is not None else len(tgt_cards)
        insert_at = max(0, min(insert_at, len(tgt_cards)))
        tgt_cards.insert(insert_at, card)
        for i, c in enumerate(tgt_cards):
            c.position = i

        card.column_id = target_col_id

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error updating card: %s", exc)
        raise HTTPException(500, "Database error")
    db.refresh(card)
    return {"id": card.id, "column_id": card.column_id, "title": card.title, "details": card.details, "position": card.position}


@router.delete("/api/cards/{card_id}", status_code=204)
def delete_card(
    card_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = db.get(Card, card_id)
    if not card or card.column is None or card.column.board.user_id != user.id:
        raise HTTPException(404, "Card not found")

    remaining = sorted(
        [c for c in card.column.cards if c.id != card.id],
        key=lambda c: c.position,
    )
    for i, c in enumerate(remaining):
        c.position = i

    db.delete(card)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error deleting card: %s", exc)
        raise HTTPException(500, "Database error")


# --- Columns ---

class ColumnUpdate(BaseModel):
    title: str = Field(max_length=200)


@router.patch("/api/columns/{column_id}")
def update_column(
    column_id: int,
    body: ColumnUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    col = db.get(Column, column_id)
    if not col or col.board.user_id != user.id:
        raise HTTPException(404, "Column not found")
    col.title = body.title
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("DB error renaming column: %s", exc)
        raise HTTPException(500, "Database error")
    return {"id": col.id, "title": col.title, "position": col.position}
