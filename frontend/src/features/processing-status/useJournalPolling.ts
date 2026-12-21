"use client";

// 처리 중인 녹음이 있을 때만 1초마다 상태를 묻는다. 끝난 녹음이 생기면 onSettled로 알린다.
import { useEffect, useRef } from "react";
import { api, type Recording } from "@/lib/api-client";

const IN_PROGRESS = new Set(["UPLOADED", "TRANSCRIBING", "CLASSIFYING"]);

export const isInProgress = (r: Recording) => IN_PROGRESS.has(r.status);

export function useJournalPolling(
  date: string | null,
  recordings: Recording[],
  onUpdate: (recordings: Recording[], settled: boolean) => void,
) {
  const onUpdateRef = useRef(onUpdate);
  useEffect(() => {
    onUpdateRef.current = onUpdate;
  }, [onUpdate]);

  const active = recordings.some(isInProgress);

  useEffect(() => {
    if (!date || !active) return;
    const timer = window.setInterval(async () => {
      try {
        const { recordings: next } = await api.getStatus(date);
        const before = new Map(recordings.map((r) => [r.id, r.status]));
        const settled = next.some((r) => !isInProgress(r) && before.get(r.id) !== r.status);
        onUpdateRef.current(next, settled);
      } catch {
        // 잠깐의 연결 실패는 다음 주기에 다시 묻는다
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [date, active, recordings]);
}
