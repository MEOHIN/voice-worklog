"use client";

import type { Section } from "@/lib/api-client";
import { useRecorder } from "./useRecorder";

type Props = {
  sections: Section[];
  selected: string | null; // null = 자유 녹음
  onSelect: (key: string | null) => void;
  onRecorded: (audio: Blob) => void;
  disabled?: boolean;
};

function mmss(s: number) {
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

export function RecorderBar({ sections, selected, onSelect, onRecorded, disabled }: Props) {
  const { recording, seconds, error, start, stop } = useRecorder(onRecorded);
  const chip = (active: boolean) =>
    `rounded-full border px-3 py-1 text-sm transition ${
      active
        ? "border-blue-600 bg-blue-600 text-white"
        : "border-gray-300 bg-white text-gray-700 hover:border-blue-400"
    }`;

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
      <p className="mb-2 text-sm text-gray-500">어느 칸에 말할까요?</p>
      <div className="mb-4 flex flex-wrap gap-2">
        {sections.map((s) => (
          <button
            key={s.key}
            type="button"
            className={chip(selected === s.key)}
            disabled={recording}
            onClick={() => onSelect(s.key)}
          >
            {s.label}
          </button>
        ))}
        <button
          type="button"
          className={chip(selected === null)}
          disabled={recording}
          onClick={() => onSelect(null)}
        >
          자유롭게
        </button>
      </div>
      <div className="flex items-center gap-4">
        {recording ? (
          <button
            type="button"
            onClick={stop}
            className="rounded-full bg-red-600 px-6 py-3 font-semibold text-white hover:bg-red-700"
          >
            ■ 정지
          </button>
        ) : (
          <button
            type="button"
            onClick={start}
            disabled={disabled}
            className="rounded-full bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700 disabled:bg-gray-300"
          >
            ● 녹음
          </button>
        )}
        {recording && (
          <span className="flex items-center gap-2 font-mono text-red-600">
            <span className="h-2 w-2 animate-pulse rounded-full bg-red-600" />
            {mmss(seconds)}
          </span>
        )}
      </div>
      {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
    </div>
  );
}
