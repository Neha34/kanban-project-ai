## Frontend overview

This `frontend` directory contains a Next.js app that renders a single-board kanban experience called **Kanban Studio**. It is currently a pure frontend demo (no backend integration yet) and will later be wired into the FastAPI backend and database described elsewhere in the project.

The app uses:
- **Next.js app router** (`src/app`).
- **React** with client components for interactive kanban behavior.
- **@dnd-kit** for drag-and-drop interactions.
- **Tailwind-style utility classes** (configured via `globals.css` and `postcss`).

At a high level:
- `src/app/layout.tsx` defines the global HTML structure, fonts, and loads `globals.css`.
- `src/app/page.tsx` renders the main kanban board page.
- `src/components/*` contains UI components for the board, columns, cards, and form controls.
- `src/lib/kanban.ts` defines the in-memory board data model and helper functions.
- `src/test` and `tests` contain testing utilities and end-to-end specs.

This document is written for **human developers** to quickly understand how the current frontend is structured and how to extend it.

---

## App entry and layout

### `src/app/layout.tsx`

The root layout component configures the overall HTML shell:
- Imports Google fonts (`Space_Grotesk` as display font and `Manrope` as body font) using `next/font/google`.
- Applies font CSS variables to the `<body>` element along with `globals.css`.
- Exports `metadata` (title and description) used by Next.js for the document head.

Every page in `src/app` is rendered inside this layout, inheriting the global typography and base styles.

### `src/app/page.tsx`

This is the main page component rendered at `/`:
- Imports and renders the `KanbanBoard` component.
- Contains no additional logic; all board behavior is encapsulated in `KanbanBoard`.

In the current demo, there is only this single page. Future authentication flows and routes (e.g., `/login`) will be added alongside this file.

---

## Kanban core components

### `src/components/KanbanBoard.tsx`

`KanbanBoard` is the central, stateful client component that owns the entire board state and drag-and-drop behavior.

Key responsibilities:
- Maintains `board` state (`BoardData`) initialized from `initialData` in `src/lib/kanban.ts`.
- Tracks the currently dragged card via `activeCardId` for the drag overlay.
- Configures `@dnd-kit/core`:
  - Uses `PointerSensor` with a small activation distance threshold.
  - Wraps the board columns in a `DndContext`.
  - Uses `closestCorners` collision detection.
- Handles drag events:
  - `handleDragStart` sets `activeCardId`.
  - `handleDragEnd`:
    - Clears `activeCardId`.
    - If a valid drop target is present and different from the dragged item, calls `moveCard` from `src/lib/kanban.ts` to compute updated column `cardIds`, and updates `board.columns`.
- Column-level actions:
  - `handleRenameColumn(columnId, title)` updates `column.title` for the specified column.
  - `handleAddCard(columnId, title, details)`:
    - Creates a new card ID via `createId("card")`.
    - Adds the card into `board.cards` with default details fallback when empty.
    - Appends the new card ID to the target column’s `cardIds`.
  - `handleDeleteCard(columnId, cardId)`:
    - Removes the card from `board.cards`.
    - Removes the card ID from the specified column’s `cardIds`.
- Renders:
  - A styled header with project title, tagline, and a pill showing each column title.
  - The main grid of columns (5-wide on large screens) using `KanbanColumn`.
  - A `DragOverlay` that renders `KanbanCardPreview` for the actively dragged card.

This component is the primary place future work will connect to the backend:
- Board state will eventually be fetched from and synchronized with the FastAPI/SQLite backend.
- Column and card handlers will be updated to call API endpoints instead of mutating purely local state.

### `src/components/KanbanColumn.tsx`

`KanbanColumn` represents a single kanban column (“Backlog”, “In Progress”, etc.).

Inputs:
- `column`: a `Column` object (id, title, `cardIds`).
- `cards`: an ordered array of `Card` objects corresponding to `cardIds`.
- `onRename(columnId, title)`: callback to rename the column.
- `onAddCard(columnId, title, details)`: callback to create a card in this column.
- `onDeleteCard(columnId, cardId)`: callback to delete a card from this column.

Behavior and structure:
- Uses `useDroppable` from `@dnd-kit/core` with `id` set to `column.id` to act as a drop target.
  - When a card is dragged over, it adds a yellow ring highlight around the column.
- Wraps its list of cards in a `SortableContext` with `verticalListSortingStrategy`:
  - Ensures that drag-and-drop ordering within the column is correctly tracked by `@dnd-kit`.
- Header area:
  - Shows a small accent bar and “N cards” label, where N is `cards.length`.
  - Renders an editable input bound to `column.title`; changes call `onRename`.
- Body:
  - Maps over `cards` and renders a `KanbanCard` for each.
  - When there are no cards, shows a dashed “Drop a card here” placeholder.
- Footer:
  - Renders `NewCardForm`, passing an `onAdd` handler that delegates to `onAddCard` with the current `column.id`.

In future backend integration, this component will continue to be a presentational + local interaction layer, while callbacks will be wired to API calls through `KanbanBoard`.

### `src/components/KanbanCard.tsx`

Represents an individual kanban card displayed within a column.

Inputs:
- `card`: a `Card` object from `src/lib/kanban.ts`.
- `onDelete(cardId)`: callback to delete the card.

