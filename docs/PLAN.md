# High level steps for project

This document is the single, detailed plan for the MVP. We will work **strictly part-by-part in order**, and you will **sign off at the end of each part** before moving on.

For each part:
- **Checklist**: Very fine-grained steps for implementation.
- **Tests**: Both behavioral (user-centric) and technical (HTTP, DB, etc).
- **Success criteria**: Clear, minimal conditions for sign-off.

---

## Part 1: Plan

Enrich this document to plan out each of these parts in detail, with substeps listed out as a checklist to be checked off by the agent, and with tests and success critieria for each. Also create an `AGENTS.md` file inside the `frontend` directory that describes the existing code there. Ensure the user checks and approves the plan.

### Checklist
- [ ] Review existing repository structure (top-level dirs: `frontend`, `backend`, `docs`, `scripts`, etc.).
- [ ] Confirm high-level business requirements match `AGENTS.md` at repo root.
- [ ] Expand `PLAN.md` (this file) with:
  - [ ] Detailed subsections for Parts 1–10.
  - [ ] Fine-grained checklists under each part.
  - [ ] Behavioral and technical tests for each part.
  - [ ] Clear success criteria for each part.
- [ ] Identify and document any cross-part dependencies (e.g., DB schema depends on login model).
- [ ] Define testing stack:
  - [ ] Backend: FastAPI + `pytest` + HTTP client (e.g., `httpx` or `TestClient`).
  - [ ] Frontend: Next.js + Jest + React Testing Library.
  - [ ] Minimum coverage target of **≥80%** for key backend and frontend modules.
- [ ] Define high-level error-handling philosophy (surface clear messages to the user, avoid leaking internals).
- [ ] Document non-goals (implicitly none beyond scope limits) and focus on MVP features only.
- [ ] Inspect existing `frontend` app:
  - [ ] List main pages and routes.
  - [ ] List main components (especially Kanban-related).
  - [ ] Note current state management approach (local state, context, etc.).
- [ ] Create `frontend/AGENTS.md`:
  - [ ] Describe overall frontend architecture (pages, layout, routing).
  - [ ] Walk through most significant components and their responsibilities.
  - [ ] Document how the current demo Kanban is composed and how data flows.
  - [ ] Note any patterns or conventions to follow when extending the UI.
- [ ] Review this enriched `PLAN.md` with the user.
- [ ] Capture any requested adjustments and update `PLAN.md`.
- [ ] Obtain explicit user sign-off for Part 1.

### Tests
- **Behavioral tests**
  - [ ] A new contributor can read `PLAN.md` and clearly understand:
    - [ ] The sequence of work (Parts 1–10).
    - [ ] What “done” means for each part.
    - [ ] Where to find details about frontend architecture (`frontend/AGENTS.md`).
  - [ ] A human developer can answer, without guessing:
    - [ ] Which testing tools to use for backend and frontend.
    - [ ] How strict coverage expectations are.
    - [ ] How AI integration and DB work will be approached at a high level.
- **Technical/consistency checks**
  - [ ] `PLAN.md` references only existing or planned directories and files.
  - [ ] No contradictions between this plan and root-level `AGENTS.md`.
  - [ ] `frontend/AGENTS.md` accurately reflects the current code (no obsolete references).

### Success criteria
- **Plan completeness**:
  - [ ] All Parts 1–10 have detailed checklists, tests, and success criteria.
  - [ ] Testing tools and coverage targets are explicitly documented.
- **Documentation readiness**:
  - [ ] `frontend/AGENTS.md` gives a clear walkthrough of most components and how they fit together.
- **Approval**:
  - [ ] User explicitly confirms Part 1 is approved and ready to implement.

---

## Part 2: Scaffolding

Set up the Docker infrastructure, the backend in `backend/` with FastAPI, and write the start and stop scripts in the `scripts/` directory. This should serve example static HTML to confirm that a “hello world” example works running locally and also make an API call.

