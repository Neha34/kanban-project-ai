import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import clsx from "clsx";
import type { Card } from "@/lib/kanban";

type KanbanCardProps = {
  card: Card;
  onDelete: (cardId: string) => void;
  onEdit: (cardId: string) => void;
};

export const KanbanCard = ({ card, onDelete, onEdit }: KanbanCardProps) => {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: card.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={clsx(
        "group relative cursor-grab rounded-2xl border border-[var(--stroke)] bg-white shadow-[0_2px_8px_rgba(3,33,71,0.06)]",
        "transition-all duration-150 active:cursor-grabbing",
        isDragging && "opacity-50 shadow-[0_12px_32px_rgba(3,33,71,0.14)] scale-[1.02]"
      )}
      data-testid={`card-${card.id}`}
      {...attributes}
      {...listeners}
    >
      {/* Blue left accent bar */}
      <div className="absolute left-0 top-3 bottom-3 w-[3px] rounded-full bg-[var(--primary-blue)] opacity-0 group-hover:opacity-100 transition-opacity" />

      <div className="flex items-start gap-2 px-4 py-3">
        {/* Grip icon — visual only, drag works on whole card */}
        <div
          className="mt-0.5 flex-shrink-0 text-[var(--gray-text)] opacity-0 group-hover:opacity-40 transition-opacity"
          aria-hidden="true"
        >
          <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor">
            <circle cx="3.5" cy="2.5" r="1.1"/>
            <circle cx="3.5" cy="6" r="1.1"/>
            <circle cx="3.5" cy="9.5" r="1.1"/>
            <circle cx="8.5" cy="2.5" r="1.1"/>
            <circle cx="8.5" cy="6" r="1.1"/>
            <circle cx="8.5" cy="9.5" r="1.1"/>
          </svg>
        </div>

        {/* Card content */}
        <div className="min-w-0 flex-1">
          <h4 className="font-display text-sm font-semibold leading-snug text-[var(--navy-dark)]">
            {card.title}
          </h4>
          {card.details && (
            <p className="mt-1.5 text-xs leading-5 text-[var(--gray-text)] line-clamp-3">
              {card.details}
            </p>
          )}
        </div>

        {/* Action buttons — stop propagation so clicks don't trigger drag */}
        <div
          className="flex flex-shrink-0 flex-col gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
          onPointerDown={(e) => e.stopPropagation()}
        >
          <button
            type="button"
            onClick={() => onEdit(card.id)}
            className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--primary-blue)] transition hover:bg-[var(--surface)]"
            aria-label={`Edit ${card.title}`}
          >
            Edit
          </button>
          <button
            type="button"
            onClick={() => onDelete(card.id)}
            className="rounded-lg px-2 py-1 text-xs font-medium text-[var(--gray-text)] transition hover:bg-[var(--surface)] hover:text-red-500"
            aria-label={`Delete ${card.title}`}
          >
            Delete
          </button>
        </div>
      </div>
    </article>
  );
};
