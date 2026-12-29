"use client";

import { useState } from "react";
import type { Item, Recording, Section } from "@/lib/api-client";
import { isInProgress } from "@/features/processing-status/useJournalPolling";
import { ItemCard } from "./ItemCard";

type Props = {
  sections: Section[];
  items: Item[];
  recordings: Recording[];
  readOnly: boolean;
  onEdit: (id: number, content: string) => void;
  onMove: (id: number, sectionKey: string) => void;
  onDelete: (id: number) => void;
  onAcknowledge: (id: number) => void;
  onComplete: (id: number) => void;
  onShowTranscript: (item: Item) => void;
  onAdd: (sectionKey: string, content: string) => void;
  onRetry: (recordingId: number) => void;
};

const STATUS_TEXT: Record<string, string> = {
  UPLOADED: "듣고 있어요…",
  TRANSCRIBING: "듣고 있어요…",
  CLASSIFYING: "정리하고 있어요…",
};

function PendingCard({ status }: { status: string }) {
  return (
    <li className="animate-pulse rounded-lg border border-dashed border-blue-300 bg-blue-50 p-3 text-sm text-blue-700">
      {STATUS_TEXT[status] ?? "정리하고 있어요…"}
    </li>
  );
}

function FailedCard({ reason, onRetry }: { reason: string | null; onRetry: () => void }) {
  return (
    <li className="flex items-center justify-between rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      <span>
        정리하지 못했어요
        {reason && <span className="block text-xs">{reason}</span>}
      </span>
      <button type="button" className="ml-3 shrink-0 font-semibold underline" onClick={onRetry}>
        다시 시도
      </button>
    </li>
  );
}

function AddItem({ onAdd }: { onAdd: (content: string) => void }) {
  const [text, setText] = useState("");
  return (
    <input
      className="w-full rounded-lg border border-dashed border-gray-300 bg-transparent px-3 py-2 text-sm outline-none placeholder:text-gray-400 focus:border-blue-400 focus:bg-white"
      placeholder="+ 직접 추가"
      value={text}
      onChange={(e) => setText(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && !e.nativeEvent.isComposing && text.trim()) {
          onAdd(text.trim());
          setText("");
        }
      }}
    />
  );
}

export function SectionBoard(props: Props) {
  const { sections, items, recordings, readOnly } = props;
  const free = recordings.filter((r) => r.section === null);

  return (
    <div className="space-y-3">
      {free.some(isInProgress) && (
        <p className="rounded-lg bg-blue-50 px-3 py-2 text-sm text-blue-700">
          자유 녹음을 {STATUS_TEXT[free.find(isInProgress)!.status]} 알맞은 칸에 나눠 넣을게요.
        </p>
      )}
      {free
        .filter((r) => r.status === "FAILED")
        .map((r) => (
          <ul key={r.id}>
            <FailedCard reason={r.error_message} onRetry={() => props.onRetry(r.id)} />
          </ul>
        ))}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {sections.map((s) => {
          const sectionItems = items.filter((i) => i.section_key === s.key);
          const recs = recordings.filter((r) => r.section === s.key);
          return (
            <section key={s.key} className="rounded-xl bg-gray-50 p-3">
              <h2 className="mb-2 flex items-baseline justify-between font-semibold text-gray-800">
                {s.label}
                <span className="text-xs font-normal text-gray-400">{sectionItems.length}</span>
              </h2>
              <ul className="space-y-2">
                {sectionItems.map((item) => (
                  <ItemCard
                    key={item.id}
                    item={item}
                    sections={sections}
                    readOnly={readOnly}
                    onEdit={props.onEdit}
                    onMove={props.onMove}
                    onDelete={props.onDelete}
                    onAcknowledge={props.onAcknowledge}
                    onComplete={props.onComplete}
                    onShowTranscript={props.onShowTranscript}
                  />
                ))}
                {recs.filter(isInProgress).map((r) => (
                  <PendingCard key={r.id} status={r.status} />
                ))}
                {recs
                  .filter((r) => r.status === "FAILED")
                  .map((r) => (
                    <FailedCard
                      key={r.id}
                      reason={r.error_message}
                      onRetry={() => props.onRetry(r.id)}
                    />
                  ))}
              </ul>
              {!readOnly && (
                <div className="mt-2">
                  <AddItem onAdd={(content) => props.onAdd(s.key, content)} />
                </div>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}