### Checklist
- [ ] Create `backend/` structure:
  - [ ] `backend/app/main.py` (FastAPI entrypoint).
  - [ ] `backend/app/dependencies/__init__.py` if needed later.
  - [ ] `backend/app/api/__init__.py` and `backend/app/api/routes.py` (or similar).
  - [ ] `backend/app/static/` directory for basic static assets.
  - [ ] `backend/app/templates/` only if server-side templates are used.
  - [ ] `backend/pyproject.toml` or `requirements.txt` (aligned with `uv` usage later in Docker).
- [ ] Implement minimal FastAPI app:
  - [ ] Root route `/` that serves a static HTML “hello world” page (from `static/` or a simple response).
  - [ ] A simple JSON API route (e.g., `GET /api/health` returning `{ "status": "ok" }`).
- [ ] Add CORS configuration with reasonable defaults (even if not strictly needed yet).
- [ ] Set up Docker infrastructure:
  - [ ] Create top-level `Dockerfile`:
    - [ ] Use Python base image.
    - [ ] Install `uv` package manager.
    - [ ] Install backend dependencies with `uv`.
    - [ ] Expose appropriate port (e.g., 8000).
    - [ ] Run FastAPI app with `uvicorn` as default command.
  - [ ] Add `.dockerignore` to avoid copying unnecessary files (e.g., `__pycache__`, `.git`, `node_modules`).
- [ ] Add scripts:
  - [ ] `scripts/start-mac.sh` / `scripts/start-linux.sh` / `scripts/start-windows.ps1` (or similar naming) to:
    - [ ] Build Docker image if needed.
    - [ ] Run the container mapping host port to app port.
  - [ ] `scripts/stop-mac.sh` / equivalent scripts to:
    - [ ] Stop and remove the running container cleanly.
- [ ] Ensure scripts are executable where relevant (Unix scripts).
- [ ] Document basic usage in `README` or `docs`:
  - [ ] How to build and run the Docker container.
  - [ ] Which URL to open in the browser.

### Tests
- **Behavioral tests**
  - [ ] From a clean checkout, a developer can:
    - [ ] Run the appropriate start script for their OS.
    - [ ] Open the documented URL in a browser and see a “hello world” HTML page from the backend.
    - [ ] Call the example API endpoint (e.g., via browser or `curl`) and receive the expected JSON.
- **Technical tests**
  - [ ] Backend unit/integration tests:
    - [ ] Test that `GET /` returns status 200 and contains expected content string (e.g., “hello world”).
    - [ ] Test that `GET /api/health` (or equivalent) returns status 200 with JSON `{ "status": "ok" }`.
  - [ ] Docker tests:
    - [ ] Build the Docker image without errors.
    - [ ] Run the container and verify logs show FastAPI/uvicorn started successfully.
    - [ ] Confirm that static HTML and API endpoints work via the container, not just via local dev server.

### Success criteria
- [ ] Dockerized FastAPI backend can be started with a single script per OS.
- [ ] Visiting the documented URL shows static HTML served by FastAPI.
- [ ] A simple JSON API endpoint responds correctly from inside Docker.
- [ ] User signs off on Part 2 as “backend + Docker scaffolding ready”.

---

## Part 3: Add in Frontend

Now update so that the frontend is statically built and served, so that the app has the demo Kanban board displayed at `/`. Comprehensive unit and integration tests.

### Checklist
- [ ] Inspect existing `frontend` Next.js app and ensure it builds locally:
  - [ ] Install dependencies (`npm` / `pnpm` / `yarn` per project standard).
  - [ ] Run `npm run build` / equivalent and fix any build errors.
- [ ] Integrate frontend into Dockerized setup:
  - [ ] Decide structure: build frontend separately and copy static output into backend image (e.g., `frontend/.next` / `out`) or multi-stage build.
  - [ ] Configure frontend build step in Dockerfile:
    - [ ] Install Node and dependencies in a build stage.
    - [ ] Run frontend build.
    - [ ] Copy static build artifacts into backend image (e.g., `backend/app/static/frontend`).
  - [ ] Update FastAPI to:
    - [ ] Serve the frontend build as static files for `/` and client-side routes.