Behavior:
- Uses `useSortable` from `@dnd-kit/sortable`:
  - Provides `attributes`, `listeners`, `setNodeRef`, `transform`, `transition`, and `isDragging`.
  - Applies `transform` and `transition` styles to enable smooth dragging.
  - Spreads `attributes` and `listeners` on the card container to make it draggable.
- Displays:
  - Card title (prominently).
  - Card details in smaller, gray text.
  - A “Remove” button:
    - Calls `onDelete(card.id)` when clicked.

This component is purely presentational plus drag/delete hooks; persistence will be handled above it.

### `src/components/KanbanCardPreview.tsx`

Lightweight version of a card used only inside the `DragOverlay` when dragging.

Inputs:
- `card`: same `Card` type as `KanbanCard`.

Behavior:
- Renders a card with title and details but without delete controls.
- Styled to have a stronger drop shadow and feel more “floating”.

This keeps drag previews visually aligned with the real cards while being simpler.

### `src/components/NewCardForm.tsx`

Inline form to create a new card at the bottom of a column.

Inputs:
- `onAdd(title, details)`: callback to create a card in the parent column.

Behavior:
- Maintains internal `isOpen` state:
  - Initially shows a compact “Add a card” button.
  - Clicking the button toggles an expanded form with inputs.
- When open:
  - Renders:
    - Text input for card title (required).
    - Textarea for details (optional).
    - “Add card” submit button.
    - “Cancel” button that closes the form and clears inputs.
  - On submit:
    - Prevents default form submission.
    - If the title is non-empty, calls `onAdd` with trimmed values.
    - Resets the form and closes it.

This is the main entry point for adding new cards in the current demo.

---

## Board data model and behavior

### `src/lib/kanban.ts`

Defines the in-memory data model and helper functions for the demo board.

Types:
- `Card`:
  - `id`: string identifier.
  - `title`: short label.
  - `details`: additional description text.
- `Column`:
  - `id`: unique string identifier (e.g., `"col-backlog"`).
  - `title`: column title (e.g., “Backlog”).
  - `cardIds`: ordered list of card IDs in this column.
- `BoardData`:
  - `columns`: array of `Column` objects.
  - `cards`: record mapping card IDs to `Card` objects.

`initialData`:
- Provides a single-board example with:
  - Five fixed columns: Backlog, Discovery, In Progress, Review, Done.
  - A handful of pre-populated cards with product-oriented placeholder content.
- This is the source of truth used by `KanbanBoard` on first render.
- In the future, this will be replaced or hydrated from backend data.

Helper functions:
- `moveCard(columns, activeId, overId): Column[]`:
  - Handles the logic of moving a card or column when a drag event completes.
  - Uses internal helpers:
    - `isColumnId(columns, id)` to check if an ID is a column.
    - `findColumnId(columns, id)` to find which column a given ID belongs to (either the column itself or containing card).
  - Handles three main scenarios:
    1. Reordering cards within the same column.
    2. Moving a card into another column (with or without an explicit target card).
    3. Dropping on a column itself to append to the end.
- `createId(prefix)`:
  - Generates a semi-random ID string based on a prefix, random segment, and timestamp.
  - Used by `KanbanBoard` for new card IDs.

This module will strongly inform the later DB schema and backend API design (columns, cards, and ordering).

---

## Styling and configuration

While not exhaustively documented here, the following files influence how the UI looks and is built:
- `src/app/globals.css`:
  - Defines CSS variables for colors, shadows, and other theme aspects.
  - Provides base styles and Tailwind-like utility usage.
- `postcss.config.mjs` / `next.config.ts` / `tsconfig.json`:
  - Standard Next.js and tooling configuration.
  - Will remain mostly unchanged when integrating the backend.

The current styling already reflects the project’s color palette (accent yellow, primary blue, secondary purple, dark navy, gray text) and Trello-style swimlane layout.

---

## Testing overview (current and future)

Existing testing-related files include:
- `src/components/KanbanBoard.test.tsx` – component tests for `KanbanBoard`.
- `src/lib/kanban.test.ts` – unit tests for `moveCard` and related logic.
- `src/test/setup.ts` and `src/test/vitest.d.ts` – test utilities.
- `tests/kanban.spec.ts` – end-to-end style testing (e.g., Playwright).

Currently, these tests validate:
- Basic rendering of the board and components.
- Card movement behavior via `moveCard`.
- Some user flows via browser automation.

As the project evolves, this test suite will be extended to:
- Cover login flows.
- Ensure board data is correctly loaded from and saved to the backend.
- Verify that AI-driven updates are reflected in the UI and persisted.

---

## How to extend the frontend safely

When making changes or adding features:
- **Keep `KanbanBoard` as the main orchestrator**:
  - New behaviors that affect board state (e.g., API calls, AI updates) should typically be initiated from here or from a higher-level state layer.
- **Maintain the board data model shape**:
  - Columns and cards should continue to follow the `BoardData`/`Column`/`Card` structure.
  - When introducing backend data, adapt responses into this shape before passing into UI components.
- **Keep components focused**:
  - `KanbanColumn`, `KanbanCard`, and `NewCardForm` should stay mostly presentation + callbacks.
  - Avoid embedding backend/API logic directly into leaf components.
- **Respect drag-and-drop IDs**:
  - When integrating persistence, ensure that `id` values remain stable and unique.
  - Do not reuse IDs across different entities.

Following these conventions will make it easier to integrate the backend, add authentication gates, and later wire in AI-driven updates without restructuring the entire UI.

