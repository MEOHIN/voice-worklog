"use client";

// 하루 일지 한 장. 날짜 없이 쓰면 오늘 화면(S01)이고, 날짜를 주면 지난 일지 편집(S02)이나 읽기(S04)다.
// 오늘: 녹음 → 정지하면 바로 업로드 → 내용에 맞는 칸에 항목이 채워짐 → 바로 고침.
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { badge, button, Icon, link, Notice } from "@/components/ui";
import { api, ApiError, type ItemOp, type Journal, type Recording } from "@/lib/api-client";
import { formatKoreanDate, todayLocal } from "@/lib/date";
import { RecorderBar } from "@/features/recording/RecorderBar";
import { PdfButton } from "@/features/journal-export/PdfButton";
import { SectionBoard } from "@/features/journal-board/SectionBoard";
import { LastDone } from "./LastDone";
import { TranscriptPanel } from "@/features/transcript/TranscriptPanel";
import { isInProgress, useJournalPolling } from "@/features/processing-status/useJournalPolling";

// 안내는 이만큼 보여 주고 저절로 닫는다. 누를 단추가 있으면 읽고 고를 시간을 더 준다
const NOTE_MS = 10_000;
const CHOICE_MS = 30_000;
const quote = (s: string) => (s.length > 40 ? `${s.slice(0, 40)}…` : s);

// shortcut: 화면에만 들고 있어 탭을 닫으면 사라진다. 자주 잃으면 IndexedDB에 저장한다
type Unsent = { audio: Blob; date: string };

type Props = { pastDate?: string; readOnly?: boolean };