- [ ] Ensure `/` displays the Kanban demo board:
  - [ ] Confirm the main page matches Trello-style swimlanes with fixed columns.
  - [ ] Ensure drag-and-drop behavior works as in the existing demo.
- [ ] Configure scripts:
  - [ ] Ensure `scripts/start-*` run the full stack (backend + built frontend) inside Docker.
- [ ] Testing setup for frontend:
  - [ ] Add Jest configuration if not present.
  - [ ] Add React Testing Library and basic setup file.
  - [ ] Add `npm` scripts for `test` and `test:coverage`.

### Tests
- **Behavioral tests**
  - [ ] From a clean checkout, running the start script:
    - [ ] Loads `/` and shows a Kanban board UI, not just plain HTML.
    - [ ] The user can see multiple columns in a Trello-style layout.
    - [ ] The user can drag a card from one column to another (frontend-only behavior at this stage).
- **Frontend tests (Jest + RTL)**
  - [ ] Unit tests:
    - [ ] Kanban column component renders its title and cards.
    - [ ] Card component renders its contents.
  - [ ] Integration tests:
    - [ ] Main board page renders all expected columns and at least one card.
    - [ ] Simulate drag-and-drop at the component level if feasible, or at least test state updates for moving a card between columns.
  - [ ] Coverage:
    - [ ] Achieve ≥80% coverage for critical Kanban-related components/pages.
- **Technical tests**
  - [ ] Docker build includes the frontend build step and succeeds on clean build.
  - [ ] Accessing `/` via the Docker container serves the built frontend, not a dev server.

### Success criteria
- [ ] Dockerized app serves the Next.js-built Kanban UI at `/`.
- [ ] Core Kanban UI behavior works as in the original demo.
- [ ] Frontend tests are set up and pass with ≥80% coverage for key components.
- [ ] User signs off on Part 3.

---

## Part 4: Add in a fake user sign in experience

Now update so that on first hitting `/`, you need to log in with dummy credentials (`"user"`, `"password"`) in order to see the Kanban, and you can log out. Comprehensive tests.

### Checklist
- [ ] Design simple auth flow:
  - [ ] Unauthenticated users are redirected to `/login` (or similar).
  - [ ] `/login` shows a simple form for username and password.
  - [ ] On successful login with `"user"` / `"password"`, user is considered authenticated.
  - [ ] A logout action is available from the Kanban view.
- [ ] Decide where session state lives:
  - [ ] For MVP, use backend-issued session token (e.g., signed cookie) or simple in-memory + cookie mapping.
  - [ ] Ensure approach is compatible with future multi-user DB model.
- [ ] Backend changes:
  - [ ] Add `/api/login` endpoint validating hardcoded credentials.
  - [ ] On success, set a secure cookie or return a token to be stored by the frontend.
  - [ ] Add `/api/logout` endpoint clearing the session.
  - [ ] Add basic auth dependency for protected routes to check session/token.
- [ ] Frontend changes:
  - [ ] Add `/login` page with form and error display.
  - [ ] On submit, call backend `/api/login` and handle:
    - [ ] Success: redirect to Kanban board (`/`).
    - [ ] Failure: show an inline error message (“Invalid credentials”).
  - [ ] Protect Kanban route:
    - [ ] If not authenticated, redirect to `/login`.
  - [ ] Add logout button on Kanban page:
    - [ ] Calls `/api/logout`.
    - [ ] Clears any local auth state and redirects to `/login`.
- [ ] Update Docker and scripts:
  - [ ] Ensure no additional configuration is required for auth cookies/headers.

