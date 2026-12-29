"use client";

// 일지 목록(S03): 최신순, 칸별 항목 수. 쪽 번호와 검색어는 주소(?page=2&q=배포)에 두어 뒤로 가기가 된다.
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type JournalList as Data } from "@/lib/api-client";
import { formatKoreanDate } from "@/lib/date";

const SIZE = 20;
const MAX_MATCHES = 3; // 일지마다 미리 보여 줄 항목 수

function Marked({ text, q }: { text: string; q: string }) {
  // 괄호로 묶어 나누면 찾은 말이 홀수 번째에 들어간다
  const parts = text.split(new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "i"));
  return parts.map((part, i) =>
    i % 2 ? (
      <mark key={i} className="rounded bg-yellow-200">
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

export function JournalList({ page, q }: { page: number; q: string }) {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    () =>
      api
        .listJournals(page, SIZE, q)
        .then((d) => {
          setData(d);
          setError(null);
        })
        .catch((e) => setError(e instanceof ApiError ? e.message : "알 수 없는 오류가 생겼어요.")),
    [page, q],
  );
  useEffect(() => {
    void load();
  }, [load]);

  if (error)
    return (
      <p
        className="flex items-center justify-between rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700"
        role="alert"
      >
        {error}
        <button type="button" className="shrink-0 font-semibold underline" onClick={load}>
          다시 시도
        </button>
      </p>
    );
  if (!data) return <p className="text-gray-500">목록을 불러오고 있어요…</p>;
  if (data.total === 0 && q)
    return (
      <p className="text-gray-600">
        “{q}”이(가) 들어간 항목이 없어요.{" "}
        <Link href="/journals" className="font-semibold text-blue-700 underline">
          전체 보기
        </Link>
      </p>
    );
  if (data.total === 0)
    return (
      <p className="text-gray-600">
        아직 일지가 없어요.{" "}
        <Link href="/today" className="font-semibold text-blue-700 underline">
          오늘 일지 쓰기
        </Link>
      </p>
    );

  const lastPage = Math.ceil(data.total / SIZE);
  const pageHref = (n: number) =>
    `/journals?${new URLSearchParams({ ...(q && { q }), page: String(n) })}`;

  return (
    <>
      {q && (
        <p className="text-sm text-gray-600">
          일지 {data.total}개에서 찾았어요.{" "}
          <Link href="/journals" className="text-blue-700 underline">
            전체 보기
          </Link>
        </p>
      )}
      <ul className="divide-y divide-gray-100 rounded-xl border border-gray-200 bg-white">
        {data.items.map((j) => (
          <li key={j.date}>
            <Link
              href={`/journals/${j.date}`}
              className="flex flex-wrap items-baseline gap-x-6 gap-y-1 px-4 py-3 hover:bg-gray-50"
            >
              <span className="font-semibold text-gray-900">
                {j.date.slice(0, 4)}년 {formatKoreanDate(j.date)}
              </span>
              <span
                className={`text-xs ${j.status === "CLOSED" ? "text-gray-500" : "font-semibold text-amber-700"}`}
              >
                {j.status === "CLOSED" ? "마감됨" : "작성 중"}
              </span>
              <span className="flex flex-wrap gap-x-4 text-sm text-gray-600 sm:ml-auto">
                {j.sections.map((s) => (
                  <span key={s.key} className={s.count ? "" : "text-gray-400"}>
                    {s.label} {s.count}
                  </span>
                ))}
              </span>
              {j.matches.length > 0 && (
                <span className="w-full space-y-1 text-sm text-gray-800">
                  {j.matches.slice(0, MAX_MATCHES).map((m, i) => (
                    <span key={i} className="block">
                      <span className="text-gray-500">{m.label}</span>{" "}
                      <Marked text={m.content} q={q} />
                    </span>
                  ))}
                  {j.matches.length > MAX_MATCHES && (
                    <span className="block text-gray-500">
                      외 {j.matches.length - MAX_MATCHES}건
                    </span>
                  )}
                </span>
              )}
            </Link>
          </li>
        ))}
      </ul>
      {(lastPage > 1 || page > lastPage) && (
        <nav
          aria-label="쪽 이동"
          className="flex items-center justify-center gap-4 text-sm text-gray-600"
        >
          {page > 1 && (
            <Link
              href={pageHref(Math.min(page - 1, lastPage))}
              className="text-blue-700 hover:underline"
            >
              ← 최근
            </Link>
          )}
          {page} / {lastPage}
          {page < lastPage && (
            <Link href={pageHref(page + 1)} className="text-blue-700 hover:underline">
              이전 일지 →
            </Link>
          )}
        </nav>
      )}
    </>
  );
}
