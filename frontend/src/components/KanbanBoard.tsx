"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  pointerWithin,
  type CollisionDetection,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { AiSidebar } from "@/components/AiSidebar";
import { moveCard, type BoardData } from "@/lib/kanban";

// API response types
type ApiCard = { id: number; title: string; details: string; position: number };
type ApiColumn = { id: number; title: string; position: number; cards: ApiCard[] };
type ApiBoardResponse = { user_id: number; board_id: number; columns: ApiColumn[] };

// Convert "col-5" → 5, "card-12" → 12
const numId = (id: string) => parseInt(id.split("-")[1], 10);

function boardFromApi(data: ApiBoardResponse): BoardData {
  return {
    columns: data.columns.map((col) => ({
      id: `col-${col.id}`,
      title: col.title,
      cardIds: col.cards.map((c) => `card-${c.id}`),
    })),
    cards: Object.fromEntries(
      data.columns.flatMap((col) =>
        col.cards.map((c) => [
          `card-${c.id}`,
          { id: `card-${c.id}`, title: c.title, details: c.details },
        ])
      )
    ),
  };
}

// pointerWithin checks if the pointer is inside a droppable's bounds, which
// correctly detects empty columns. closestCorners fails there because the
// column's corners are at the extremes while adjacent cards' corners are closer.
const collisionDetection: CollisionDetection = (args) => {
  const pointerCollisions = pointerWithin(args);
  if (pointerCollisions.length > 0) {
    // Prefer card targets over column targets so insertion order is preserved
    const cardCollisions = pointerCollisions.filter(
      ({ id }) => !String(id).startsWith("col-")
    );
    return cardCollisions.length > 0 ? cardCollisions : pointerCollisions;
  }
  return closestCorners(args);
};

export const KanbanBoard = () => {
  const router = useRouter();
  const [board, setBoard] = useState<BoardData>({ columns: [], cards: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [convId, setConvId] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  useEffect(() => {
    fetch("/api/board", { credentials: "include" })
      .then((r) => {
        if (r.status === 401) {
          router.push("/login");
          return null;
        }
        if (!r.ok) throw new Error("Failed to load board");
        return r.json();
      })
      .then((data) => {
        if (data) setBoard(boardFromApi(data as ApiBoardResponse));
      })
      .catch(() => setError("Failed to load board"))
      .finally(() => setLoading(false));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const cardsById = useMemo(() => board.cards, [board.cards]);

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);
    if (!over || active.id === over.id) return;

    const activeId = active.id as string;
    const overId = over.id as string;
    const newColumns = moveCard(board.columns, activeId, overId);
    const targetCol = newColumns.find((col) => col.cardIds.includes(activeId));

    setBoard((prev) => ({ ...prev, columns: newColumns }));

    if (targetCol) {
      fetch(`/api/cards/${numId(activeId)}`, {
        method: "PATCH",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          column_id: numId(targetCol.id),
          position: targetCol.cardIds.indexOf(activeId),
        }),
      }).then((r) => {
        if (r.status === 401) router.push("/login");
      });
    }
  };

  const handleRenameColumn = (columnId: string, title: string) => {
    setBoard((prev) => ({
      ...prev,
      columns: prev.columns.map((col) =>
        col.id === columnId ? { ...col, title } : col
      ),
    }));
    fetch(`/api/columns/${numId(columnId)}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    }).then((r) => {
      if (r.status === 401) router.push("/login");
    });
  };

  const handleAddCard = async (columnId: string, title: string, details: string) => {
    const r = await fetch("/api/cards", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ column_id: numId(columnId), title, details }),
    });
    if (r.status === 401) { router.push("/login"); return; }
    if (!r.ok) return;
    const card = await r.json();
    const fid = `card-${card.id}`;
    setBoard((prev) => ({
      ...prev,
      cards: {
        ...prev.cards,
        [fid]: { id: fid, title: card.title, details: card.details },
      },
      columns: prev.columns.map((col) =>
        col.id === columnId
          ? { ...col, cardIds: [...col.cardIds, fid] }
          : col
      ),
    }));
  };

  const handleDeleteCard = async (columnId: string, cardId: string) => {
    const r = await fetch(`/api/cards/${numId(cardId)}`, {
      method: "DELETE",
      credentials: "include",
    });
    if (r.status === 401) { router.push("/login"); return; }
    if (!r.ok) return;
    setBoard((prev) => ({
      ...prev,
      cards: Object.fromEntries(
        Object.entries(prev.cards).filter(([id]) => id !== cardId)
      ),
      columns: prev.columns.map((col) =>
        col.id === columnId
          ? { ...col, cardIds: col.cardIds.filter((id) => id !== cardId) }
          : col
      ),
    }));
  };

  const handleAiMessage = async (message: string) => {
    try {
      const r = await fetch("/api/ai-chat", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, conversation_id: convId }),
      });
      if (r.status === 401) {
        router.push("/login");
        return { answer: "", error: "Session expired. Redirecting to login…" };
      }
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        return { answer: "", error: body.detail ?? "AI request failed. Please try again." };
      }
      const data = await r.json();
      if (data.conversation_id) setConvId(data.conversation_id);
      if (data.board) setBoard(boardFromApi(data.board as ApiBoardResponse));
      return { answer: data.answer as string };
    } catch {
      return { answer: "", error: "Could not reach AI. Please try again." };
    }
  };

  const handleLogout = async () => {
    await fetch("/api/logout", { method: "POST", credentials: "include" });
    router.push("/login");
  };

  const activeCard = activeCardId ? cardsById[activeCardId] : null;

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
          Loading...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-sm text-red-500">{error}</p>
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                Single Board Kanban
              </p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                Kanban Studio
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                Keep momentum visible. Rename columns, drag cards between stages,
                and capture quick notes without getting buried in settings.
              </p>
            </div>
            <div className="flex flex-col items-end gap-4">
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)] transition hover:border-[var(--navy-dark)] hover:text-[var(--navy-dark)]"
              >
                Sign out
              </button>
              <div className="rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-5 py-4">
                <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
                  Focus
                </p>
                <p className="mt-2 text-lg font-semibold text-[var(--primary-blue)]">
                  One board. Five columns. Zero clutter.
                </p>
              </div>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            {board.columns.map((column) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
              >
                <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
              </div>
            ))}
          </div>
        </header>

        <DndContext
          sensors={sensors}
          collisionDetection={collisionDetection}
          onDragStart={handleDragStart}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-6 lg:grid-cols-5">
            {board.columns.map((column) => (
              <KanbanColumn
                key={column.id}
                column={column}
                cards={column.cardIds.map((cardId) => board.cards[cardId])}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onDeleteCard={handleDeleteCard}
              />
            ))}
          </section>
          <DragOverlay>
            {activeCard ? (
              <div className="w-[260px]">
                <KanbanCardPreview card={activeCard} />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      </main>

      <AiSidebar onSend={handleAiMessage} />
    </div>
  );
};