### Tests
- **Behavioral tests**
  - [ ] When visiting `/` without being logged in:
    - [ ] User is redirected to `/login`.
  - [ ] When logging in with incorrect credentials:
    - [ ] User stays on `/login` and sees a clear error message.
  - [ ] When logging in with `"user"` / `"password"`:
    - [ ] User is redirected to the Kanban board.
    - [ ] Refreshing the page keeps the user logged in (until logout).
  - [ ] When clicking logout from Kanban:
    - [ ] User is redirected back to `/login`.
    - [ ] Visiting `/` again redirects to `/login`.
- **Backend tests (pytest)**
  - [ ] `POST /api/login`:
    - [ ] Returns 200 and sets appropriate session on valid credentials.
    - [ ] Returns 401/403 on invalid credentials.
  - [ ] `POST /api/logout`:
    - [ ] Clears session/cookie and returns success.
  - [ ] Protected endpoint (e.g., Kanban data) returns 401 when not authenticated.
- **Frontend tests (Jest + RTL)**
  - [ ] Login page renders form and validation messages.
  - [ ] Successful login flow (mock backend) redirects to Kanban.
  - [ ] Logout flow returns user to login page.

### Success criteria
- [ ] Access to the Kanban board is gated behind the fake login.
- [ ] Login and logout flows work end-to-end via the Dockerized app.
- [ ] Relevant backend and frontend tests exist and pass.
- [ ] User signs off on Part 4.

---

## Part 5: Database modeling

Now propose a database schema for the Kanban, saving it as JSON. Document the database approach in `docs/` and get user sign off.

### Checklist
- [ ] Choose lightweight ORM (e.g., SQLAlchemy with SQLite).
- [ ] Define entities and relationships:
  - [ ] `User` (future-proof multi-user).
  - [ ] `Board` (one per user for MVP).
  - [ ] `Column` (fixed set per board, but still modeled).
  - [ ] `Card` (tasks with title, description, position/order, timestamps).
- [ ] Define fields for each entity:
  - [ ] Primary keys (integer IDs).
  - [ ] Foreign keys and cascading rules.
  - [ ] Unique constraints (e.g., one board per user).
  - [ ] Indexes for frequent queries (e.g., cards by column and position).
- [ ] Model persistence format:
  - [ ] Decide JSON representation of an entire board (for AI and possibly backups).
  - [ ] Ensure JSON schema covers:
    - [ ] User ID.
    - [ ] Board metadata.
    - [ ] Columns (ids, titles, order).
    - [ ] Cards (id, columnId, position, text fields).
- [ ] Create `docs/database.md` (or similar) describing:
  - [ ] Rationale for using SQLite + chosen ORM.
  - [ ] Table schema diagrams or clear text description.
  - [ ] JSON schema for Kanban board export/import.
  - [ ] Multi-user considerations (isolation, one-board-per-user assumption).
  - [ ] Migration strategy for future changes (e.g., Alembic, or manual SQL migrations).
- [ ] Provide example JSON file in `docs/` (e.g., `docs/example-board.json`) reflecting the schema.
- [ ] Review doc with user and refine as needed.

### Tests
- **Behavioral tests**
  - [ ] A developer can read `docs/database.md` and:
    - [ ] Understand how Kanban data is stored.
    - [ ] Understand how to query cards for a given user and column.
  - [ ] The example JSON matches the documented schema.
- **Technical tests (design-level)**
  - [ ] Schema supports:
    - [ ] Multiple users with isolated boards.
    - [ ] Reordering cards within a column.
    - [ ] Moving cards between columns without data loss.

### Success criteria
- [ ] Database schema is fully documented and internally consistent.
- [ ] JSON representation is defined and example JSON provided.
- [ ] Design clearly supports multi-user future-proofing.
- [ ] User signs off on Part 5 before any DB implementation.

---

## Part 6: Backend

Now add API routes to allow the backend to read and change the Kanban for a given user; test this thoroughly with backend unit tests. The database should be created if it doesn't exist.

