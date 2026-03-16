# Database design

## Technology choices

**SQLite** — zero-config, file-based, ships with Python. Perfect for a local MVP; no server process required. The DB file is created automatically on first run if it does not exist.

**SQLAlchemy 2.x** — standard Python ORM with full SQLite support, clean declarative model syntax, and a straightforward migration path to Alembic if the schema evolves.

---

## Schema

### Entity overview

```
User
 └── Board  (one per user; UNIQUE on user_id)
      └── Column  (ordered by position)
           └── Card    (ordered by position within column)
```

All child tables cascade-delete from their parent, so removing a User removes all their data without orphan cleanup.

### Tables

#### `users`

| Column        | Type         | Constraints              |
|---------------|--------------|--------------------------|
| id            | INTEGER      | PK, autoincrement        |
| username      | VARCHAR(64)  | NOT NULL, UNIQUE         |
| password_hash | VARCHAR(256) | NOT NULL                 |

For the MVP, only one user exists (`"user"`/`"password"`). The table is designed to support multiple users.

#### `boards`

| Column     | Type     | Constraints                       |
|------------|----------|-----------------------------------|
| id         | INTEGER  | PK, autoincrement                 |
| user_id    | INTEGER  | FK → users.id, NOT NULL, UNIQUE   |
| created_at | DATETIME | NOT NULL, default = now           |
| updated_at | DATETIME | NOT NULL, default = now, on update|

UNIQUE on `user_id` enforces one board per user.

#### `columns`

| Column   | Type        | Constraints                          |
|----------|-------------|--------------------------------------|
| id       | INTEGER     | PK, autoincrement                    |
| board_id | INTEGER     | FK → boards.id CASCADE DELETE        |
| title    | VARCHAR(128)| NOT NULL                             |
| position | INTEGER     | NOT NULL                             |

Index on `(board_id, position)`. `position` is a zero-based integer; the application reorders by updating positions in a transaction.

#### `cards`

| Column    | Type        | Constraints                          |
|-----------|-------------|--------------------------------------|
| id        | INTEGER     | PK, autoincrement                    |
| column_id | INTEGER     | FK → columns.id CASCADE DELETE       |
| title     | VARCHAR(256)| NOT NULL                             |
| details   | TEXT        | NOT NULL, default = ''               |
| position  | INTEGER     | NOT NULL                             |
| created_at| DATETIME    | NOT NULL, default = now              |
| updated_at| DATETIME    | NOT NULL, default = now, on update   |

Index on `(column_id, position)` — the primary query path is always "cards for a column, in order".

---

## JSON board representation

The backend exposes and accepts board state as a single JSON object. This format is also what the AI receives when it reads the board.

```json
{
  "user_id": 1,
  "board_id": 1,
  "columns": [
    {
      "id": 1,
      "title": "Backlog",
      "position": 0,
      "cards": [
        {
          "id": 1,
          "title": "Card title",
          "details": "Optional card details.",
          "position": 0
        }
      ]
    }
  ]
}
```

Cards are nested inside their column. Position values are zero-based integers. The AI uses this same structure when proposing board updates (Part 9).

See `docs/example-board.json` for a full example.

---

## Multi-user isolation

- Every query for board/column/card data joins through `boards.user_id = <authenticated user>`. No cross-user data leaks.
- For the MVP, the single hardcoded user gets one board auto-created on first login.
- Adding a real second user requires only inserting a new row in `users` — no schema change.

---

## Migration strategy

For the MVP, SQLAlchemy's `Base.metadata.create_all()` runs on startup. It creates all tables if they don't exist and is a no-op otherwise.

When a schema change is needed in the future:
1. Add Alembic to the project (`uv add alembic`).
2. Run `alembic init` and point it at the SQLAlchemy models.
3. Generate a migration with `alembic revision --autogenerate`.
4. Apply with `alembic upgrade head`.

For the MVP scope, this is not needed.
