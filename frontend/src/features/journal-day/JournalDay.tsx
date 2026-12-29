"use client";

// 하루 일지 한 장. 날짜 없이 쓰면 오늘 화면(S01)이고, 날짜를 주면 지난 일지 편집(S02)이나 읽기(S04)다.
// 오늘: 칸 고르고 녹음 → 정지하면 바로 업로드 → 고른 칸에 항목이 채워짐 → 바로 고침.
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, type ItemOp, type Journal, type Recording } from "@/lib/api-client";
import { formatKoreanDate, formatKoreanDateTime, todayLocal } from "@/lib/date";
import { RecorderBar } from "@/features/recording/RecorderBar";
import { CloseConfirmDialog } from "@/features/journal-close/CloseConfirmDialog";
import { PdfButton } from "@/features/journal-export/PdfButton";
import { SectionBoard } from "@/features/journal-board/SectionBoard";
import { TranscriptPanel } from "@/features/transcript/TranscriptPanel";
import { isInProgress, useJournalPolling } from "@/features/processing-status/useJournalPolling";

// shortcut: 화면에만 들고 있어 탭을 닫으면 사라진다. 자주 잃으면 IndexedDB에 저장한다
type Unsent = { audio: Blob; date: string; section: string | null };

type Props = { pastDate?: string; readOnly?: boolean };

