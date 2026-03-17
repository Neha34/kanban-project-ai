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
import { CardEditModal } from "@/components/CardEditModal";
import { AiSidebar } from "@/components/AiSidebar";
import { moveCard, type BoardData } from "@/lib/kanban";

// API response types
type ApiCard = { id: number; title: string; details: string; position: number };
type ApiColumn = { id: number; title: string; position: number; cards: ApiCard[] };
type ApiBoardResponse = { user_id: number; board_id: number; name: string; columns: ApiColumn[] };
type ApiBoardSummary = { id: number; name: string };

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

const collisionDetection: CollisionDetection = (args) => {
  const pointerCollisions = pointerWithin(args);
  if (pointerCollisions.length > 0) {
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
  const [boardName, setBoardName] = useState("My Board");
  const [currentBoardId, setCurrentBoardId] = useState<number | null>(null);
  const [boards, setBoards] = useState<ApiBoardSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [convId, setConvId] = useState<string | null>(null);
  const [editingCardId, setEditingCardId] = useState<string | null>(null);
  const [showBoardMenu, setShowBoardMenu] = useState(false);
  const [newBoardName, setNewBoardName] = useState("");
  const [creatingBoard, setCreatingBoard] = useState(false);
  const [renamingBoard, setRenamingBoard] = useState(false);
  const [renameValue, setRenameValue] = useState("");

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const redirect = () => router.push("/login");

  // Close board dropdown on outside click
  useEffect(() => {
    if (!showBoardMenu) return;
    const handler = (e: MouseEvent) => {
      const target = e.target as Element;
      if (!target.closest("[data-board-menu]")) setShowBoardMenu(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [showBoardMenu]);

  // Load boards list and first board
  useEffect(() => {
    const init = async () => {
      try {
        const r = await fetch("/api/boards", { credentials: "include" });
        if (r.status === 401) { redirect(); return; }
        if (!r.ok) throw new Error("Failed to load boards");
        const boardList: ApiBoardSummary[] = await r.json();
        setBoards(boardList);

        // Load first board (creates default if none exist)
        const br = await fetch("/api/board", { credentials: "include" });
        if (br.status === 401) { redirect(); return; }
        if (!br.ok) throw new Error("Failed to load board");
        const data: ApiBoardResponse = await br.json();
        setBoard(boardFromApi(data));
        setBoardName(data.name);
        setCurrentBoardId(data.board_id);

        // Refresh boards list after possibly creating a default
        if (boardList.length === 0) {
          const r2 = await fetch("/api/boards", { credentials: "include" });
          if (r2.ok) setBoards(await r2.json());
        }
      } catch {
        setError("Failed to load board");
      } finally {
        setLoading(false);
      }
    };
    init();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const switchBoard = async (boardId: number) => {
    setShowBoardMenu(false);
    setLoading(true);
    setConvId(null);
    try {
      const r = await fetch(`/api/board?board_id=${boardId}`, { credentials: "include" });
      if (r.status === 401) { redirect(); return; }
      if (!r.ok) throw new Error("Failed to load board");
      const data: ApiBoardResponse = await r.json();
      setBoard(boardFromApi(data));
      setBoardName(data.name);
      setCurrentBoardId(data.board_id);
    } catch {
      setError("Failed to switch board");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateBoard = async () => {
    const name = newBoardName.trim() || "New Board";
    setCreatingBoard(true);
    try {
      const r = await fetch("/api/boards", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      if (r.status === 401) { redirect(); return; }
      if (!r.ok) return;
      const created: ApiBoardSummary = await r.json();
      setBoards((prev) => [...prev, created]);
      setNewBoardName("");
      await switchBoard(created.id);
    } finally {
      setCreatingBoard(false);
    }
  };

  const handleDeleteBoard = async (boardId: number) => {
    if (boards.length <= 1) return; // keep at least one board
    const r = await fetch(`/api/boards/${boardId}`, {
      method: "DELETE",
      credentials: "include",
    });
    if (r.status === 401) { redirect(); return; }
    const remaining = boards.filter((b) => b.id !== boardId);
    setBoards(remaining);
    if (currentBoardId === boardId && remaining.length > 0) {
      await switchBoard(remaining[0].id);
    }
  };

  const handleRenameBoard = async () => {
    if (!currentBoardId || !renameValue.trim()) { setRenamingBoard(false); return; }
    const r = await fetch(`/api/boards/${currentBoardId}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: renameValue.trim() }),
    });
    if (r.status === 401) { redirect(); return; }
    if (r.ok) {
      setBoardName(renameValue.trim());
      setBoards((prev) => prev.map((b) => b.id === currentBoardId ? { ...b, name: renameValue.trim() } : b));
    }
    setRenamingBoard(false);
  };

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

  const handleEditCard = async (cardId: string, title: string, details: string) => {
    const r = await fetch(`/api/cards/${numId(cardId)}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, details }),
    });
    if (r.status === 401) { router.push("/login"); return; }
    if (!r.ok) return;
    setBoard((prev) => ({
      ...prev,
      cards: {
        ...prev.cards,
        [cardId]: { ...prev.cards[cardId], title, details },
      },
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
  const editingCard = editingCardId ? cardsById[editingCardId] : null;

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-[var(--primary-blue)] border-t-transparent" />
          <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
            Loading...
          </p>
        </div>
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
      {/* Background gradients */}
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.2)_0%,_rgba(32,157,215,0.04)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.15)_0%,_rgba(117,57,145,0.04)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1600px] flex-col gap-8 px-6 pb-16 pt-10">

        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[var(--stroke)] bg-white/90 px-6 py-4 shadow-[var(--shadow)] backdrop-blur">
          {/* Left: Brand + board selector */}
          <div className="flex items-center gap-4">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--navy-dark)]">
              <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
                <rect x="1" y="1" width="6" height="16" rx="2" fill="white" opacity="0.9"/>
                <rect x="9" y="1" width="3" height="10" rx="1.5" fill="white" opacity="0.6"/>
                <rect x="14" y="1" width="3" height="6" rx="1.5" fill="white" opacity="0.4"/>
              </svg>
            </div>
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.3em] text-[var(--gray-text)]">Kanban Studio</p>
              <div className="relative">
                {renamingBoard ? (
                  <input
                    autoFocus
                    value={renameValue}
                    onChange={(e) => setRenameValue(e.target.value)}
                    onBlur={handleRenameBoard}
                    onKeyDown={(e) => { if (e.key === "Enter") handleRenameBoard(); if (e.key === "Escape") setRenamingBoard(false); }}
                    className="font-display text-lg font-bold text-[var(--navy-dark)] outline-none border-b-2 border-[var(--primary-blue)] bg-transparent"
                  />
                ) : (
                  <button
                    type="button"
                    onClick={() => { setRenamingBoard(true); setRenameValue(boardName); }}
                    className="font-display text-lg font-bold text-[var(--navy-dark)] hover:text-[var(--primary-blue)] transition-colors text-left"
                    title="Click to rename board"
                  >
                    {boardName}
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Center: Board dropdown */}
          <div className="relative" data-board-menu>
            <button
              type="button"
              onClick={() => setShowBoardMenu((v) => !v)}
              className="flex items-center gap-2 rounded-xl border border-[var(--stroke)] bg-[var(--surface)] px-3 py-2 text-sm font-semibold text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)] hover:bg-white"
              aria-label="Select board"
            >
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                <rect x="1" y="2" width="12" height="2.5" rx="1" fill="currentColor" opacity="0.7"/>
                <rect x="1" y="5.75" width="12" height="2.5" rx="1" fill="currentColor" opacity="0.5"/>
                <rect x="1" y="9.5" width="7" height="2.5" rx="1" fill="currentColor" opacity="0.35"/>
              </svg>
              <span className="max-w-[140px] truncate">{boardName}</span>
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true" className={`transition-transform ${showBoardMenu ? "rotate-180" : ""}`}>
                <path d="M2.5 4.5L6 8l3.5-3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </button>

            {showBoardMenu && (
              <div className="absolute left-0 top-full z-30 mt-1.5 w-64 rounded-2xl border border-[var(--stroke)] bg-white shadow-[0_8px_24px_rgba(3,33,71,0.12)]">
                {/* Existing boards */}
                <div className="p-2">
                  <p className="px-2 pb-1 pt-0.5 text-[10px] font-bold uppercase tracking-[0.2em] text-[var(--gray-text)]">Your boards</p>
                  {boards.map((b) => (
                    <div key={b.id} className="group/item flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => { switchBoard(b.id); }}
                        className={`flex flex-1 items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition ${
                          b.id === currentBoardId
                            ? "bg-[var(--surface)] text-[var(--navy-dark)] font-semibold"
                            : "text-[var(--gray-text)] hover:bg-[var(--surface)] hover:text-[var(--navy-dark)]"
                        }`}
                      >
                        {b.id === currentBoardId && (
                          <svg width="8" height="8" viewBox="0 0 8 8" fill="none" className="flex-shrink-0" aria-hidden="true">
                            <circle cx="4" cy="4" r="3" fill="var(--primary-blue)"/>
                          </svg>
                        )}
                        <span className="truncate">{b.name}</span>
                      </button>
                      {boards.length > 1 && (
                        <button
                          type="button"
                          onClick={() => handleDeleteBoard(b.id)}
                          className="hidden rounded-lg p-1.5 text-[var(--gray-text)] group-hover/item:flex hover:bg-red-50 hover:text-red-500 transition"
                          aria-label={`Delete board ${b.name}`}
                        >
                          <svg width="10" height="10" viewBox="0 0 10 10" fill="none" aria-hidden="true">
                            <path d="M7.5 2.5l-5 5M2.5 2.5l5 5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                          </svg>
                        </button>
                      )}
                    </div>
                  ))}
                </div>

                {/* Divider + new board form */}
                <div className="border-t border-[var(--stroke)] p-3">
                  <p className="mb-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[var(--gray-text)]">New board</p>
                  <input
                    value={newBoardName}
                    onChange={(e) => setNewBoardName(e.target.value)}
                    onKeyDown={(e) => { if (e.key === "Enter") handleCreateBoard(); if (e.key === "Escape") setShowBoardMenu(false); }}
                    placeholder="Board name..."
                    className="w-full rounded-lg border border-[var(--stroke)] px-2.5 py-1.5 text-sm text-[var(--navy-dark)] outline-none focus:border-[var(--primary-blue)]"
                  />
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      onClick={handleCreateBoard}
                      disabled={creatingBoard}
                      className="flex-1 rounded-lg bg-[var(--primary-blue)] py-1.5 text-xs font-semibold text-white transition hover:brightness-110 disabled:opacity-50"
                    >
                      {creatingBoard ? "Creating..." : "Create board"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowBoardMenu(false)}
                      className="rounded-lg border border-[var(--stroke)] px-3 py-1.5 text-xs font-semibold text-[var(--gray-text)] transition hover:text-[var(--navy-dark)]"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Right: Logout */}
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-xl border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] text-[var(--gray-text)] transition hover:border-[var(--navy-dark)] hover:text-[var(--navy-dark)]"
          >
            Sign out
          </button>
        </header>

        {/* Board stats bar */}
        <div className="flex flex-wrap items-center gap-3">
          {board.columns.map((column) => {
            const count = column.cardIds.length;
            return (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-xl border border-[var(--stroke)] bg-white/70 px-3 py-1.5 text-xs font-semibold text-[var(--navy-dark)]"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
                <span className="ml-1 rounded-md bg-[var(--surface)] px-1.5 py-0.5 text-[10px] font-bold text-[var(--gray-text)]">
                  {count}
                </span>
              </div>
            );
          })}
          <div className="ml-auto text-xs font-medium text-[var(--gray-text)]">
            {Object.keys(board.cards).length} total cards
          </div>
        </div>

        {/* Kanban board */}
        <DndContext
          sensors={sensors}
          collisionDetection={collisionDetection}
          onDragStart={handleDragStart}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-5" style={{ gridTemplateColumns: `repeat(${board.columns.length}, minmax(0, 1fr))` }}>
            {board.columns.map((column) => (
              <KanbanColumn
                key={column.id}
                column={column}
                cards={column.cardIds.map((cardId) => board.cards[cardId]).filter(Boolean)}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onDeleteCard={handleDeleteCard}
                onEditCard={setEditingCardId}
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

      {/* Card edit modal */}
      {editingCard && (
        <CardEditModal
          card={editingCard}
          onSave={handleEditCard}
          onClose={() => setEditingCardId(null)}
        />
      )}

      <AiSidebar onSend={handleAiMessage} />
    </div>
  );
};
