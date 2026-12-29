"use client";

import { useEffect, useRef } from "react";
import { button } from "@/components/ui";

type Props = {
  items: { id: number; content: string }[];
  onReview?: () => void; // 이 화면에서 볼 수 있는 일지일 때만
  onConfirm: () => void;
  onCancel: () => void;
};

export function CloseConfirmDialog({ items, onReview, onConfirm, onCancel }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => ref.current?.showModal(), []);

  return (
    <dialog
      ref={ref}
      aria-labelledby="close-confirm-title"
      className="m-auto w-full max-w-md rounded-sheet bg-surface p-6 text-ink shadow-float backdrop:bg-black/56 max-sm:mb-0 max-sm:max-w-full max-sm:rounded-b-none max-sm:pb-[calc(1.5rem+env(safe-area-inset-bottom))]"
      onCancel={onCancel}
    >
      <h2 id="close-confirm-title" className="text-title font-bold">
        말한 내용에서 근거를 찾지 못한 항목이 {items.length}건 있어요
      </h2>
      <ul className="mt-3 max-h-60 list-disc space-y-1 overflow-y-auto pl-5 text-body text-ink-sub">
        {items.map((i) => (
          <li key={i.id}>{i.content}</li>
        ))}
      </ul>
      <div className="mt-6 flex flex-col gap-2">
        <button type="button" className={button("primary", "l")} onClick={onConfirm}>
          그대로 마감
        </button>
        <button type="button" className={button("secondary", "l")} onClick={onReview ?? onCancel}>
          {onReview ? "항목 보러 가기" : "취소"}
        </button>
      </div>
    </dialog>
  );
}