export function JournalDay({ pastDate, readOnly = false }: Props) {
  const [journal, setJournal] = useState<Journal | null>(null);
  const date = journal?.date ?? null; // 브라우저의 현지 날짜로 연 일지의 날짜
  const [selected, setSelected] = useState<string | null>(null); // 처음에는 자유 녹음
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState<{
    date: string;
    items: { id: number; content: string }[];
  } | null>(null);
  const [reading, setReading] = useState<{ itemId: number; recordingId: number } | null>(null);
  const [nothingFound, setNothingFound] = useState(false);
  const [unsent, setUnsent] = useState<Unsent[]>([]);
  const saving = useRef<Promise<void>>(Promise.resolve());

  const show = (e: unknown) =>
    setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요.");

  const reload = useCallback(async (d: string) => {
    try {
      const next = await api.getJournal(d);
      setJournal(next);
      setError(null);
      return next;
    } catch (e) {
      show(e);
    }
  }, []);

  useEffect(() => {
    // 화면을 열 때마다: 날짜가 없으면 브라우저의 오늘 날짜로 연다(오늘 일지가 없으면 서버가 만든다)
    api
      .getJournal(pastDate ?? todayLocal())
      .then(setJournal)
      .catch((e) => setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요."));
  }, [pastDate]);

  useEffect(() => {
    if (pastDate) return;
    // 폰은 탭을 며칠씩 열어 둔다. 돌아왔을 때 날짜가 바뀌었으면 오늘 일지를 연다
    const onVisible = () => {
      const today = todayLocal();
      if (document.visibilityState === "visible" && date !== today) void reload(today);
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, [date, pastDate, reload]);

  const onPolled = useCallback(
    (recordings: Recording[], settled: boolean) => {
      if (!settled || !date) return setJournal((j) => (j ? { ...j, recordings } : j));
      const finished = recordings.filter(
        (r) =>
          r.status === "DONE" &&
          journal?.recordings.some((before) => before.id === r.id && isInProgress(before)),
      );
      void reload(date).then((next) => {
        if (next && finished.length > 0)
          setNothingFound(
            finished.some((r) => !next.items.some((item) => item.recording_id === r.id)),
          );
      });
    },
    [date, journal, reload],
  );
  useJournalPolling(date, journal?.recordings ?? [], onPolled);

  const send = useCallback(async (rec: Unsent) => {
    try {
      const res = await api.uploadRecording(rec.date, rec.audio, rec.section);
      // 서버 응답을 기다리지 않고 자리표시 카드를 바로 띄운다
      setJournal((j) =>
        j?.date === rec.date
          ? {
              ...j,
              recordings: [
                ...j.recordings,
                {
                  id: res.recording_id,
                  status: res.status,
                  section: rec.section,
                  error_message: null,
                },
              ],
            }
          : j,
      );
    } catch (e) {
      show(e);
      setUnsent((list) => [...list, rec]); // 녹음을 잃지 않게 들고 있다가 다시 보낸다
    }
  }, []);

  const onRecorded = useCallback(
    (audio: Blob) => {
      if (date) void send({ audio, date, section: selected });
    },
    [date, selected, send],
  );

  const resend = async () => {
    setError(null);
    setUnsent([]);
    for (const rec of unsent) await send(rec);
  };

  const patch = (ops: ItemOp[]) => {
    if (!date) return;
    saving.current = api
      .patchItems(date, ops) // 바로 저장(자동 저장)
      .then(setJournal)
      .catch((e) => {
        show(e);
        void reload(date);
      });
  };

  const close = async (target: string, confirmed = false) => {
    if (!date) return;
    setConfirming(null);
    (document.activeElement as HTMLElement | null)?.blur(); // 고치던 칸이 있으면 저장시킨다
    await saving.current; // 고치던 항목이 저장된 뒤에 마감한다
    try {
      await api.closeJournal(target, confirmed);
      await reload(date);
    } catch (e) {
      if (e instanceof ApiError && e.code === "UNVERIFIED_ITEMS" && e.details)
        setConfirming({ date: target, items: e.details.items });
      else show(e);
    }
  };

  const restart = async (id: number, request: typeof api.retryRecording) => {
    try {
      const res = await request(id);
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

  const closed = journal?.status === "CLOSED";

  return (
    <main className="mx-auto w-full max-w-6xl space-y-6 p-6">
      <header className="flex items-baseline justify-between">
        <h1 className="text-2xl font-bold text-gray-900">
          {date ? formatKoreanDate(date) : "오늘"} 업무일지
        </h1>
        {journal && (
          <span className="text-sm text-gray-500">{closed ? "마감됨" : "작성 중"}
            {!readOnly && " · 자동 저장"}
          </span>
        )}
      </header>

      {pastDate && (
        <nav className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-blue-700">
          {readOnly ? (
            <>
              <Link href="/journals" className="hover:underline">
                목록
              </Link>
              {journal?.prev_date && (
                <Link href={`/journals/${journal.prev_date}`} className="hover:underline">
                  ← {formatKoreanDate(journal.prev_date)}
                </Link>
              )}
              {journal?.next_date && (
                <Link href={`/journals/${journal.next_date}`} className="hover:underline">
                  {formatKoreanDate(journal.next_date)} →
                </Link>
              )}
              {journal && (
                <Link
                  href={date === todayLocal() ? "/today" : `/journals/${date}/edit`}
                  className="ml-auto font-semibold hover:underline"
                >
                  고치기
                </Link>
              )}
            </>
          ) : (
            <Link href={`/journals/${pastDate}`} className="hover:underline">
              ← 읽기 화면으로
            </Link>
          )}
        </nav>
      )}

      {error && (
        <p className="rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      {nothingFound && (
        <p
          className="flex items-center justify-between rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-900"
          role="status"
        >
          정리할 내용을 찾지 못했어요. 다시 말하거나 직접 추가해 주세요.
          <button
            type="button"
            className="ml-3 shrink-0 font-semibold underline"
            onClick={() => setNothingFound(false)}
          >
            닫기
          </button>
        </p>
      )}

      {unsent.length > 0 && (
        <p
          className="flex items-center justify-between rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-900"
          role="alert"
        >
          보내지 못한 녹음 {unsent.length}개가 있어요. 이 화면을 닫으면 사라져요.
          <button type="button" className="shrink-0 font-semibold underline" onClick={resend}>
            다시 보내기
          </button>
        </p>
      )}

      {!pastDate && journal?.unclosed_date && (
        <p className="flex items-center justify-between rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-900">
          {formatKoreanDate(journal.unclosed_date)} 일지를 마감하지 않았어요
          <button
            type="button"
            className="shrink-0 font-semibold underline"
            onClick={() => close(journal.unclosed_date!)}
          >
            마감하기
          </button>
        </p>
      )}

      {confirming && (
        <CloseConfirmDialog
          items={confirming.items}
          onReview={
            confirming.date === date
              ? () => {
                  const id = confirming.items[0].id;
                  setConfirming(null);
                  document.getElementById(`item-${id}`)?.scrollIntoView({ block: "center" });
                }
              : undefined
          }
          onConfirm={() => close(confirming.date, true)}
          onCancel={() => setConfirming(null)}
        />
      )}

      {journal ? (
        <>
          {!pastDate && (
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
            onComplete={(id) => patch([{ op: "complete", id }])}
            onShowTranscript={(item) =>
              item.recording_id && setReading({ itemId: item.id, recordingId: item.recording_id })
            }
            onAdd={(section_key, content) => patch([{ op: "add", section_key, content }])}
            onRetry={(id) => restart(id, api.retryRecording)}
          />
          {reading && (
            <TranscriptPanel
              key={reading.recordingId}
              recordingId={reading.recordingId}
              readOnly={readOnly}
              item={journal.items.find((i) => i.id === reading.itemId)}
              onSaved={async () => void (await reload(journal.date))}
              onReclassify={() => {
                setReading(null);
                void restart(reading.recordingId, api.reclassify);
              }}
              onClose={() => setReading(null)}
            />
          )}
          {readOnly && (
            <p className="text-xs text-gray-500">
              양식 버전 {journal.template_version} · 녹음 {journal.recordings.length}개
              {journal.closed_at && ` · ${formatKoreanDateTime(journal.closed_at)} 마감`}
            </p>
          )}
          <div className="flex justify-end gap-3">
            {closed && <PdfButton date={journal.date} onError={show} />}
            {!closed && !readOnly && (
              <button
                type="button"
                className="rounded-lg bg-gray-900 px-4 py-2 font-semibold text-white hover:bg-gray-700"
                // 누르는 순간 편집 칸이 닫히면 버튼이 밀려 클릭이 빗나간다
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => close(journal.date)}
              >
                {pastDate ? "이 일지 마감" : "오늘 일지 마감"}
              </button>
            )}
          </div>
        </>
      ) : (
        !error && <p className="text-gray-500">일지를 불러오고 있어요…</p>
      )}
    </main>
  );
}