export function JournalDay({ pastDate, readOnly = false }: Props) {
  const [journal, setJournal] = useState<Journal | null>(null);
  const date = journal?.date ?? null; // 브라우저의 현지 날짜로 연 일지의 날짜
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState<{ itemId: number; recordingId: number } | null>(null);
  const [note, setNote] = useState<{ text: string; heard?: string } | null>(null);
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
    if (!note) return;
    const timer = window.setTimeout(() => setNote(null), note.heard ? CHOICE_MS : NOTE_MS);
    return () => window.clearTimeout(timer);
  }, [note]);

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
      void reload(date).then(async (next) => {
        const empty = finished.find((r) => !next?.items.some((i) => i.recording_id === r.id));
        if (!next || !empty) return;
        const heard = await api.getTranscript(empty.id).then(
          (t) => t.text.trim(),
          () => null,
        );
        setNote({
          heard: heard || undefined,
          text:
            heard === null
              ? "정리할 내용을 찾지 못했어요."
              : heard
                ? `업무로 보이지 않아 넣지 않았어요. 들은 말: “${quote(heard)}”`
                : "말소리가 들리지 않았어요. 마이크를 확인하고 다시 녹음해 주세요.",
        });
      });
    },
    [date, journal, reload],
  );
  useJournalPolling(date, journal?.recordings ?? [], onPolled);

  const send = useCallback(async (rec: Unsent) => {
    try {
      const res = await api.uploadRecording(rec.date, rec.audio);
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
                  section: null,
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
    (audio: Blob | null) => {
      if (!audio) setNote({ text: "녹음 시간이 짧아요. 1초 넘게 말한 뒤 정지해 주세요." });
      else if (date) void send({ audio, date });
    },
    [date, send],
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
      .then((next) => {
        setJournal(next);
        setError(null);
      })
      .catch((e) => {
        show(e);
        void reload(date);
      });
  };

  const move = (id: number, section_key: string, before_id: number | null) => {
    // 놓은 자리에 바로 보이게 하고, 저장 결과가 오면 그것으로 바꾼다
    setJournal((j) => {
      const item = j?.items.find((i) => i.id === id);
      if (!j || !item) return j;
      const items = j.items.filter((i) => i !== item);
      const at = items.findIndex((i) => i.id === before_id);
      items.splice(at < 0 ? items.length : at, 0, { ...item, section_key });
      return { ...j, items };
    });
    patch([{ op: "move", id, section_key, before_id }]);
  };

  const addHeard = (heard: string) => {
    setNote(null);
    patch([{ op: "add", section_key: "today_todo", content: heard.slice(0, 2000) }]); // 서버가 받는 길이까지
  };

  const settle = async () => {
    (document.activeElement as HTMLElement | null)?.blur(); // 고치던 칸이 있으면 저장시킨다
    await saving.current;
  };

  const restart = async (id: number, request: typeof api.retryRecording) => {
    try {
      const res = await request(id);
      setJournal((j) =>
        j
          ? {
              ...j,
              recordings: j.recordings.map((r) => (r.id === id ? { ...r, status: res.status } : r)),
            }
          : j,
      );
    } catch (e) {
      show(e);
    }
  };

  return (
    <main className="mx-auto w-full max-w-6xl space-y-5 px-4 pb-12 sm:px-6">
      <div className="topbar sticky top-[57px] z-10 -mx-4 space-y-4 bg-canvas px-4 pt-6 pb-2 sm:-mx-6 sm:px-6 [@media(max-height:500px)]:static">
        <header className="flex flex-wrap items-center gap-x-3 gap-y-2">
          <h1 className="text-heading-s sm:text-heading">
            {date ? formatKoreanDate(date) : "오늘"} 업무일지
          </h1>
          {journal && !readOnly && (
            <span className={`${badge} bg-brand-weak text-brand-strong`}>자동 저장</span>
          )}
        </header>

        {pastDate && (
          <nav className="flex flex-wrap items-center gap-x-5 gap-y-3">
            {readOnly ? (
              <>
                <Link href="/journals" className={link}>
                  목록
                </Link>
                {journal?.prev_date && (
                  <Link href={`/journals/${journal.prev_date}`} className={link}>
                    <Icon name="left" />
                    {formatKoreanDate(journal.prev_date)}
                  </Link>
                )}
                {journal?.next_date && (
                  <Link href={`/journals/${journal.next_date}`} className={link}>
                    {formatKoreanDate(journal.next_date)}
                    <Icon name="right" />
                  </Link>
                )}
                {journal && (
                  <Link
                    href={date === todayLocal() ? "/today" : `/journals/${date}/edit`}
                    className={`${button("weak", "m")} ml-auto`}
                  >
                    고치기
                  </Link>
                )}
              </>
            ) : (
              <Link href={`/journals/${pastDate}`} className={link}>
                <Icon name="left" />
                읽기 화면으로
              </Link>
            )}
          </nav>
        )}

        {error && (
          <Notice tone="danger" role="alert">
            {error}
          </Notice>
        )}

        {unsent.length > 0 && (
          <Notice tone="warning" role="alert" action={{ label: "다시 보내기", onClick: resend }}>
            보내지 못한 녹음 {unsent.length}개가 있어요. 이 화면을 닫으면 사라져요.
          </Notice>
        )}

        {journal && !pastDate && (
          <>
            <LastDone journal={journal} />
            <RecorderBar onStart={() => setNote(null)} onRecorded={onRecorded} />
          </>
        )}

        {note && (
          <div data-keep>
            <Notice
              tone="warning"
              role="status"
              action={
                note.heard
                  ? { label: "오늘 할 일에 넣기", onClick: () => addHeard(note.heard!) }
                  : undefined
              }
              onClose={() => setNote(null)}
            >
              {note.text}
            </Notice>
          </div>
        )}
      </div>

      {journal ? (
        <>
          <SectionBoard
            sections={journal.sections}
            items={journal.items}
            recordings={journal.recordings}
            readOnly={readOnly}
            onEdit={(id, content) => patch([{ op: "update", id, content }])}
            onMove={move}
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
            <p className="text-small text-ink-sub">
              양식 버전 {journal.template_version} · 녹음 {journal.recordings.length}개
            </p>
          )}
          <div className="flex justify-end gap-3">
            <PdfButton date={journal.date} beforeDownload={settle} onError={show} />
          </div>
        </>
      ) : (
        !error && <p className="text-ink-sub">일지를 불러오고 있어요…</p>
      )}
    </main>
  );
}
