"use client";

// 오늘 화면(S01): 칸 고르고 녹음 → 정지하면 바로 업로드 → 고른 칸에 항목이 채워짐 → 바로 고침.
import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type ItemOp, type Journal, type Recording } from "@/lib/api-client";
import { formatKoreanDate, todayLocal } from "@/lib/date";
import { RecorderBar } from "@/features/recording/RecorderBar";
import { SectionBoard } from "@/features/journal-board/SectionBoard";
import { useJournalPolling } from "@/features/processing-status/useJournalPolling";

export default function TodayPage() {
  const [journal, setJournal] = useState<Journal | null>(null);
  const date = journal?.date ?? null; // 브라우저의 현지 날짜로 연 일지의 날짜
  const [selected, setSelected] = useState<string | null>("today_todo");
  const [error, setError] = useState<string | null>(null);

  const show = (e: unknown) =>
    setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요.");

  const reload = useCallback(async (d: string) => {
    try {
      setJournal(await api.getJournal(d));
      setError(null);
    } catch (e) {
      show(e);
    }
  }, []);

  useEffect(() => {
    // 처음 열 때 한 번: 브라우저의 오늘 날짜로 일지를 연다(없으면 서버가 만든다)
    api
      .getJournal(todayLocal())
      .then(setJournal)
      .catch((e) => setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요."));
  }, []);

  const onPolled = useCallback(
    (recordings: Recording[], settled: boolean) => {
      if (settled && date) void reload(date);
      else setJournal((j) => (j ? { ...j, recordings } : j));
    },
    [date, reload],
  );
  useJournalPolling(date, journal?.recordings ?? [], onPolled);

  const onRecorded = useCallback(
    async (audio: Blob) => {
      if (!date) return;
      try {
        const res = await api.uploadRecording(date, audio, selected);
        // 서버 응답을 기다리지 않고 자리표시 카드를 바로 띄운다
        setJournal((j) =>
          j
            ? {
                ...j,
                recordings: [
                  ...j.recordings,
                  { id: res.recording_id, status: res.status, section: selected },
                ],
              }
            : j,
        );
      } catch (e) {
        show(e);
      }
    },
    [date, selected],
  );

  const patch = async (ops: ItemOp[]) => {
    if (!date) return;
    try {
      setJournal(await api.patchItems(date, ops)); // 바로 저장(자동 저장)
    } catch (e) {
      show(e);
      void reload(date);
    }
  };

  const retry = async (id: number) => {
    try {
      const res = await api.retryRecording(id);
      setJournal((j) =>
        j
          ? {
              ...j,
              recordings: j.recordings.map((r) =>
                r.id === id ? { ...r, status: res.status } : r,
              ),
            }
          : j,
      );
    } catch (e) {
      show(e);
    }
  };

  const readOnly = journal?.status === "CLOSED";

  return (
    <main className="mx-auto w-full max-w-6xl space-y-6 p-6">
      <header className="flex items-baseline justify-between">
        <h1 className="text-2xl font-bold text-gray-900">
          {date ? formatKoreanDate(date) : "오늘"} 업무일지
        </h1>
        {journal && (
          <span className="text-sm text-gray-500">{readOnly ? "마감됨" : "작성 중 · 자동 저장"}</span>
        )}
      </header>

      {error && (
        <p className="rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      {journal ? (
        <>
          {!readOnly && (
            <RecorderBar
              sections={journal.sections}
              selected={selected}
              onSelect={setSelected}
              onRecorded={onRecorded}
            />
          )}
          <SectionBoard
            sections={journal.sections}
            items={journal.items}
            recordings={journal.recordings}
            readOnly={readOnly}
            onEdit={(id, content) => patch([{ op: "update", id, content }])}
            onMove={(id, section_key) => patch([{ op: "move", id, section_key }])}
            onDelete={(id) => patch([{ op: "delete", id }])}
            onAcknowledge={(id) => patch([{ op: "acknowledge", id }])}
            onAdd={(section_key, content) => patch([{ op: "add", section_key, content }])}
            onRetry={retry}
          />
        </>
      ) : (
        !error && <p className="text-gray-500">일지를 불러오고 있어요…</p>
      )}
    </main>
  );
}
