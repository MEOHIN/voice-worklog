"use client";

import { useDraggable, useDroppable } from "@dnd-kit/core";
import { useState } from "react";
import { badge as badgeShape, button, field, Icon } from "@/components/ui";
import { DropLine } from "./DropLine";
import type { Item } from "@/lib/api-client";

type Props = {
  item: Item;
  readOnly: boolean;
  onEdit: (id: number, content: string) => void;
  onDelete: (id: number) => void;
  onAcknowledge: (id: number) => void;
  onComplete: (id: number) => void;
  onShowTranscript: (item: Item) => void;
};

const EVIDENCE_BADGE = {
  VERIFIED: { text: "근거", icon: "check", style: "bg-success-weak text-success" },
  FUZZY: { text: "근거 유사", icon: null, style: "bg-fill text-ink-sub" },
  NOT_FOUND: { text: "근거 없음", icon: "alert", style: "bg-warning-weak text-warning-strong" },
} as const;

const COMPLETABLE = ["today_todo", "in_progress"];

export function ItemCard({
  item,
  readOnly,
  onEdit,
  onDelete,
  onAcknowledge,
  onComplete,
  onShowTranscript,
}: Props) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(item.content);
  const { setNodeRef, setActivatorNodeRef, attributes, listeners, isDragging } = useDraggable({
    id: item.id,
    disabled: readOnly,
  });
  const { setNodeRef: setDropRef, isOver } = useDroppable({ id: item.id, disabled: readOnly });

  // 사용자가 확인했거나 내용을 고쳤으면 배지를 내린다
  const badge =
    item.evidence_status && !item.evidence_acknowledged
      ? EVIDENCE_BADGE[item.evidence_status]
      : null;

  const finish = () => {
    setEditing(false);
    const next = draft.trim();
    if (next && next !== item.content) onEdit(item.id, next);
    else setDraft(item.content);
  };

  return (
    <li
      id={`item-${item.id}`}
      ref={(node) => {
        setNodeRef(node);
        setDropRef(node);
      }}
      className={`group relative flex animate-appear gap-2 py-3 ${isDragging ? "opacity-30" : ""}`}
    >
      {isOver && <DropLine />}
      <div className="min-w-0 flex-1">
        {editing ? (
          <textarea
            autoFocus
            aria-label="항목 고치기"
            className={`block w-full resize-none px-3 py-2 ${field}`}
            rows={2}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onBlur={finish}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                finish();
              }
              if (e.key === "Escape") {
                setDraft(item.content);
                setEditing(false);
              }
            }}
          />
        ) : (
          <p
            className={`text-ink ${readOnly ? "" : "cursor-text"}`}
            onClick={() => !readOnly && setEditing(true)}
            title={readOnly ? undefined : "눌러서 고치기"}
          >
            {item.content}
          </p>
        )}
        {item.evidence_quote && (
          <button
            type="button"
            className="mt-1 block w-full truncate text-left text-small text-ink-muted underline-offset-4 hover:text-brand-strong hover:underline"
            title="받아 적은 말 보기"
            onClick={() => onShowTranscript(item)}
          >
            “{item.evidence_quote}”
          </button>
        )}
        {item.source === "CARRIED_OVER" && (
          <span className={`mt-2 ${badgeShape} bg-brand-weak text-brand-strong`}>이월</span>
        )}
        {item.completed_at && <p className="mt-1 text-small text-brand-strong">완료한 할 일</p>}
        {badge && (
          <div className="mt-2 flex items-center gap-3 text-small">
            <span className={`${badgeShape} ${badge.style}`}>
              {badge.icon === "alert" && <Icon name="alert" />}
              {badge.text}
              {badge.icon === "check" && <Icon name="check" />}
            </span>
            {item.evidence_status === "NOT_FOUND" && !readOnly && (
              <button
                type="button"
                className="hit font-semibold text-warning-strong underline underline-offset-4"
                onClick={() => onAcknowledge(item.id)}
              >
                확인
              </button>
            )}
          </div>
        )}
        {!readOnly && (
          <div className="mt-2 -ml-3 flex items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100 pointer-coarse:opacity-100 focus-within:opacity-100">
            {COMPLETABLE.includes(item.section_key) && (
              <button
                type="button"
                className={button("ghost", "s")}
                onClick={() => onComplete(item.id)}
              >
                완료
              </button>
            )}
            <button
              type="button"
              className="press hit h-8 shrink-0 rounded-btn-s px-3 text-small font-semibold text-ink-sub transition-colors hover:bg-danger-weak hover:text-danger-strong"
              onClick={() => onDelete(item.id)}
            >
              삭제
            </button>
          </div>
        )}
      </div>
      {!readOnly && (
        <button
          type="button"
          ref={setActivatorNodeRef}
          {...attributes}
          {...listeners}
          aria-label="끌어서 옮기기"
          title="끌어서 옮기기"
          className="-mt-2 -mr-3 flex size-11 shrink-0 cursor-grab touch-none items-center justify-center rounded-btn-m text-ink-muted transition-colors hover:bg-fill hover:text-ink"
        >
          <Icon name="grip" size={20} />
        </button>
      )}
    </li>
  );
}
