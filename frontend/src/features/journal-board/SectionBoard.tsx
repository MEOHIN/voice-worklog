"use client";

import { useDroppable } from "@dnd-kit/core";
import { useState, type ReactNode } from "react";
import { Dots, field, Notice } from "@/components/ui";
import type { Item, Recording, Section } from "@/lib/api-client";
import { isInProgress } from "@/features/processing-status/useJournalPolling";
import { DropLine } from "./DropLine";
import { BoardDnd } from "./BoardDnd";
import { ItemCard } from "./ItemCard";

type Props = {
  sections: Section[];
  items: Item[];
  recordings: Recording[];
  readOnly: boolean;
  onEdit: (id: number, content: string) => void;
  onMove: (id: number, sectionKey: string, beforeId: number | null) => void;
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
    <li className="flex items-center justify-between gap-3 py-3 font-semibold text-brand-strong">
      {STATUS_TEXT[status] ?? "정리하고 있어요…"}
      <Dots />
    </li>
  );
}

function FailedCard({ reason, onRetry }: { reason: string | null; onRetry: () => void }) {
  return (
    <li className="py-3">
      <Notice tone="danger" action={{ label: "다시 시도", onClick: onRetry }}>
        <span className="font-semibold">정리하지 못했어요</span>
        {reason && <span className="block text-small">{reason}</span>}
      </Notice>
    </li>
  );
}

function AddItem({ onAdd }: { onAdd: (content: string) => void }) {
  const [text, setText] = useState("");
  return (
    <input
      className={`h-12 w-full px-4 ${field}`}
      aria-label="직접 추가"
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

function Column(props: {
  sectionKey: string;
  items: Item[];
  children: ReactNode;
  footer: ReactNode;
}) {
  const { setNodeRef, isOver, over } = useDroppable({ id: props.sectionKey });
  const active = isOver || props.items.some((i) => i.id === over?.id);
  return (
    <section
      ref={setNodeRef}
      className={`flex flex-col rounded-section p-5 transition-colors ${
        active ? "bg-brand-weak ring-[1.5px] ring-brand" : "bg-surface"
      }`}
    >
      {props.children}
      <div className="relative">{isOver && <DropLine />}</div>
      {props.footer}
    </section>
  );
}

export function SectionBoard(props: Props) {
  const { sections, items, recordings, readOnly } = props;
  const free = recordings.filter((r) => r.section === null);

  return (
    <div className="space-y-4">
      {free.some(isInProgress) && (
        <Notice tone="info" role="status">
          {STATUS_TEXT[free.find(isInProgress)!.status]} 알맞은 칸에 나눠 넣을게요.
        </Notice>
      )}
      {free
        .filter((r) => r.status === "FAILED")
        .map((r) => (
          <ul key={r.id}>
            <FailedCard reason={r.error_message} onRetry={() => props.onRetry(r.id)} />
          </ul>
        ))}
      <BoardDnd sections={sections} items={items} onMove={props.onMove}>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {sections.map((s) => {
            const sectionItems = items.filter((i) => i.section_key === s.key);
            const recs = recordings.filter((r) => r.section === s.key);
            return (
              <Column
                key={s.key}
                sectionKey={s.key}
                items={sectionItems}
                footer={
                  !readOnly && (
                    <div className="mt-3">
                      <AddItem onAdd={(content) => props.onAdd(s.key, content)} />
                    </div>
                  )
                }
              >
                <h2 className="mb-1 flex items-baseline justify-between text-title font-bold">
                  {s.label}
                  <span className="text-small font-semibold text-ink-muted tabular-nums">
                    {sectionItems.length}
                  </span>
                </h2>
                <ul className="divide-y divide-line">
                  {sectionItems.map((item) => (
                    <ItemCard
                      key={item.id}
                      item={item}
                      readOnly={readOnly}
                      onEdit={props.onEdit}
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
              </Column>
            );
          })}
        </div>
      </BoardDnd>
    </div>
  );
}
