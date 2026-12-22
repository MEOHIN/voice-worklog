"use client";

import { useEffect, useRef } from "react";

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
      className="m-auto w-full max-w-md rounded-xl p-6 shadow-xl backdrop:bg-black/40"
      onCancel={onCancel}
    >
      <h2 id="close-confirm-title" className="font-semibold text-gray-900">
        말한 내용에서 근거를 찾지 못한 항목이 {items.length}건 있어요
      </h2>
      <ul className="mt-3 max-h-60 list-disc space-y-1 overflow-y-auto pl-5 text-sm text-gray-700">
        {items.map((i) => (
          <li key={i.id}>{i.content}</li>
        ))}
      </ul>
      <div className="mt-5 flex justify-end gap-2 text-sm">
        <button
          type="button"
          className="rounded-lg border border-gray-300 px-3 py-2"
          onClick={onReview ?? onCancel}
        >
          {onReview ? "항목 보러 가기" : "취소"}
        </button>
        <button
          type="button"
          className="rounded-lg bg-blue-600 px-3 py-2 font-semibold text-white"
          onClick={onConfirm}
        >
          그대로 마감
        </button>
      </div>
    </dialog>
  );
}
