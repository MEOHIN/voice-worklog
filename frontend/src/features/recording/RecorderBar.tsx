"use client";

import { button, Icon } from "@/components/ui";
import { useRecorder } from "./useRecorder";

type Props = {
  onStart: () => void;
  onRecorded: (audio: Blob | null) => void; // 너무 짧으면 null
  disabled?: boolean;
};

function mmss(s: number) {
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

export function RecorderBar({ onStart, onRecorded, disabled }: Props) {
  const { recording, seconds, error, start, stop } = useRecorder(onRecorded);

  return (
    <div data-keep={recording || undefined}>
      <div className="flex items-center gap-4">
        {recording ? (
          <button type="button" onClick={stop} className={`${button("dark", "xl")} max-sm:flex-1`}>
            <Icon name="stop" size={24} />
            정지
          </button>
        ) : (
          <button
            type="button"
            onClick={() => {
              onStart();
              void start();
            }}
            disabled={disabled}
            className={`${button("primary", "xl")} max-sm:flex-1`}
          >
            <Icon name="mic" size={24} />
            녹음
          </button>
        )}
        {recording && (
          <span className="flex items-center gap-2 text-title font-bold text-danger-strong tabular-nums">
            <span className="size-2 animate-dot rounded-full bg-danger" />
            {mmss(seconds)}
          </span>
        )}
      </div>
      {error && <p className="mt-4 text-small text-danger-strong">{error}</p>}
    </div>
  );
}
