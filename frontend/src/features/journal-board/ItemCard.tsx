"use client";

import { useState } from "react";
import type { Item, Section } from "@/lib/api-client";

type Props = {
  item: Item;
  sections: Section[];
  readOnly: boolean;
  onEdit: (id: number, content: string) => void;
  onMove: (id: number, sectionKey: string) => void;
  onDelete: (id: number) => void;
  onAcknowledge: (id: number) => void;
  onComplete: (id: number) => void;
  onShowTranscript: (item: Item) => void;
};

const EVIDENCE_BADGE = {
  VERIFIED: { text: "근거 ✓", style: "bg-green-50 text-green-700" },
  FUZZY: { text: "근거 유사", style: "bg-gray-100 text-gray-600" },
  NOT_FOUND: { text: "⚠ 근거 없음", style: "bg-amber-100 text-amber-800" },
};

export function ItemCard({
  item,
  sections,
  readOnly,
  onEdit,
  onMove,
  onDelete,
  onAcknowledge,
  onComplete,
  onShowTranscript,
}: Props) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(item.content);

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
      className="group animate-[fadein_0.4s_ease-out] rounded-lg border border-gray-200 bg-white p-3 shadow-sm"
    >
      {editing ? (
        <textarea
          autoFocus
          className="w-full resize-none rounded border border-blue-300 p-1 text-sm outline-none"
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
          className={`text-sm text-gray-800 ${readOnly ? "" : "cursor-text"}`}
          onClick={() => !readOnly && setEditing(true)}
          title={readOnly ? undefined : "눌러서 고치기"}
        >
          {item.content}
        </p>
      )}
      {item.evidence_quote && (
        <button
          type="button"
          className="mt-1 block w-full truncate text-left text-xs text-gray-500 hover:text-blue-700 hover:underline"
          title="받아 적은 말 보기"
          onClick={() => onShowTranscript(item)}
        >
          “{item.evidence_quote}”
        </button>
      )}
      {item.source === "CARRIED_OVER" && (
        <span className="mt-1 inline-block rounded bg-violet-50 px-1.5 py-0.5 text-xs text-violet-700">
          이월
        </span>
      )}
      {item.completed_at && (
        <p className="mt-1 text-xs text-blue-700">진행 중에서 완료</p>
      )}
      {badge && (
        <div className="mt-1 flex items-center gap-2 text-xs">
          <span className={`rounded px-1.5 py-0.5 ${badge.style}`}>{badge.text}</span>
          {item.evidence_status === "NOT_FOUND" && !readOnly && (
            <button
              type="button"
              className="font-semibold text-amber-800 underline"
              onClick={() => onAcknowledge(item.id)}
            >
              확인
            </button>
          )}
        </div>
      )}
      {!readOnly && (
        <div className="mt-2 flex items-center gap-2 text-xs text-gray-500 opacity-0 transition group-hover:opacity-100 pointer-coarse:opacity-100 focus-within:opacity-100">
          <select
            aria-label="칸 옮기기"
            className="rounded border border-gray-200 bg-white px-1 py-0.5"
            value={item.section_key}
            onChange={(e) => onMove(item.id, e.target.value)}
          >
            {sections.map((s) => (
              <option key={s.key} value={s.key}>
                {s.label}
              </option>
            ))}
          </select>
          {item.section_key === "in_progress" && (
            <button
              type="button"
              className="font-semibold text-blue-700 hover:underline"
              onClick={() => onComplete(item.id)}
            >
              완료
            </button>
          )}
          <button type="button" className="hover:text-red-600" onClick={() => onDelete(item.id)}>
            삭제
          </button>
        </div>
      )}
    </li>
  );
}
