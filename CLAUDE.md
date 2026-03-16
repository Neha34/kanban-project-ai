# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A local Kanban board MVP with an AI assistant sidebar. Runs in Docker. Single hardcoded user (`user`/`password`). See `docs/PLAN.md` for the 10-part implementation roadmap and current progress.

## Commands

### Frontend (`cd frontend`)
```bash
npm run dev           # Dev server (port 3000)
npm run build         # Production build
npm run lint          # ESLint
npm run test          # Unit tests (vitest)
npm run test:unit:watch  # Unit tests in watch mode
npm run test:e2e      # Playwright E2E tests
npm run test:all      # Unit + E2E
```

Run a single test file: `npx vitest run src/components/KanbanBoard.test.tsx`

### Backend (`cd backend`)
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Backend uses `uv` for package management (not pip). Install deps: `uv sync`

### Docker
```bash
# Start (builds image, runs container on port 8000)
./scripts/start-mac.sh      # or start-linux.sh
.\scripts\start-windows.ps1

# Stop
./scripts/stop-mac.sh
.\scripts\stop-windows.ps1
```

## Architecture

### Tech Stack
- **Frontend**: Next.js 16 + React 19, TypeScript, Tailwind CSS 4, @dnd-kit (drag-drop), Vitest + Playwright (tests)
- **Backend**: FastAPI + Python 3.12, SQLite (planned), uvicorn, uv package manager
- **AI**: OpenRouter (`openai/gpt-oss-120b`) via `OPENROUTER_API_KEY` env var
- **Infra**: Single Docker container (python:3.12-slim), frontend served as static build by FastAPI

### Frontend Component Architecture

`KanbanBoard` is the central orchestrator — all state lives here. Data flows down as props, up via callbacks.

```
page.tsx
└── KanbanBoard          # All state + drag-drop logic (DndContext, sensors, handlers)
    ├── KanbanColumn     # Drop target, wraps cards in SortableContext
    │   ├── KanbanCard   # Draggable via useSortable; draggableId = cardId or "col-{colId}"
    │   └── NewCardForm  # Toggleable form, calls parent callback
    └── DragOverlay
        └── KanbanCardPreview
```

**Data model** (`src/lib/kanban.ts`):
- `Card`: `{ id, title, details }`
- `Column`: `{ id, title, cardIds: string[] }`
- `BoardData`: `{ columns: Column[], cards: Record<string, Card> }`
- `moveCard(board, activeId, overId)` — handles same-column reorder, cross-column move, and drop-onto-column; drag IDs for columns are prefixed `"col-"` to distinguish from card IDs

### Backend Structure

`backend/app/main.py` — FastAPI app with CORS middleware. Currently: `GET /` (hello world HTML) and `GET /api/health`. Planned: auth, CRUD routes for boards/cards, AI integration endpoint.

### Brand Colors
Yellow `#ecad0a`, Blue `#209dd7`, Purple `#753991`, Navy `#032147`, Gray `#888888`

## Key Docs
- `AGENTS.md` (root) — business requirements, technical decisions, coding standards
- `docs/PLAN.md` — 10-part implementation roadmap with detailed checklists and test criteria
- `frontend/AGENTS.md` — frontend component guide and extension guidelines
