"use client";

// 받아 적은 말: 근거 부분을 표시하고, 잘못 받아 적은 글자를 고친다.
import { useEffect, useState } from "react";
import { api, ApiError, type Item } from "@/lib/api-client";

type Props = {
  recordingId: number;
  readOnly: boolean;
  item: Item | undefined; // 근거를 표시할 항목
  onSaved: () => Promise<void>;
  onReclassify: () => void;
  onClose: () => void;
};

function Highlighted({ text, item }: { text: string; item: Item | undefined }) {
  if (item?.evidence_start == null || item.evidence_end == null) return <>{text}</>;
  const chars = Array.from(text); // 서버의 위치는 글자 단위다(이모지도 한 글자)
  return (
    <>
      {chars.slice(0, item.evidence_start).join("")}
      <mark className="rounded bg-yellow-200">
        {chars.slice(item.evidence_start, item.evidence_end).join("")}
      </mark>
      {chars.slice(item.evidence_end).join("")}
    </>
  );
}

export function TranscriptPanel({
  recordingId,
  readOnly,
  item,
  onSaved,
  onReclassify,
  onClose,
}: Props) {
  const [text, setText] = useState<string | null>(null);
  const [draft, setDraft] = useState<string | null>(null); // null이면 읽기, 아니면 고치는 중
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const show = (e: unknown) =>
    setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요.");

  useEffect(() => {
    api
      .getTranscript(recordingId)
      .then((t) => setText(t.text))
      .catch(show);
  }, [recordingId]);

  const save = async (reclassify: boolean) => {
    if (draft === null) return;
    setBusy(true);
    setError(null);
    try {
      const saved = await api.putTranscript(recordingId, draft);
      await onSaved(); // 새 근거 위치를 먼저 받아야 표시가 어긋나지 않는다
      setText(saved.text);
      setDraft(null);
      if (reclassify) onReclassify();
    } catch (e) {
      show(e); // 고치던 글은 그대로 둔다
    } finally {
      setBusy(false);
    }
  };

  const button = "rounded-lg border border-gray-300 px-3 py-1.5 disabled:opacity-50";

  return (
    <section
      aria-labelledby="transcript-title"
      className="sticky bottom-4 rounded-xl border border-gray-200 bg-white p-4 shadow-lg"
    >
      <div className="mb-2 flex items-center justify-between">
        <h2 id="transcript-title" className="font-semibold text-gray-800">
          받아 적은 말
        </h2>
        <button type="button" className="text-sm text-gray-500 hover:underline" onClick={onClose}>
          닫기
        </button>
      </div>

      {error && (
        <p className="mb-2 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      {draft !== null ? (
        <textarea
          autoFocus
          aria-label="받아 적은 말 고치기"
          className="w-full rounded border border-blue-300 p-2 text-sm outline-none"
          rows={4}
          value={draft}
          disabled={busy}
          onChange={(e) => setDraft(e.target.value)}
        />
      ) : (
        <p className="max-h-40 overflow-y-auto whitespace-pre-wrap text-sm leading-6 text-gray-700">
          {text === null ? !error && "불러오고 있어요…" : <Highlighted text={text} item={item} />}
        </p>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        {readOnly ? null : draft === null ? (
          <button
            type="button"
            className={button}
            disabled={text === null}
            onClick={() => setDraft(text)}
          >
            고치기
          </button>
        ) : (
          <>
            <button
              type="button"
              className={button}
              disabled={busy || !draft.trim()}
              onClick={() => save(false)}
            >
              저장
            </button>
            <button
              type="button"
              className="rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white disabled:opacity-50"
              disabled={busy || !draft.trim()}
              onClick={() => save(true)}
            >
              저장하고 다시 정리
            </button>
            <button type="button" className={button} disabled={busy} onClick={() => setDraft(null)}>
              취소
            </button>
            <span className="text-xs text-gray-500">
              다시 정리하면 이 녹음의 항목이 새로 만들어져요. 직접 고친 항목은 그대로 남아요.
            </span>
          </>
        )}
      </div>
    </section>
  );
}