### Checklist
- [ ] Implement ORM models in backend according to Part 5 schema.
- [ ] Set up SQLite connection:
  - [ ] Configure DB file location (e.g., `backend/app/db.sqlite3`).
  - [ ] Ensure DB and tables are created on startup if they do not exist.
- [ ] Implement CRUD operations for Kanban:
  - [ ] `GET /api/board` – fetch board for authenticated user.
  - [ ] `POST /api/board` – initialize board if missing (e.g., default columns, optional seed data).
  - [ ] `POST /api/cards` – create new card in a column.
  - [ ] `PATCH /api/cards/{card_id}` – edit card properties (title, description, position, column).
  - [ ] `DELETE /api/cards/{card_id}` – delete a card.
  - [ ] (Optional) bulk operations for reordering, depending on design.
- [ ] Ensure all routes are protected by auth (user must be logged in).
- [ ] Implement mapping between DB models and JSON representation defined in Part 5.
- [ ] Error handling:
  - [ ] Return 404 when board/card not found.
  - [ ] Return 400/422 on invalid payloads.
  - [ ] Log errors appropriately.
- [ ] Seed initial board for new user:
  - [ ] When a user logs in and has no board, create a default board with fixed columns and some sample cards.

### Tests
- **Backend tests (pytest)**
  - [ ] DB initialization:
    - [ ] On first run, DB file is created and tables exist.
  - [ ] Board retrieval:
    - [ ] `GET /api/board` returns the expected structure for an existing board.
    - [ ] For a user without a board, endpoint either creates one or returns a clear error + guidance (depending on chosen design).
  - [ ] Card operations:
    - [ ] `POST /api/cards` creates a new card in the correct column and returns it.
    - [ ] `PATCH /api/cards/{id}` can:
      - [ ] Update title/description.
      - [ ] Move card to another column.
      - [ ] Reorder card within a column.
    - [ ] `DELETE /api/cards/{id}` removes a card; subsequent fetch does not include it.
  - [ ] Auth:
    - [ ] All board/card endpoints return 401 when called without valid auth.
    - [ ] Data isolation: two different user identities do not see each other’s boards/cards.

### Success criteria
- [ ] Backend exposes fully functional Kanban CRUD API tied to SQLite.
- [ ] DB is auto-created if missing.
- [ ] Tests cover board/card operations and auth with good depth.
- [ ] User signs off on Part 6.

---

## Part 7: Frontend + Backend

Now have the frontend actually use the backend API, so that the app is a proper persistent Kanban board. Test very thoroughly.

### Checklist
- [ ] Integrate frontend with backend APIs:
  - [ ] On Kanban page load, fetch board from `/api/board`.
  - [ ] Store board data in client state (e.g., React state, context, or query library).
  - [ ] Adapt existing demo Kanban UI to render from backend data.
- [ ] Wire up user actions:
  - [ ] Creating a new card calls `POST /api/cards` and updates UI from response.
  - [ ] Editing a card calls `PATCH /api/cards/{id}`.
  - [ ] Drag-and-drop:
    - [ ] On drop, compute new column/position for card.
    - [ ] Call backend to persist move.
    - [ ] Optimistically update UI, then reconcile with server response.
  - [ ] Deleting a card calls `DELETE /api/cards/{id}`.
- [ ] Handle loading and error states:
  - [ ] Show loading indicator while board is fetched.
  - [ ] Show friendly error messages if requests fail, with retry where appropriate.
- [ ] Ensure auth integration:
  - [ ] All API calls include auth cookie/header as required.
  - [ ] If auth is invalid/expired, frontend handles 401 by redirecting to login.

### Tests
- **Behavioral tests**
  - [ ] After login, the Kanban board shows persisted data (not just hardcoded demo).
  - [ ] Refreshing the page preserves card positions and edits (data comes from DB).
  - [ ] Moving a card and refreshing the page shows the card in its new position.
