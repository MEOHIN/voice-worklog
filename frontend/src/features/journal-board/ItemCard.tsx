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
};

export function ItemCard({ item, sections, readOnly, onEdit, onMove, onDelete }: Props) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(item.content);

  const finish = () => {
    setEditing(false);
    const next = draft.trim();
    if (next && next !== item.content) onEdit(item.id, next);
    else setDraft(item.content);
  };

  return (
    <li className="group animate-[fadein_0.4s_ease-out] rounded-lg border border-gray-200 bg-white p-3 shadow-sm">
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
        <p className="mt-1 truncate text-xs text-gray-400" title={item.evidence_quote}>
          “{item.evidence_quote}”
        </p>
      )}
      {!readOnly && (
        <div className="mt-2 flex items-center gap-2 text-xs text-gray-500 opacity-0 transition group-hover:opacity-100 focus-within:opacity-100">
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
          <button type="button" className="hover:text-red-600" onClick={() => onDelete(item.id)}>
            삭제
          </button>
        </div>
      )}
    </li>
  );
}