- **Frontend tests (Jest + RTL)**
  - [ ] Kanban page:
    - [ ] Renders with server-fetched data (mocked API).
    - [ ] Handles loading and error states.
  - [ ] Drag-and-drop integration (to the extent testable):
    - [ ] On drop event, the correct API call is made with expected payload.
  - [ ] Card CRUD:
    - [ ] Creating, editing, and deleting cards call proper endpoints and update UI state.
- **Backend tests**
  - [ ] Additional integration tests simulating frontend use cases end-to-end (auth + board + cards).

### Success criteria
- [ ] Kanban is fully persistent and driven by the backend.
- [ ] All key user interactions (add/edit/move/delete cards) are saved in DB.
- [ ] Tests demonstrate stable behavior across main flows.
- [ ] User signs off on Part 7.

---

## Part 8: AI connectivity

Now allow the backend to make an AI call via OpenRouter. Test connectivity with a simple “2+2” test and ensure the AI call is working.

### Checklist
- [ ] Add configuration for OpenRouter:
  - [ ] Read `OPENROUTER_API_KEY` from environment (or `.env` in local dev).
  - [ ] Configure base URL and default model (`openai/gpt-oss-120b`).
- [ ] Implement minimal AI client logic in backend (without shared abstraction across unrelated areas, per requirement):
  - [ ] A function or small module that:
    - [ ] Sends a prompt to OpenRouter.
    - [ ] Handles HTTP errors, timeouts, and malformed responses.
  - [ ] Use simple text completion/chat endpoint as appropriate.
- [ ] Add health-check API endpoint for AI, e.g. `GET /api/ai-test`:
  - [ ] Sends “What is 2+2?” to the model.
  - [ ] Returns the raw or parsed answer.
- [ ] Error and failure handling:
  - [ ] If `OPENROUTER_API_KEY` is missing:
    - [ ] Endpoint returns clear error and does not crash.
  - [ ] If request times out or model errors:
    - [ ] Endpoint returns clear, user-safe error message.
    - [ ] Details logged server-side.

### Tests
- **Behavioral tests**
  - [ ] With valid `OPENROUTER_API_KEY`:
    - [ ] Calling `/api/ai-test` returns a response containing “4” or clearly equivalent.
  - [ ] With missing or invalid key:
    - [ ] Endpoint returns an informative error (e.g., 503 with explanation).
- **Technical tests**
  - [ ] Unit tests for AI client function:
    - [ ] Handles successful responses and parses content.
    - [ ] Handles HTTP error responses.
    - [ ] Handles timeouts (using mocks).
  - [ ] Integration test (can be a “manual” or CI-optional test) hitting real OpenRouter if feasible.

### Success criteria
- [ ] Backend can successfully call OpenRouter and get a meaningful response.
- [ ] Failure modes for missing/invalid key and network/model issues are covered and tested.
- [ ] User signs off on Part 8.

---

## Part 9: AI + Kanban structured outputs

Now extend the backend call so that it always calls the AI with the JSON of the Kanban board, plus the user's question (and conversation history). The AI should respond with Structured Outputs that includes the response to the user and optionally an update to the Kanban. Test thoroughly.

### Checklist
- [ ] Define structured output schema for AI:
  - [ ] Fields for:
    - [ ] `answer` – natural language response to user.
    - [ ] `board_update` – optional set of operations:
      - [ ] Create card.
      - [ ] Update card.
      - [ ] Move card.
      - [ ] Delete card.
    - [ ] Any metadata needed (e.g., reasons, confidence) if desired.
- [ ] Design prompt format:
  - [ ] Include:
    - [ ] Current user question.
    - [ ] Recent conversation history.
    - [ ] Current board JSON (from backend DB).
    - [ ] Explicit instructions to respond only with JSON matching structured output schema.
- [ ] Implement AI chat backend endpoint, e.g. `POST /api/ai-chat`:
  - [ ] Accepts user message and optional conversation ID.
  - [ ] Loads user’s current board from DB.
  - [ ] Calls OpenRouter with constructed prompt.
  - [ ] Parses JSON response into structured output.
  - [ ] Applies `board_update` operations to DB in a transaction:
    - [ ] Validate operations (e.g., card IDs exist).
    - [ ] If invalid, handle gracefully (e.g., ignore invalid operations, log).
  - [ ] Returns:
    - [ ] AI `answer` string.
    - [ ] Any updated board JSON for the frontend to refresh.
- [ ] Add basic persistence of conversation context server-side (e.g., in memory or DB) if required for multi-turn conversation.
- [ ] Robust error handling:
  - [ ] If AI response is not valid JSON or does not match schema:
    - [ ] Return a fallback message to user.
    - [ ] Avoid applying any partial board changes.

### Tests
- **Behavioral tests**
  - [ ] User asks AI to explain current board; AI responds with reasonable `answer` and no board changes.
  - [ ] User asks AI to “create a new card in the TODO column about X”:
    - [ ] Board shows new card after AI call.
    - [ ] Card persists on refresh.
- **Technical tests**
  - [ ] Unit tests for structured output parsing and validation:
    - [ ] Correctly handles all allowed operations.
    - [ ] Rejects or safely ignores malformed operations.
  - [ ] Backend tests:
    - [ ] `POST /api/ai-chat` applies valid board updates atomically.
    - [ ] On parsing failures, no changes are made to DB and endpoint returns safe error/fallback.

### Success criteria
- [ ] AI can read the current board, respond to user questions, and optionally update the Kanban via structured outputs.
- [ ] Board changes made by AI persist and are consistent.
- [ ] Failure cases do not corrupt data or crash the server.
- [ ] User signs off on Part 9.

---

## Part 10: AI sidebar widget in UI

Now add a beautiful sidebar widget to the UI supporting full AI chat, and allowing the LLM (as it determines) to update the Kanban based on its Structured Outputs. If the AI updates the Kanban, then the UI should refresh automatically.

### Checklist
- [ ] Design sidebar UI:
  - [ ] Persistent sidebar component on main Kanban page.
  - [ ] Chat message history view (user + AI messages).
  - [ ] Input box with send button.
  - [ ] Minimal but polished styling, consistent with project color scheme and Trello-style layout.
- [ ] Integrate with backend AI endpoint (`/api/ai-chat`):
  - [ ] On send:
    - [ ] Append user message to local chat history.
    - [ ] Call backend with message and conversation context.
    - [ ] Show loading state while waiting for AI.
  - [ ] On response:
    - [ ] Append AI `answer` to chat history.
    - [ ] If backend returns updated board:
      - [ ] Update local board state with new data.
      - [ ] Visually reflect changes on Kanban board without page reload.
- [ ] Handle errors:
  - [ ] Display a non-intrusive error toast or inline error if AI call fails.
  - [ ] Preserve user’s message so they can retry.
- [ ] Ensure sidebar works well on typical desktop resolutions (mobile behavior can be minimal for MVP).

### Tests
- **Behavioral tests**
  - [ ] User can:
    - [ ] Open app, log in, see Kanban board with AI sidebar.
    - [ ] Type messages to AI and see responses in a chat-like interface.
    - [ ] Ask AI to update the board (e.g., move/add card) and see Kanban update without manual refresh.
  - [ ] If AI call fails:
    - [ ] User sees a clear error and can retry later.
- **Frontend tests (Jest + RTL)**
  - [ ] Sidebar renders correctly alongside Kanban.
  - [ ] Sending a message triggers API call with correct payload (mocked).
  - [ ] On mocked successful response with `board_update`, Kanban state is updated.
  - [ ] On mocked error, error UI is displayed.

### Success criteria
- [ ] AI sidebar provides a smooth chat experience integrated into Kanban page.
- [ ] AI-driven board updates are clearly reflected in the UI and persisted.
- [ ] Error states are handled gracefully.
- [ ] User signs off on Part 10 and overall MVP.
